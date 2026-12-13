"""Bounded inventory and trusted, owner-dispatched record reconciliation."""

from contextlib import contextmanager
import fcntl
import json
import os
import re
import stat

from scripts import resource_guard as v1


_NAMES = re.compile(r"^(run|v2-run|capacity|v2-budget|resource)-([a-f0-9]{24,64})\.json$")
_OPEN = {
    "run": {"RUNNING", "UNKNOWN"},
    "v2-run": {"RUNNING", "UNKNOWN"},
    "capacity": {"ACTIVE", "UNKNOWN"},
    "resource": {"ACTIVE", "RETAINED", "CLEANUP_PENDING"},
}


@contextmanager
def _recovery_lock():
    """Take the v1 heavy lock without reservation's unresolved-record check."""
    directory = os.open(v1.STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        lock = os.open("heavy.lock", os.O_RDWR | os.O_NOFOLLOW, dir_fd=directory)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield directory
        finally:
            os.close(lock)
    finally:
        os.close(directory)


def _read_record(directory, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 65536:
            raise ValueError("Invalid record file")
        data = os.read(fd, 65537)
        if len(data) > 65536:
            raise ValueError("Oversized record")
        record = json.loads(data)
        if not isinstance(record, dict):
            raise ValueError("Invalid record")
        return record
    finally:
        os.close(fd)


def inventory(limit=100, observe=None):
    """Inspect at most limit directory entries under the existing heavy lock.

    observe is a trusted read-only integration callback. Its STOPPED_VERIFIED
    result is only a recommendation to the existing owner, never a transition.
    The ledger is never settled here, including after verified quiescence.
    """
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("Invalid inventory limit")
    directory = os.open(v1.STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        lock = os.open("heavy.lock", os.O_RDWR | os.O_NOFOLLOW, dir_fd=directory)
        try:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return {"status": "BUSY", "records": [], "truncated": False}
            results = []
            scanned = 0
            truncated = False
            with os.scandir(directory) as entries:
                for entry in entries:
                    if scanned >= limit:
                        truncated = True
                        break
                    scanned += 1
                    match = _NAMES.fullmatch(entry.name)
                    if not match:
                        continue
                    kind, identifier = match.groups()
                    try:
                        record = _read_record(directory, entry.name)
                        status = record.get("status")
                        if kind == "v2-budget":
                            if not isinstance(record.get("requests"), dict) or type(record.get("charged")) is not int:
                                raise ValueError("Invalid ledger")
                            if record["charged"] < 0:
                                raise ValueError("Invalid ledger")
                            reason = "charge_retained"
                        elif status in _OPEN[kind]:
                            reason = "owner_reconciliation_required"
                            if callable(observe):
                                observation = observe(kind, record)
                                if observation == "LIVE":
                                    reason = "consumer_active"
                                elif observation == "STOPPED_VERIFIED":
                                    reason = "owner_transition_required"
                        elif status in ({"PASS", "FAIL"} if kind in ("run", "v2-run")
                                        else {"CLOSED"} if kind == "capacity" else {"CLEANED"}):
                            continue
                        else:
                            reason = "unverifiable_record"
                    except (OSError, ValueError, TypeError, json.JSONDecodeError):
                        reason = "unverifiable_record"
                    results.append({"kind": kind, "id": identifier, "reason": reason})
            return {"status": "OK", "records": results, "truncated": truncated}
        finally:
            os.close(lock)
    finally:
        os.close(directory)


def _owner_reconcile(kind, identifier, verify):
    """Called by a record owner; retain charges and require external proof."""
    if (kind not in ("run", "v2-run", "capacity") or not isinstance(identifier, str)
            or not re.fullmatch("[a-f0-9]{32}" if kind != "v2-run" else "[a-f0-9]{64}",
                                identifier) or not callable(verify)):
        raise ValueError("Unverified recovery request")
    v1.require_verified_transition()
    from scripts import guard_capacity

    name = kind + "-" + identifier + ".json"
    with _recovery_lock() as directory:
        # Capacity uses heavy lock before records lock, as reserve/finish do.
        from contextlib import nullcontext
        with guard_capacity.records_lock() if kind == "capacity" else nullcontext():
            before = os.stat(name, dir_fd=directory, follow_symlinks=False)
            record = _read_record(directory, name)
            if kind == "run" and v1._legacy_output_failure(v1.STATE / name, record):
                raise ValueError("Use evidence-preserving legacy reconciliation")
            field = "run" if kind == "run" else "id" if kind == "capacity" else "request"
            if record.get(field) != identifier:
                raise ValueError("Record identity mismatch")
            pid = record.get("pid" if kind == "run" else "owner_pid")
            if type(pid) is not int or pid <= 0:
                return {"status": "UNKNOWN", "reason": "missing_owner_identity"}
            if kind == "v2-run" and record.get("version") != 1:
                raise ValueError("Unverifiable run record")
            if kind == "capacity" and (
                    record.get("kind") not in guard_capacity.LIMITS
                    or not isinstance(record.get("devices"), dict)
                    or any(not isinstance(k, str) or not k.isdigit() or type(v) is not int or v < 0
                           for k, v in record["devices"].items())):
                raise ValueError("Unverifiable capacity record")
            allowed = ("CLOSED",) if kind == "capacity" else ("PASS", "FAIL")
            if record.get("status") not in _OPEN[kind] | set(allowed):
                raise ValueError("Unverifiable recovery status")
            # The verifier must independently prove record ownership, exact
            # process identity, quiescence, and (for PASS) actual success.
            proof = verify(kind, dict(record))
            if (not isinstance(proof, tuple) or len(proof) != 2
                    or proof[0] not in allowed or not isinstance(proof[1], str)
                    or not re.fullmatch("[a-f0-9]{64}", proof[1])):
                return {"status": "UNKNOWN", "reason": "insufficient_proof"}
            outcome, reference = proof
            after = os.stat(name, dir_fd=directory, follow_symlinks=False)
            if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                    != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
                    or _read_record(directory, name) != record):
                raise ValueError("Record changed during verification")
            if record["status"] in allowed:
                if record["status"] != outcome:
                    raise ValueError("Conflicting recovery evidence")
                return {"status": outcome, "reason": "already_reconciled"}
            record["status"] = outcome
            record["recovery_evidence"] = reference
            v1.save(v1.STATE / name, record)
            return {"status": outcome, "reason": "reconciled"}


def reconcile(kind, identifier, verify=None):
    """Route run/capacity transitions through their owning modules."""
    if kind == "run":
        return v1.reconcile_run(identifier, verify=verify)
    if kind == "v2-run":
        from scripts import guard_runtime
        return guard_runtime.reconcile_run(identifier, verify=verify)
    if kind == "capacity":
        from scripts import guard_capacity
        return guard_capacity.reconcile(identifier, verify=verify)
    raise ValueError("Unsupported record owner")


def reconcile_slot(slots, identifier, verify=None):
    """Slots use their own SQLite transaction, never nested with the heavy lock."""
    from scripts.guard_governance import AgentSlots
    if not isinstance(slots, AgentSlots) or not callable(verify):
        raise ValueError("Unverified slot recovery")
    v1.require_verified_transition()
    slots.transition(identifier, "CLOSED", verify=verify)
    return {"status": "CLOSED"}
