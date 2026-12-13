"""Governance decisions and cooperative subagent reservations.

All verifiers are trusted host integration boundaries, not values supplied by an
agent. No production verifier is installed here. ALLOW does not override native
permissions. The host must protect the database and route every launch through it.
"""

from dataclasses import dataclass
import sqlite3
import uuid

from scripts import guard_contract
from scripts.guard_contract import Decision, Result


@dataclass(frozen=True)
class Context:
    project: str
    tree: str
    actor: str
    role: str
    candidate: str
    inputs: str
    operation: str
    target: str


@dataclass(frozen=True)
class Evidence:
    kind: str
    project: str
    tree: str
    candidate: str
    inputs: str
    actor: str
    role: str
    result: str
    reference: str
    # Exact prerequisite reference: binds CI to the latest preliminary test.
    prerequisite: str = ""


@dataclass(frozen=True)
class Effect:
    """One host-identified effect and its exact target."""
    kind: str
    target: str


@dataclass(frozen=True)
class Invocation:
    """Facts for the whole invocation, authenticated independently by the host."""
    project: str
    tree: str
    actor: str
    role: str
    candidate: str
    inputs: str
    route: str
    native_permission: str
    effects: tuple
    heavy: bool
    slot: str = ""
    risk_requires_architect: bool = False
    ci_trigger: object = None
    expected_head: str = ""


@dataclass(frozen=True)
class ResourceGate:
    effect: Effect
    request: guard_contract.Request
    approval: object = None
    now: object = None


EFFECT_OPERATIONS = {
    "product_record": "product_record", "technical_write": "targeted_check",
    "targeted_check": "targeted_check", "review": "review",
    "architecture_review": "architecture_review", "build": "build",
    "preliminary_test": "preliminary_test", "final_test": "final_test",
    "qa": "qa", "accept": "accept", "git_commit": "git_write",
    "git_branch": "git_write", "git_worktree": "git_write",
    "git_push": "push", "git_pr": "pr", "git_merge": "merge",
    "git_closure": "closure", "ci": "ci", "launch_agent": "launch_agent",
    "download": "targeted_check", "install": "targeted_check",
}


ROLES = {
    "product_record": {"PO"},
    "targeted_check": {"Developer"},
    "review": {"Reviewer"},
    "architecture_review": {"Architect"},
    "build": {"Developer"},
    "preliminary_test": {"Tester"},
    "ci": {"Developer"},
    "final_test": {"Tester"},
    "qa": {"QA"},
    "accept": {"PO"},
    "git_write": {"Developer"},
    "push": {"Developer"},
    "pr": {"Developer"},
    "merge": {"Developer"},
    "closure": {"Developer"},
    "launch_agent": {"PO", "Developer", "Architect", "Reviewer", "Tester", "QA"},
}

EVIDENCE_ROLES = {
    "review": "Reviewer", "architecture_review": "Architect",
    "build": "Developer", "preliminary_test": "Tester",
    "ci": "Developer", "final_test": "Tester", "qa": "QA",
    "accept": "PO", "merge": "Developer",
}


