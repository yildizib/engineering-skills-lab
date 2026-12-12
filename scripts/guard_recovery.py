"""Bounded, read-only inventory of Lab records; transitions remain owner-owned."""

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
