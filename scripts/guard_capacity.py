"""Fail-closed cooperative light/emulator capacity, using the v1 heavy lock.

All admitted operations retain a shared heavy lock, so legacy heavy operations
cannot overlap. The verifier is an integration boundary, not an agent claim.
"""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import uuid

from scripts import resource_guard as v1
from scripts import guard_process


LIMITS = {"light": 3, "emulator": 1}


@dataclass
class Lease:
    identifier: str
    fd: int
    owner: int
    targets: tuple


@contextmanager
def records_lock():
    fd = os.open(v1.STATE / "capacity.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def records():
    result = []
    for path in v1.STATE.glob("capacity-*.json"):
        record = json.loads(path.read_text())
        if (not isinstance(record, dict) or record.get("status") not in ("ACTIVE", "UNKNOWN", "CLOSED")
                or record.get("kind") not in LIMITS or not isinstance(record.get("devices"), dict)
                or any(not isinstance(k, str) or not k.isdigit() or type(v) is not int or v < 0
                       for k, v in record["devices"].items())):
            raise ValueError("Unverifiable capacity record")
        if record["status"] != "CLOSED":
            result.append(record)
    return result


def targets_for(requirements):
    """Combine distinct output requirements on the same filesystem once."""
    targets = {}
    seen = set()
    for path, size in requirements:
        path = Path(path).resolve(strict=True)
        if not path.is_dir() or path in seen or type(size) is not int or size < 0:
            raise ValueError("Invalid or duplicate capacity target")
        seen.add(path)
        device = str(path.stat().st_dev)
        if device not in targets:
            targets[device] = [path, 0]
        targets[device][1] += size
    return targets


def reserve(kind, requirements, verify):
    """Atomically admit a verified operation; occupied disks fail closed.

    An active operation's real allocation is not yet measurable reliably.
    Another operation on that filesystem is deferred, rather than subtracting
    already-consumed bytes twice or pretending the remaining reservation is known.
    """
    requirements = tuple(requirements)
    if kind not in LIMITS or not callable(verify) or verify(kind, requirements) is not True:
        raise ValueError("Unverified capacity request")
    v1.require_verified_transition()
    v1.private_dir(v1.HOME)
    v1.private_dir(v1.STATE)
    fd = os.open(v1.STATE / "heavy.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Heavy operation is active") from None
        targets = targets_for(requirements)
        with records_lock():
            v1.check_unresolved_runs()
            active = records()
            if sum(record["kind"] == kind for record in active) >= LIMITS[kind]:
                raise ValueError("Capacity slot is unavailable")
            if any(set(targets) & set(record["devices"]) for record in active):
                raise ValueError("Filesystem reservation is uncertain")
            floor, percent = v1.disk_limits()
            for path, peak in targets.values():
                usage = v1.shutil.disk_usage(path)
                minimum = max(floor * v1.GIB, usage.total * percent / 100)
                if usage.free - peak < minimum:
                    raise ValueError("Insufficient disk reserve")
            identifier = uuid.uuid4().hex
            record = {"status": "ACTIVE", "kind": kind,
                      "devices": {dev: value[1] for dev, value in targets.items()},
                      "owner_pid": os.getpid(), "id": identifier}
            v1.save(v1.STATE / ("capacity-" + identifier + ".json"), record)
        return Lease(identifier, fd, os.getpid(), tuple(path for path, _ in targets.values()))
    except BaseException:
        os.close(fd)
        raise


def reconcile(identifier, verify=None):
    """Owner transition for a capacity record with independent quiescence proof."""
    from scripts import guard_recovery
    return guard_recovery._owner_reconcile("capacity", identifier, verify)


def finish(lease, verify_quiescent=None):
    """Close only after verified quiescence; unknown ownership remains retained."""
    if lease.owner != os.getpid() or lease.fd < 0:
        raise ValueError("Not the active reservation owner")
    try:
        with records_lock():
            path = v1.STATE / ("capacity-" + lease.identifier + ".json")
            record = json.loads(path.read_text())
            if record.get("id") != lease.identifier or record.get("status") != "ACTIVE":
                raise ValueError("Unverifiable reservation")
            verified = callable(verify_quiescent) and verify_quiescent() is True
            record["status"] = "CLOSED" if verified else "UNKNOWN"
            v1.save(path, record)
            return record["status"]
    finally:
        os.close(lease.fd)
        lease.fd = -1


def _monitor(lease, process, identity, source, interval=0.1):
    """Stop only this owned child on unsafe free space; never infer quiescence."""
    if lease.owner != os.getpid() or lease.fd < 0 or not math.isfinite(interval) or interval <= 0:
        raise ValueError("Invalid monitoring request")
    while True:
        try:
            floor, percent = v1.disk_limits()
            for path in lease.targets:
                usage = v1.shutil.disk_usage(path)
                if usage.free < max(floor * v1.GIB, usage.total * percent / 100):
                    return "disk_limit", guard_process.cancel_child(process, identity, source, 1)
        except (OSError, ValueError):
            return "disk_unknown", guard_process.cancel_child(process, identity, source, 1)
        try:
            process.wait(timeout=interval)
            return "exited", guard_process.observe_group(identity, source)
        except subprocess.TimeoutExpired:
            continue


def run(kind, requirements, command, verify, verify_quiescent=None, interval=0.1,
        verify_no_handoff=None):
    """Run only a trusted non-detaching command with an inherited shared lock.

    The verifier must bind the exact command and establish that its work cannot
    detach or be handed off. No real source of that proof is supplied here.
    """
    if (not callable(verify) or not isinstance(command, (tuple, list)) or not command
            or not all(isinstance(arg, str) and arg for arg in command)):
        raise ValueError("Unverified command")
    command = tuple(command)
    if not callable(verify_no_handoff) or verify_no_handoff(command) is not True:
        raise ValueError("Unverified process containment")
    source = guard_process.MacProcessSource()
    lease = reserve(kind, requirements, lambda k, r: verify(k, r, command))
    process = None
    identity = None
    try:
        process = subprocess.Popen(command, pass_fds=(lease.fd,), start_new_session=True)
        identity = guard_process.capture(process, source)
        path = v1.STATE / ("capacity-" + lease.identifier + ".json")
        with records_lock():
            record = json.loads(path.read_text())
            record["identity"] = asdict(identity)
            v1.save(path, record)
        outcome, observation = _monitor(lease, process, identity, source, interval)
        with records_lock():
            record = json.loads(path.read_text())
            record["observation"] = observation
            v1.save(path, record)
        status = finish(lease, (lambda: verify_quiescent(identity, observation))
                        if outcome == "exited" and observation.get("reason") == "absence_not_containment"
                        and callable(verify_quiescent) else None)
        return {"outcome": outcome, "status": status, "exit_code": process.returncode}
    except BaseException:
        if process is not None and identity is not None and process.poll() is None:
            guard_process.cancel_child(process, identity, source, 1)
        if lease.fd >= 0:
            finish(lease)
        raise