def decide_invocation(invocation, evidence=(), resources=(), *, verify_invocation=None,
                      verify_authority=None, verify_evidence=None, verify_resource=None,
                      verify_user_approval=None, verify_heavy=None, verify_slot=None):
    """Advise on all effects; perform no reservation, launch or other side effect.

    The host must independently authenticate the *complete* actual invocation:
    direct/MCP route, actor and task tree, exact effects and targets, inputs,
    candidate, risk, CI trigger, expected head and heavy classification. It must
    reject incomplete classification, generic Git labels, spoofed product records,
    unseen nested agents, and revoked or mismatched authority. Evidence verifier
    authenticates provenance, role independence, chronology and currency.
    The authority verifier receives (invocation, exact effect, normalized context)
    separately for every effect; a normalized operation is not authority scope.

    Heavy work requires a previously reserved, currently valid resource lease.
    A launch requires an atomically reserved AgentSlots slot bound exclusively to
    this invocation. Host callbacks must be read-only and authenticate both;
    admission is not a lease
    or authorization to launch. The host must atomically consume or revalidate
    leases and approvals at the execution boundary, handle failure/cancellation,
    and preserve native permission. No production trust source is supplied here.
    """
    deny = lambda reason: Result(Decision.DENY, reason)
    if not isinstance(invocation, Invocation):
        return deny("invalid_invocation")
    if invocation.native_permission == "deny":
        return deny("native_denial")
    if (invocation.native_permission not in ("allow", "ask")
            or invocation.route not in ("direct", "mcp")
            or not all(isinstance(v, str) and v for v in (
                invocation.project, invocation.tree, invocation.actor, invocation.role,
                invocation.candidate, invocation.inputs))
            or type(invocation.heavy) is not bool
            or type(invocation.risk_requires_architect) is not bool
            or not isinstance(invocation.slot, str)
            or not isinstance(invocation.expected_head, str)
            or (invocation.ci_trigger is not None and type(invocation.ci_trigger) is not bool)
            or not isinstance(invocation.effects, tuple) or not invocation.effects
            or any(not isinstance(e, Effect) or not isinstance(e.kind, str)
                   or e.kind not in EFFECT_OPERATIONS
                   or not isinstance(e.target, str) or not e.target for e in invocation.effects)
            or len(set(invocation.effects)) != len(invocation.effects)
            or sum(e.kind == "launch_agent" for e in invocation.effects) > 1
            or not callable(verify_invocation) or verify_invocation(invocation) is not True):
        return deny("unverified_invocation")
    if invocation.heavy and (not callable(verify_heavy) or verify_heavy(invocation) is not True):
        return deny("unverified_heavy_reservation")
    if any(e.kind == "launch_agent" for e in invocation.effects):
        if (not isinstance(invocation.slot, str) or not invocation.slot
                or not callable(verify_slot) or verify_slot(invocation) is not True):
            return deny("unverified_agent_reservation")
    resource_effects = tuple(e for e in invocation.effects if e.kind in ("download", "install"))
    if (not isinstance(resources, tuple)
            or any(not isinstance(gate, ResourceGate) for gate in resources)
            or len(resources) != len(resource_effects)
            or any(sum(gate.effect == effect for gate in resources) != 1 for effect in resource_effects)):
        return deny("unmatched_resources")
    if not callable(verify_authority):
        return deny("unverified_authority")
    for effect in invocation.effects:
        context = Context(invocation.project, invocation.tree, invocation.actor, invocation.role,
                          invocation.candidate, invocation.inputs, EFFECT_OPERATIONS[effect.kind],
                          effect.target)
        result = decide(
            context, evidence, verify_context=lambda *_: True,
            verify_authority=lambda value: verify_authority(invocation, effect, value),
            verify_evidence=verify_evidence,
            risk_requires_architect=invocation.risk_requires_architect,
            ci_trigger=invocation.ci_trigger, expected_head=invocation.expected_head,
        )
        if result.decision != Decision.ALLOW:
            return result
        if effect in resource_effects:
            gate = next(g for g in resources if g.effect == effect)
            request = gate.request
            if not isinstance(request, guard_contract.Request):
                return deny("invalid_resource_request")
            identity = request.identity
            if (not identity or request.operation != effect.kind or request.target != effect.target
                    or request.native_permission != invocation.native_permission
                    or identity.project != invocation.project or identity.parent != invocation.tree
                    or identity.role != invocation.role or identity.candidate != invocation.candidate
                    or not callable(verify_resource)):
                return deny("unverified_resource_request")
            result = guard_contract.decide(
                request, approval=gate.approval, now=gate.now,
                verify_user_approval=verify_user_approval,
                verify_request=lambda value: verify_resource(value, invocation, effect),
            )
            if result.decision != Decision.ALLOW:
                return result
    return Result(Decision.ALLOW, "verified_invocation")


