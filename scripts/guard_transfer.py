"""Bounded local-FD transfer foundation; no production authority or network.

The trusted integrator must authenticate the request, bind the exact open file
descriptors and byte bound, establish the filesystems are local, enforce exclusive
ownership of offsets and unpublished outputs, and provide real user-approval
verification. None of those sources exists here. A regular file alone is not proof
of local storage. The launcher transition gate remains closed by default.
"""

from dataclasses import replace
import fcntl
import json
import os
import stat
import time

from scripts import guard_contract as contract
from scripts import guard_runtime as runtime
from scripts import resource_guard as v1


def _fd_identity(fd):
    if type(fd) is not int or fd < 0:
        raise ValueError("Invalid file descriptor")
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Only regular local file descriptors are supported")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _descriptors(attempts):
    if not isinstance(attempts, (list, tuple)) or not 1 <= len(attempts) <= 3:
        raise ValueError("One to three preopened attempts are required")
    result = []
    outputs = set()
    sources = set()
    for pair in attempts:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("Invalid attempt descriptors")
        source, destination = pair
        source_id = _fd_identity(source)
        destination_id = _fd_identity(destination)
        if source_id[:2] == destination_id[:2]:
            raise ValueError("Source and destination must differ")
        source_flags = fcntl.fcntl(source, fcntl.F_GETFL)
        destination_flags = fcntl.fcntl(destination, fcntl.F_GETFL)
        if (source_flags & os.O_ACCMODE == os.O_WRONLY
                or destination_flags & os.O_ACCMODE == os.O_RDONLY
                or destination_flags & os.O_APPEND
                or os.lseek(source, 0, os.SEEK_CUR) != 0
                or os.lseek(destination, 0, os.SEEK_CUR) != 0
                or destination_id[2] != 0):
            raise ValueError("Descriptors require readable input and empty exclusive output at offset zero")
        if destination_id[:2] in outputs:
            raise ValueError("Duplicate output")
        sources.add(source_id[:2])
        outputs.add(destination_id[:2])
        result.append((source, destination, source_id, destination_id))
    if sources & outputs:
        raise ValueError("Output aliases an input")
    return tuple(result)


def _space(fd, remaining=0):
    usage = os.fstatvfs(fd)
    floor, percent = v1.disk_limits()
    return usage.f_bavail * usage.f_frsize - remaining >= max(
        floor * v1.GIB, usage.f_blocks * usage.f_frsize * percent / 100)


