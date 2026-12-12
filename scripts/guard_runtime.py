"""Conservative v2 execution boundary sharing the v1 heavy lock and root.

No CLI or client adapter is provided. Verifiers are trusted integration
dependencies; arbitrary records and agent-provided flags are not verifiers.
Unknown process state and reserved transfer budget are deliberately retained.
"""

from dataclasses import replace
from dataclasses import asdict
from contextlib import contextmanager, ExitStack
import hashlib
import json
import math
import os
import re
import subprocess
import time
import stat
import tempfile
from pathlib import Path

from scripts import guard_contract as contract
from scripts import guard_process
from scripts import resource_guard as v1


def key(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def load_ledger(path):
    if not path.exists():
        return {"version": 1, "charged": 0, "requests": {}, "approvals": []}
    data = json.loads(path.read_text())
    if (not isinstance(data, dict) or set(data) != {"version", "charged", "requests", "approvals"}
            or data["version"] != 1 or not contract.nonnegative_integer(data["charged"])
            or not isinstance(data["requests"], dict) or not isinstance(data["approvals"], list)
            or any(not isinstance(x, str) or not re.fullmatch(r"[a-f0-9]{64}", x)
                   for x in data["approvals"])
            or any(not isinstance(k, str) or not re.fullmatch(r"[a-f0-9]{64}", k)
                   or not contract.nonnegative_integer(v) for k, v in data["requests"].items())
            or sum(data["requests"].values()) != data["charged"]):
        raise ValueError("Unverifiable transfer ledger")
    return data


def check_open_runs():
    """Never infer that an unfinished v1 or v2 run is stale."""
    v1.check_unresolved_runs()


def reconcile_run(request_key, verify=None):
    """Owner transition for a v2 run without changing its transfer ledger."""
    from scripts import guard_recovery
    return guard_recovery._owner_reconcile("v2-run", request_key, verify)


class DiskBudget(Exception):
    pass


def _disk_usage_fd(fd):
    usage = os.fstatvfs(fd)
    return (usage.f_blocks * usage.f_frsize, usage.f_bavail * usage.f_frsize)


def _check_target(target):
    path, fd, device, inode = target
    opened = os.fstat(fd)
    named = path.lstat()
    if (not stat.S_ISDIR(opened.st_mode) or not stat.S_ISDIR(named.st_mode)
            or (opened.st_dev, opened.st_ino) != (device, inode)
            or (named.st_dev, named.st_ino) != (device, inode)):
        raise ValueError("Disk target changed")


@contextmanager
def _admitted_targets(peak_gib, volumes):
    """Pin every named target before sampling its own filesystem."""
    paths = (Path.cwd(), v1.HOME, Path(tempfile.gettempdir()), *(Path(p).absolute() for p in volumes))
    targets = []
    try:
        for path in paths:
            before = path.lstat()
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                info = os.fstat(fd)
            except BaseException:
                os.close(fd)
                raise
            targets.append((path, fd, info.st_dev, info.st_ino))
            if (before.st_dev, before.st_ino) != (info.st_dev, info.st_ino):
                raise ValueError("Disk target changed during admission")
            _check_target(targets[-1])
        floor, percent = v1.disk_limits()
        seen = set()
        for target in targets:
            path, fd, device, _ = target
            if device in seen:
                continue
            seen.add(device)
            total, free = _disk_usage_fd(fd)
            _check_target(target)
            if type(total) is not int or type(free) is not int or total <= 0 or not 0 <= free <= total:
                raise ValueError("Invalid disk observation")
            if free - peak_gib * v1.GIB < max(floor * v1.GIB, total * percent / 100) or free < 25 * v1.GIB:
                raise DiskBudget()
        for target in targets:
            _check_target(target)
        yield tuple(targets)
    finally:
        for _, fd, _, _ in targets:
            os.close(fd)


def _monitor(process, identity, source, targets, timeout):
    """Monitor admitted filesystems and stop only a verified owned child."""
    deadline = None if timeout is None else time.monotonic() + timeout
    while True:
        try:
            floor, percent = v1.disk_limits()
            for target in targets:
                _check_target(target)
                _, fd, _, _ = target
                total, free = _disk_usage_fd(fd)
                _check_target(target)
                if (type(total) is not int or type(free) is not int
                        or total <= 0 or not 0 <= free <= total):
                    raise ValueError("Invalid disk observation")
                if free < max(floor * v1.GIB, total * percent / 100):
                    return "disk_limit", guard_process.cancel_child(process, identity, source, 1)
        except (OSError, ValueError):
            return "disk_unknown", guard_process.cancel_child(process, identity, source, 1)
        if deadline is not None and time.monotonic() >= deadline:
            return "timeout", guard_process.cancel_child(process, identity, source, 1)
        interval = 0.1 if deadline is None else min(0.1, max(0.001, deadline - time.monotonic()))
        try:
            process.wait(timeout=interval)
            return "exited", guard_process.observe_group(identity, source)
        except subprocess.TimeoutExpired:
            continue


def _not_launched(path, record, ledger_path, ledger, request_key, approval_key, reason):
    """Settle only after recording that no child was started under the lock."""
    record.update(status="FAIL", reason=reason, launched=False)
    v1.save(path, record)
    ledger["charged"] -= ledger["requests"][request_key]
    # Preserve the request identity so replay cannot overwrite the failure record.
    ledger["requests"][request_key] = 0
    if approval_key:
        ledger["approvals"].remove(approval_key)
    v1.save(ledger_path, ledger)


def run(request, command, peak_gib, volumes=(), approval=None, now=None,
        verify_request=None, verify_user_approval=None, verify_quiescent=None, timeout=None,
        verify_no_handoff=None):
    """Execute a verified structured request or fail closed.

    verify_request must establish authority and bind *both* the request and
    exact command to trusted evidence. verify_quiescent must independently
    establish that no descendant remains. A missing verifier is not approval.
    No retry, reuse or stale-record recovery is inferred.
    The legacy planning ``now`` argument is ignored for execution authorization.
    """
    if (not callable(verify_request) or not isinstance(command, (list, tuple)) or not command
            or not all(isinstance(x, str) and x for x in command)):
        return {"decision": "DENY", "reason": "missing_trusted_request_or_command"}
    if not callable(verify_no_handoff) or verify_no_handoff(tuple(command)) is not True:
        return {"decision": "DENY", "reason": "unverified_process_containment"}
    try:
        v1.require_verified_transition()
    except ValueError:
        return {"decision": "DENY", "reason": "unverified_launcher_transition"}
    try:
        process_source = guard_process.MacProcessSource()
    except OSError:
        return {"decision": "DENY", "reason": "process_identity_unavailable"}
    if not contract.valid_identity(request.identity):
        return {"decision": "DENY", "reason": "unverified_identity"}
    if request.command or request.operation not in ("download", "install"):
        return {"decision": "DENY", "reason": "unverified_operation"}
    if not contract.nonnegative_integer(request.requested_bytes):
        return {"decision": "DENY", "reason": "unknown_or_invalid_cost"}
    if type(peak_gib) not in (int, float) or not math.isfinite(peak_gib) or peak_gib <= 0:
        return {"decision": "DENY", "reason": "invalid_peak"}
    if (timeout is not None and (type(timeout) not in (int, float)
                                 or not math.isfinite(timeout) or timeout <= 0)):
        return {"decision": "DENY", "reason": "invalid_timeout"}
    command = tuple(command)
    with v1.reservation() as fd, ExitStack() as stack:
        check_open_runs()
        identity = request.identity
        scope = key(json.dumps([identity.project, identity.parent], separators=(",", ":")))
        ledger_path = v1.STATE / ("v2-budget-" + scope + ".json")
        ledger = load_ledger(ledger_path)
        request_key = key(request.request_id)
        if request_key in ledger["requests"]:
            return {"decision": "DENY", "reason": "duplicate_request"}
        current = replace(request, transferred_bytes=ledger["charged"], reserved_bytes=0)
        decision = contract.decide(
            current, approval=approval, now=int(time.time()), verify_user_approval=verify_user_approval,
            verify_request=lambda value: verify_request(value, command),
        )
        if decision.decision != contract.Decision.ALLOW:
            return {"decision": decision.decision.value, "reason": decision.reason}
        approval_needed = (current.operation == "install"
                           or ledger["charged"] + current.requested_bytes > contract.DOWNLOAD_LIMIT)
        approval_key = key(approval.approval_id) if approval_needed else None
        if approval_key and approval_key in ledger["approvals"]:
            return {"decision": "DENY", "reason": "approval_already_consumed"}
        try:
            targets = stack.enter_context(_admitted_targets(peak_gib, volumes))
        except DiskBudget:
            return {"decision": "DEFER", "reason": "disk_budget"}
        except (OSError, ValueError):
            return {"decision": "DENY", "reason": "disk_target_unverified"}
        if approval_needed and not contract.valid_approval(
                current, approval, int(time.time()), verify_user_approval):
            return {"decision": "REQUIRE_APPROVAL", "reason": "verified_user_approval_required"}
        if approval_needed and int(time.time()) >= approval.expires_at:
            return {"decision": "REQUIRE_APPROVAL", "reason": "verified_user_approval_required"}
        # Charge the entire verified upper bound before launching. An interrupted
        # operation never gets a speculative refund.
        ledger["charged"] += current.requested_bytes
        ledger["requests"][request_key] = current.requested_bytes
        if approval_key:
            ledger["approvals"].append(approval_key)
        v1.save(ledger_path, ledger)
        path = v1.STATE / ("v2-run-" + request_key + ".json")
        record = {"version": 1, "request": request_key, "status": "RUNNING",
                  "owner_pid": os.getpid(), "started": time.time()}
        v1.save(path, record)
        process = None
        identity = None
        try:
            try:
                for target in targets:
                    _check_target(target)
            except (OSError, ValueError):
                _not_launched(path, record, ledger_path, ledger, request_key, approval_key,
                              "disk_target_changed")
                return {"decision": "DENY", "reason": "disk_target_changed"}
            if approval_needed and (not contract.valid_approval(
                    current, approval, int(time.time()), verify_user_approval)
                    or int(time.time()) >= approval.expires_at):
                _not_launched(path, record, ledger_path, ledger, request_key, approval_key,
                              "approval_expired_before_launch")
                return {"decision": "REQUIRE_APPROVAL", "reason": "verified_user_approval_required"}
            try:
                for target in targets:
                    _check_target(target)
            except (OSError, ValueError):
                _not_launched(path, record, ledger_path, ledger, request_key, approval_key,
                              "disk_target_changed")
                return {"decision": "DENY", "reason": "disk_target_changed"}
            if approval_needed and int(time.time()) >= approval.expires_at:
                _not_launched(path, record, ledger_path, ledger, request_key, approval_key,
                              "approval_expired_before_launch")
                return {"decision": "REQUIRE_APPROVAL", "reason": "verified_user_approval_required"}
            process = subprocess.Popen(command, pass_fds=(fd,), start_new_session=True)
            record["child_pid"] = process.pid
            identity = guard_process.capture(process, process_source)
            record["identity"] = asdict(identity)
            v1.save(path, record)
            outcome, observation = _monitor(process, identity, process_source, targets, timeout)
            record["observation"] = observation
            if outcome != "exited":
                return {"decision": "UNKNOWN", "reason": outcome}
            code = process.returncode
            if (observation.get("reason") == "absence_not_containment"
                    and callable(verify_quiescent)
                    and verify_quiescent(identity, observation) is True):
                record["status"] = "PASS" if code == 0 else "FAIL"
            else:
                record["status"] = "UNKNOWN"
            return {"decision": "ALLOW" if record["status"] != "UNKNOWN" else "UNKNOWN",
                    "exit_code": code, "process_state": record["status"]}
        except BaseException:
            if process is not None and identity is not None and process.poll() is None:
                record["observation"] = guard_process.cancel_child(process, identity, process_source, 1)
            raise
        finally:
            if record["status"] == "RUNNING":
                record["status"] = "UNKNOWN"
            record["finished"] = time.time()
            v1.save(path, record)
