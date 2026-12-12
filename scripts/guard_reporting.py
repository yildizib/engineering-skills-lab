"""Redacted decision-only logs, with explicit bounded retention maintenance."""

from contextlib import contextmanager
import fcntl
import json
import math
import os
from pathlib import Path
import re
import stat
import time
import uuid

from scripts import resource_guard as v1


MAX_BYTES = 8 * 1024 * 1024
MAX_AGE = 14 * 24 * 60 * 60
_NAME = re.compile(r"decision-[a-f0-9]{32}\.json$")
_DECISIONS = {"ALLOW", "DENY", "DEFER", "REUSE", "REQUIRE_APPROVAL", "UNKNOWN"}
_REASONS = {"authority", "capacity", "disk", "reuse", "policy", "unknown"}


@contextmanager
def _locked(root):
    # Only the dedicated private Lab directory, never the state/evidence root.
    path = Path(root)
    if not path.is_absolute() or path != v1.HOME / "decision-logs" or ".." in path.parts:
        raise ValueError("Invalid decision log root")
    directory = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                              dir_fd=directory)
            os.close(directory)
            directory = next_fd
        info = os.fstat(directory)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Decision log root must be private")
    except BaseException:
        os.close(directory)
        raise
    try:
        lock = os.open(".decision.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600,
                       dir_fd=directory)
        try:
            if not stat.S_ISREG(os.fstat(lock).st_mode) or os.fstat(lock).st_nlink != 1:
                raise ValueError("Invalid log lock")
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield directory
        finally:
            os.close(lock)
    finally:
        os.close(directory)


def _entries(directory):
    entries = []
    with os.scandir(directory) as iterator:
        for item in iterator:
            if not _NAME.fullmatch(item.name):
                continue
            if len(entries) >= 10000:
                raise ValueError("Too many decision logs")
            info = os.stat(item.name, dir_fd=directory, follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 4096:
                raise ValueError("Unverifiable decision log")
            fd = os.open(item.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            try:
                opened = os.fstat(fd)
                if (opened.st_dev, opened.st_ino, opened.st_size, opened.st_nlink) != (
                        info.st_dev, info.st_ino, info.st_size, 1):
                    raise ValueError("Decision log changed")
                data = json.loads(os.read(fd, 4097))
                if (not isinstance(data, dict) or set(data) !=
                        {"decision", "reason", "measurement", "value", "time"}
                        or data["decision"] not in _DECISIONS or data["reason"] not in _REASONS
                        or data["measurement"] not in ("unknown", "estimated", "measured")
                        or type(data["time"]) not in (int, float) or not math.isfinite(data["time"])
                        or data["time"] < 0
                        or (data["measurement"] == "unknown" and data["value"] is not None)
                        or (data["measurement"] != "unknown" and
                            (type(data["value"]) not in (int, float)
                             or not math.isfinite(data["value"]) or data["value"] < 0))):
                    raise ValueError("Invalid decision log")
            finally:
                os.close(fd)
            entries.append((item.name, info))
    return entries


def record(root, decision, reason, measurement="unknown", value=None, now=None):
    """Write only fixed categories and numeric metrics, never caller text."""
    if (decision not in _DECISIONS or reason not in _REASONS
            or measurement not in ("measured", "estimated", "unknown")
            or (measurement == "unknown" and value is not None)
            or (measurement != "unknown" and
                (type(value) not in (int, float) or not math.isfinite(value) or value < 0))):
        raise ValueError("Invalid redacted decision")
    now = time.time() if now is None else now
    if type(now) not in (int, float) or not math.isfinite(now) or now < 0:
        raise ValueError("Invalid timestamp")
    data = json.dumps({"decision": decision, "reason": reason, "measurement": measurement,
                       "value": value, "time": now}, separators=(",", ":")).encode()
    with _locked(root) as directory:
        # Do not rotate or delete while observing; refuse an over-budget write.
        if sum(info.st_size for _, info in _entries(directory)) + len(data) > MAX_BYTES:
            return False
        name = "decision-" + uuid.uuid4().hex + ".json"
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        except BaseException:
            os.unlink(name, dir_fd=directory)
            raise
        return True


def summary(root):
    """Return category counts, never raw log contents or caller paths."""
    counts = {decision: 0 for decision in sorted(_DECISIONS)}
    with _locked(root) as directory:
        for name, info in _entries(directory):
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            try:
                opened = os.fstat(fd)
                if (opened.st_dev, opened.st_ino, opened.st_size, opened.st_nlink) != (
                        info.st_dev, info.st_ino, info.st_size, 1):
                    raise ValueError("Decision log changed")
                data = json.loads(os.read(fd, 4097))
                if (not isinstance(data, dict) or set(data) !=
                        {"decision", "reason", "measurement", "value", "time"}
                        or data["decision"] not in _DECISIONS or data["reason"] not in _REASONS
                        or data["measurement"] not in ("unknown", "estimated", "measured")):
                    raise ValueError("Invalid decision log")
                counts[data["decision"]] += 1
            finally:
                os.close(fd)
    return counts


def rotate(root, *, verify=None, now=None):
    """Explicit maintenance only; remove expired or oldest decision files."""
    now = time.time() if now is None else now
    if (not callable(verify) or verify(root) is not True or type(now) not in (int, float)
            or not math.isfinite(now) or now < 0):
        raise ValueError("Unverified log maintenance")
    v1.require_verified_transition()
    with _locked(root) as directory:
        entries = sorted(_entries(directory), key=lambda item: (item[1].st_mtime_ns, item[0]))
        total = sum(info.st_size for _, info in entries)
        removed = 0
        if any(info.st_mtime > now for _, info in entries):
            raise ValueError("Future log timestamp")
        for name, info in entries:
            if now - info.st_mtime < MAX_AGE and total <= MAX_BYTES:
                continue
            current = os.stat(name, dir_fd=directory, follow_symlinks=False)
            if (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns,
                    current.st_nlink) != (info.st_dev, info.st_ino, info.st_size,
                                          info.st_mtime_ns, 1):
                raise ValueError("Decision log changed")
            os.unlink(name, dir_fd=directory)
            total -= info.st_size
            removed += 1
        return {"removed": removed, "remaining_bytes": total}