def decide_request(request, context, evidence=(), *, verify_binding=None,
                   verify_context=None, verify_evidence=None, verify_authority=None,
                   risk_requires_architect=False, ci_trigger=None, expected_head=None,
                   approval=None, now=None, verify_user_approval=None):
    """Compose T2's decision with governance at its trusted request boundary.

    The host must authenticate the actual invocation, including direct or MCP
    route, map its effective operation to ``context.operation``, and bind the
    request, context, candidate and target in verify_binding. The other host
    verifiers must establish assignment, current authority and independently
    sourced, ordered evidence, including complete criterion coverage and revocation.
    No verifier is supplied by this module or taken from the wire.

    T2 currently supports only downloads and installs. Other protected operations
    remain denied, not translated into a different operation. Read-only command
    bypass in T2 is also denied here because this is a protected-effects entry.
    An ALLOW is advisory; the host must recheck immediately before the effect
    and preserve native permission, atomic approval consumption and cancellation.
    """
    if not isinstance(request, guard_contract.Request):
        return Result(Decision.DENY, "invalid_request")

    def verify_request(value):
        identity = value.identity
        if (not isinstance(context, Context) or not identity
                or identity.project != context.project or identity.parent != context.tree
                or identity.role != context.role or identity.candidate != context.candidate
                or identity.gate != context.operation
                or value.target != context.target or not callable(verify_binding)
                or verify_binding(value, context) is not True):
            return False
        result = decide(
            context, evidence, verify_context=verify_context,
            verify_evidence=verify_evidence, verify_authority=verify_authority,
            risk_requires_architect=risk_requires_architect, ci_trigger=ci_trigger,
            expected_head=expected_head,
        )
        return result.decision == Decision.ALLOW

    result = guard_contract.decide(
        request, approval=approval, now=now, verify_user_approval=verify_user_approval,
        verify_request=verify_request,
    )
    if result.decision == Decision.ALLOW and request.operation not in ("download", "install"):
        return Result(Decision.DENY, "unsupported_protected_operation")
    return result


def decide(context, evidence=(), *, verify_context=None, verify_evidence=None,
           verify_authority=None, risk_requires_architect=False,
           ci_trigger=None, expected_head=None):
    """Evaluate a single operation against verified, candidate-bound evidence.

    Verifiers must authenticate facts and currentness, including role assignment,
    independence, complete criterion coverage, evidence chronology, and any
    relevant revocation. The context verifier receives and authenticates the
    risk, CI-trigger and expected-head facts as well as the context.
    The caller must recheck immediately before acting.
    """
    deny = lambda reason: Result(Decision.DENY, reason)
    if (not isinstance(context, Context)
            or not all(isinstance(value, str) and value for value in vars(context).values())
            or context.operation not in ROLES
            or type(risk_requires_architect) is not bool
            or not callable(verify_context)
            or verify_context(context, risk_requires_architect, ci_trigger, expected_head) is not True):
        return deny("unverified_context")
    if context.role not in ROLES[context.operation]:
        return deny("wrong_role")
    if not callable(verify_authority) or verify_authority(context) is not True:
        return deny("unverified_authority")
    if context.operation in ("push", "pr") and type(ci_trigger) is not bool:
        return deny("unknown_ci_trigger")
    if context.operation == "merge" and (not expected_head or expected_head != context.candidate):
        return deny("candidate_head_mismatch")

    required = {
        "build": ("review",),
        "preliminary_test": ("review", "build"),
        "ci": ("review", "build", "preliminary_test"),
        "final_test": ("review", "build", "preliminary_test", "ci"),
        "qa": ("review", "build", "preliminary_test", "ci", "final_test"),
        "accept": ("review", "build", "preliminary_test", "ci", "final_test", "qa"),
        "merge": ("review", "build", "preliminary_test", "ci", "final_test", "qa", "accept"),
        "closure": ("review", "build", "preliminary_test", "ci", "final_test", "qa", "accept",
                    "merge"),
    }.get(context.operation, ())
    if context.operation in ("push", "pr") and ci_trigger:
        required = ("review", "build", "preliminary_test")
    if required and risk_requires_architect:
        required += ("architecture_review",)
    if required and not callable(verify_evidence):
        return deny("unverified_evidence")

    verified = {}
    for kind in required:
        matches = [item for item in evidence if isinstance(item, Evidence) and item.kind == kind]
        # Duplicate records are ambiguous; the trusted host must select current evidence.
        if len(matches) != 1:
            return deny("missing_or_ambiguous_" + kind)
        item = matches[0]
        if (not all(isinstance(value, str) for value in vars(item).values())
                or item.project != context.project or item.tree != context.tree
                or item.candidate != context.candidate or item.inputs != context.inputs
                or item.role != EVIDENCE_ROLES[kind] or not item.actor or not item.reference
                or item.result not in (("PASS", "NOT_APPLICABLE") if kind in ("build", "ci") else ("PASS",))
                or verify_evidence(item, context) is not True):
            return deny("invalid_" + kind)
        verified[kind] = item

    # Reviewer and Tester must not be the implementation author or each other.
    if "review" in verified and "build" in verified:
        if verified["review"].actor == verified["build"].actor:
            return deny("nonindependent_review")
    if context.operation == "build" and context.actor == verified["review"].actor:
        return deny("nonindependent_review")
    if "architecture_review" in verified:
        implementer = context.actor if context.operation == "build" else (
            verified["build"].actor if "build" in verified else None)
        if implementer and verified["architecture_review"].actor == implementer:
            return deny("nonindependent_architect")
    for kind in ("preliminary_test", "final_test"):
        if kind in verified and any(verified[kind].actor == verified[other].actor
                                    for other in ("review", "build") if other in verified):
            return deny("nonindependent_tester")
    if context.operation in ("preliminary_test", "final_test"):
        if any(context.actor == verified[other].actor for other in ("review", "build")
               if other in verified):
            return deny("nonindependent_tester")
    if "ci" in verified and verified["ci"].prerequisite != verified["preliminary_test"].reference:
        return deny("stale_ci")
    return Result(Decision.ALLOW, "verified_governance")


