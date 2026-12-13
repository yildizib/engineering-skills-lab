"""Pure Resource Guard decisions; callers must supply independently verified facts.

This module neither authenticates evidence nor executes, reserves, or persists work.
Its approval verifier is a trusted integration boundary, not an agent-writable flag.
"""

from dataclasses import dataclass
from enum import Enum
import shlex
from typing import Callable, Optional


CONTRACT_VERSION = 1
DOWNLOAD_LIMIT = 1_000_000_000


class Decision(str, Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REUSE = "REUSE"
    DEFER = "DEFER"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class CapabilityEvidence:
    client: str
    version: str
    config: str
    mode: str
    path: str
    status: str
    evidence: str


@dataclass(frozen=True)
class ObservedEffect:
    request_id: str
    outcome: str
    evidence: str


@dataclass(frozen=True)
class Identity:
    project: str
    parent: str
    role: str
    candidate: str
    gate: str
    verified: bool = False


@dataclass(frozen=True)
class Approval:
    project: str
    parent: str
    operation: str
    target: str
    version: str
    max_bytes: int
    expires_at: int
    approval_id: str
    issuer: str
    remaining_uses: int


@dataclass(frozen=True)
class Request:
    contract_version: int
    request_id: str
    native_permission: str
    command: str
    identity: Optional[Identity] = None
    operation: str = ""
    operation_verified: bool = False
    target: str = ""
    target_version: str = ""
    target_verified: bool = False
    transferred_bytes: Optional[int] = None
    reserved_bytes: Optional[int] = None
    requested_bytes: Optional[int] = None


@dataclass(frozen=True)
class Result:
    decision: Decision
    reason: str


def classify_command(command):
    """Recognize only exact read-only commands; never parse shell as a policy."""
    if not isinstance(command, str) or any(c in command for c in "\n\r;&|<>`$\\*?[]{}()"):
        return "unknown"
    try:
        words = shlex.split(command)
    except ValueError:
        return "unknown"
    if words in (["pwd"], ["git", "status"], ["git", "status", "--short"]):
        return "read"
    return "unknown"


def valid_identity(identity):
    return bool(identity and identity.verified and identity.project and identity.parent
                and identity.role and identity.candidate and identity.gate)


def nonnegative_integer(value):
    return type(value) is int and value >= 0


def valid_approval(request, approval, now, verify_user_approval):
    """Verify exact bounded scope; consumption must be atomic in the caller."""
    if not approval or not verify_user_approval or not nonnegative_integer(now):
        return False
    identity = request.identity
    if not (approval.issuer == "user" and approval.approval_id
            and approval.project == identity.project and approval.parent == identity.parent
            and approval.operation == request.operation and approval.target == request.target
            and approval.version == request.target_version
            and nonnegative_integer(approval.max_bytes)
            and approval.max_bytes >= request.requested_bytes
            and nonnegative_integer(approval.expires_at) and now < approval.expires_at
            and nonnegative_integer(approval.remaining_uses) and approval.remaining_uses > 0):
        return False
    return verify_user_approval(approval) is True


def decide(request, approval=None, now=None, verify_user_approval=None, verify_request=None):
    """Return Lab's opinion only; ALLOW never grants native client permission.

    Trusted integration must verify identity, role, parent, target, candidate,
    gate, operation and cost scope in verify_request. Approval verification and
    atomic single-use consumption belong to that integration, not this module.
    """
    if request.native_permission == "deny":
        return Result(Decision.DENY, "native_denial")
    if request.contract_version != CONTRACT_VERSION or not request.request_id:
        return Result(Decision.DENY, "invalid_contract")
    if request.native_permission not in ("allow", "ask"):
        return Result(Decision.DENY, "unknown_native_permission")
    if not request.operation and classify_command(request.command) == "read":
        return Result(Decision.ALLOW, "normal_permission_flow")
    if not valid_identity(request.identity):
        return Result(Decision.DENY, "unverified_identity")
    if request.command:
        return Result(Decision.DENY, "opaque_command")
    if not request.operation_verified or request.operation not in ("download", "install"):
        return Result(Decision.DENY, "unverified_operation")
    if not request.target_verified or not request.target or not request.target_version:
        return Result(Decision.DENY, "unverified_target")
    if not verify_request or verify_request(request) is not True:
        return Result(Decision.DENY, "untrusted_request_evidence")
    costs = (request.transferred_bytes, request.reserved_bytes, request.requested_bytes)
    if not all(nonnegative_integer(value) for value in costs):
        return Result(Decision.DENY, "unknown_or_invalid_cost")
    needs_approval = request.operation == "install" or sum(costs) > DOWNLOAD_LIMIT
    if needs_approval and not valid_approval(request, approval, now, verify_user_approval):
        return Result(Decision.REQUIRE_APPROVAL, "verified_user_approval_required")
    return Result(Decision.ALLOW, "normal_permission_flow")


def retry_allowed(failure, attempts_including_internal):
    """At most three total attempts; unknown counts are never treated as zero."""
    return (failure == "transient_network"
            and nonnegative_integer(attempts_including_internal)
            and 1 <= attempts_including_internal < 3)