def _save_ledger(path, ledger):
    v1.save(path, ledger)
    fd = os.open(v1.STATE, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _copy_attempt(source, destination, source_id, destination_id, limit, transferred):
    position = 0
    written_total = 0
    while True:
        current = _fd_identity(source)
        output = _fd_identity(destination)
        if (current != source_id or output[:2] != destination_id[:2]
                or output[2] != written_total
                or os.lseek(source, 0, os.SEEK_CUR) != position
                or os.lseek(destination, 0, os.SEEK_CUR) != written_total):
            raise ValueError("Descriptor identity, content or offset changed")
        if not _space(destination):
            return "disk_limit", transferred
        if position >= current[2]:
            os.fsync(destination)
            if (_fd_identity(source) != source_id or _fd_identity(destination) != output
                    or os.lseek(source, 0, os.SEEK_CUR) != position
                    or os.lseek(destination, 0, os.SEEK_CUR) != written_total):
                raise ValueError("Descriptor changed during completion")
            return "complete", transferred
        remaining = limit - transferred
        if remaining <= 0:
            return "limit", transferred
        try:
            data = os.read(source, min(65536, remaining))
        except OSError:
            return "read_failure", transferred
        if not data:
            raise ValueError("Unexpected source end")
        if len(data) > remaining:
            raise ValueError("Read exceeded reserved bound")
        # Charge source bytes once, including a chunk only partly written.
        transferred += len(data)
        position += len(data)
        view = memoryview(data)
        while view:
            if not _space(destination):
                return "disk_limit", transferred
            try:
                written = os.write(destination, view)
            except OSError:
                return "write_failure", transferred
            if written <= 0 or written > len(view):
                raise ValueError("Unverifiable write result")
            view = view[written:]
            written_total += written


def transfer(request, attempts, approval=None, verify_request=None,
             verify_user_approval=None, verify_descriptors=None):
    """Reserve and settle one owned transfer; all production trust is external.

    Each attempted pair is an already-open local regular source and destination.
    Only the first pair is used: local I/O errors are not network retries.
    Unexpected exceptions, process death, changed source identity and uncertain
    completion retain the full reservation and an unresolved record. Completed
    or known failed attempts settle to counted bytes. This does not publish or
    verify an artifact.
    """
    if (not isinstance(request, contract.Request) or not callable(verify_request)
            or not callable(verify_descriptors) or not contract.valid_identity(request.identity)):
        return {"decision": "DENY", "reason": "unverified_request"}
    if request.command or request.operation != "download":
        return {"decision": "DENY", "reason": "unsupported_operation"}
    if not contract.nonnegative_integer(request.requested_bytes):
        return {"decision": "DENY", "reason": "unknown_or_invalid_cost"}
    v1.require_verified_transition()
    with v1.reservation():
        scope = runtime.key(json.dumps([request.identity.project, request.identity.parent],
                                       separators=(",", ":")))
        ledger_path = v1.STATE / ("v2-budget-" + scope + ".json")
        ledger = runtime.load_ledger(ledger_path)
        request_key = runtime.key(request.request_id)
        if request_key in ledger["requests"]:
            return {"decision": "DENY", "reason": "duplicate_request"}
        descriptors = _descriptors(attempts)
        current = replace(request, transferred_bytes=ledger["charged"], reserved_bytes=0)
        result = contract.decide(
            current, approval=approval, now=int(time.time()),
            verify_user_approval=verify_user_approval,
            verify_request=lambda value: verify_request(value, descriptors),
        )
        if result.decision != contract.Decision.ALLOW:
            return {"decision": result.decision.value, "reason": result.reason}
        # Host attests exact descriptors, identities, bounds, locality and exclusive
        # ownership; a user-supplied assertion is not a verifier.
        if verify_descriptors(current, descriptors) is not True:
            return {"decision": "DENY", "reason": "unverified_descriptors"}
        if _descriptors(attempts) != descriptors:
            raise ValueError("Descriptors changed during authorization")
        if any(not _space(destination, current.requested_bytes)
               for _, destination, _, _ in descriptors):
            return {"decision": "DEFER", "reason": "disk_budget"}
        needs_approval = ledger["charged"] + current.requested_bytes > contract.DOWNLOAD_LIMIT
        approval_key = runtime.key(approval.approval_id) if needs_approval else None
        if approval_key and approval_key in ledger["approvals"]:
            return {"decision": "DENY", "reason": "approval_already_consumed"}
        record_path = v1.STATE / ("v2-run-" + request_key + ".json")
        record = {"version": 1, "request": request_key, "status": "RUNNING",
                  "owner_pid": os.getpid(), "started": time.time()}
        _save_ledger(record_path, record)
        ledger["requests"][request_key] = current.requested_bytes
        ledger["charged"] += current.requested_bytes
        if approval_key:
            ledger["approvals"].append(approval_key)
        _save_ledger(ledger_path, ledger)
        try:
            source, destination, source_id, destination_id = descriptors[0]
            reason, transferred = _copy_attempt(source, destination, source_id, destination_id,
                                                current.requested_bytes, 0)
            # This local-only operation has no network transient retry.
            ledger["charged"] -= current.requested_bytes - transferred
            ledger["requests"][request_key] = transferred
            _save_ledger(ledger_path, ledger)
            record["status"] = "PASS" if reason == "complete" else "FAIL"
            _save_ledger(record_path, record)
            return {"decision": "ALLOW", "reason": reason, "transferred_bytes": transferred,
                    "attempts": 1}
        finally:
            if record["status"] == "RUNNING":
                record["status"] = "UNKNOWN"
                _save_ledger(record_path, record)