class AgentSlots:
    """SQLite reservations shared by all nested agents in one trusted task tree.

    The database must be outside the candidate and protected against untrusted
    writers/deletion. UNKNOWN retains its slot until verified reconciliation.
    Missing client visibility must be rejected by the supplied verifier.
    """

    def __init__(self, database):
        self.database = str(database)
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE IF NOT EXISTS slots ("
                       "id TEXT PRIMARY KEY, project TEXT NOT NULL, tree TEXT NOT NULL, "
                       "status TEXT NOT NULL CHECK(status IN ('RESERVED','ACTIVE','UNKNOWN','CLOSED')))")

    def reserve(self, project, tree, *, verify=None):
        if (not isinstance(project, str) or not project or not isinstance(tree, str) or not tree
                or not callable(verify) or verify(project, tree) is not True):
            raise ValueError("Unverified task tree or agent visibility")
        with sqlite3.connect(self.database, timeout=30, isolation_level=None) as db:
            db.execute("BEGIN IMMEDIATE")
            count = db.execute("SELECT count(*) FROM slots WHERE project=? AND tree=? "
                               "AND status != 'CLOSED'", (project, tree)).fetchone()[0]
            if count >= 3:
                db.rollback()
                return None
            identifier = uuid.uuid4().hex
            db.execute("INSERT INTO slots VALUES (?, ?, ?, 'RESERVED')", (identifier, project, tree))
            db.commit()
            return identifier

    def transition(self, identifier, status, *, verify=None):
        """ACTIVE after launch; CLOSED only with verified failed launch or stoppage."""
        if status not in ("ACTIVE", "UNKNOWN", "CLOSED") or not callable(verify):
            raise ValueError("Unverified slot transition")
        with sqlite3.connect(self.database, timeout=30, isolation_level=None) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT project, tree, status FROM slots WHERE id=?", (identifier,)).fetchone()
            if (row is None or (row[2] == "CLOSED" and status != "CLOSED")
                    or (status == "ACTIVE" and row[2] != "RESERVED")
                    or verify(identifier, row, status) is not True):
                db.rollback()
                raise ValueError("Unverified slot transition")
            if row[2] == "CLOSED":
                db.commit()
                return
            db.execute("UPDATE slots SET status=? WHERE id=?", (status, identifier))
            db.commit()
