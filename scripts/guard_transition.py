"""Offline transition evidence boundary; it never enables the launcher gate.

Callbacks are trusted host dependencies, not agent-provided proof. No production
implementation exists. The only state change is a conservative preparation
journal; no launcher, settings, descriptor contents, or transfer ledger changes.
"""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import uuid

from scripts import guard_capacity, guard_recovery, guard_runtime, guard_transfer
from scripts import resource_guard as v1


@dataclass(frozen=True)
class EvidenceScope:
    action: str
    identifier: str
    root: str
    root_identity: tuple
    state_identity: tuple
    lock_identity: tuple
    descriptors: tuple
    max_bytes: int


def _identity(info):
    return (info.st_dev, info.st_ino)


def _open_directory(path):
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Invalid Lab root")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def _private(info, directory=False):
    return ((stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            and info.st_uid == os.getuid() and not info.st_mode & 0o077
            and (directory or info.st_nlink == 1))


@contextmanager
def _locked_root():
    if v1.STATE != v1.HOME / "state":
        raise ValueError("Mismatched Lab state root")
    root = _open_directory(v1.HOME)
    try:
        state = os.open("state", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root)
        try:
            lock = os.open("heavy.lock", os.O_RDWR | os.O_NOFOLLOW, dir_fd=state)
            try:
                if not (_private(os.fstat(root), True) and _private(os.fstat(state), True)
                        and _private(os.fstat(lock))):
                    raise ValueError("Unverified root or lock")
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                yield root, state, lock
            finally:
                os.close(lock)
        finally:
            os.close(state)
    finally:
        os.close(root)


def _scope(action, identifier, pairs, max_bytes, root, state, lock):
    if (not re.fullmatch("[a-f0-9]{32}", identifier) or type(max_bytes) is not int
            or max_bytes < 0):
        raise ValueError("Invalid transition scope")
    descriptors = guard_transfer._descriptors(pairs)
    return EvidenceScope(action, identifier, str(v1.HOME), _identity(os.fstat(root)),
                         _identity(os.fstat(state)), _identity(os.fstat(lock)),
                         descriptors, max_bytes)


def _recheck(scope, pairs, root, state, lock):
    fresh_root = _open_directory(v1.HOME)
    try:
        named_state = os.stat("state", dir_fd=fresh_root, follow_symlinks=False)
        named_lock = os.stat("heavy.lock", dir_fd=state, follow_symlinks=False)
        if (not _private(os.fstat(fresh_root), True) or not _private(named_state, True)
                or not _private(named_lock) or _identity(os.fstat(fresh_root)) != scope.root_identity
                or _identity(os.fstat(root)) != scope.root_identity
                or _identity(named_state) != scope.state_identity
                or _identity(os.fstat(state)) != scope.state_identity
                or _identity(named_lock) != scope.lock_identity
                or _identity(os.fstat(lock)) != scope.lock_identity
                or guard_transfer._descriptors(pairs) != scope.descriptors):
            raise ValueError("Transition identity changed")
    finally:
        os.close(fresh_root)


def _other_records(own_name=None):
    """Check existing owners under the heavy lock; never alter their records."""
    state_fd = os.open(v1.STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for pattern in ("run-*.json", "v2-run-*.json", "capacity-*.json", "resource-*.json",
                        "v2-budget-*.json", "transition-*.json"):
            for path in v1.STATE.glob(pattern):
                if path.name == own_name:
                    continue
                record = guard_recovery._read_record(state_fd, path.name)
                if pattern in ("run-*.json", "v2-run-*.json"):
                    if record.get("status") not in ("PASS", "FAIL"):
                        raise ValueError("Unresolved run")
                    legacy = pattern == "run-*.json"
                    identifier = path.name[4:-5] if legacy else path.name[7:-5]
                    if (not re.fullmatch("[a-f0-9]{32}" if legacy else "[a-f0-9]{64}", identifier)
                            or record.get("run" if legacy else "request") != identifier
                            or type(record.get("pid" if legacy else "owner_pid")) is not int
                            or record.get("pid" if legacy else "owner_pid") <= 0
                            or (not legacy and record.get("version") != 1)):
                        raise ValueError("Unverifiable run")
                elif pattern == "capacity-*.json":
                    if record.get("status") != "CLOSED":
                        raise ValueError("Unresolved capacity")
                    identifier = path.name[9:-5]
                    if (not re.fullmatch("[a-f0-9]{32}", identifier)
                            or record.get("id") != identifier or record.get("kind") not in guard_capacity.LIMITS
                            or type(record.get("owner_pid")) is not int or record["owner_pid"] <= 0
                            or not isinstance(record.get("devices"), dict)
                            or any(not isinstance(k, str) or not k.isdigit() or type(v) is not int or v < 0
                                   for k, v in record["devices"].items())):
                        raise ValueError("Unverifiable capacity")
                elif pattern == "resource-*.json":
                    if record.get("status") != "CLEANED" or record.get("consumers") != []:
                        raise ValueError("Resource ownership is active or uncertain")
                    identifier = path.name[9:-5]
                    if (not re.fullmatch("[a-f0-9]{24}", identifier) or record.get("id") != identifier
                            or not isinstance(record.get("owner"), str) or not record["owner"]
                            or not isinstance(record.get("kind"), str) or not record["kind"]
                            or record.get("scope") not in ("task", "project", "shared")):
                        raise ValueError("Unverifiable resource")
                elif pattern == "v2-budget-*.json":
                    if guard_runtime.load_ledger(path) != record:
                        raise ValueError("Unverifiable transfer ledger")
                else:
                    require_closed_record(path)
    finally:
        os.close(state_fd)


def require_closed_record(path):
    """Existing Guard entry points block on every unfinished or corrupt journal."""
    if not re.fullmatch(r"transition-[a-f0-9]{32}\.json", path.name):
        raise ValueError("Invalid transition journal")
    state_fd = os.open(v1.STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        record = guard_recovery._read_record(state_fd, path.name)
    finally:
        os.close(state_fd)
    if (set(record) != {"version", "id", "status", "scope", "authority", "rollback_authority"}
            or record.get("version") != 1 or record.get("id") != path.name[11:-5]
            or record.get("status") != "ROLLED_BACK"
            or any(not isinstance(record.get(key), str)
                   or not re.fullmatch("[a-f0-9]{64}", record[key])
                   for key in ("scope", "authority", "rollback_authority"))):
        raise ValueError("Unfinished or unverifiable transition requires reconciliation")


def _verified(scope, authority, environment, descriptors):
    if not all(callable(x) for x in (authority, environment, descriptors)):
        raise ValueError("Trusted transition evidence unavailable")
    # Authority authenticates issuer and exact scope; the other verifiers prove
    # locality, exclusivity, old-launcher reachability, consumers and rollback.
    reference = authority(scope)
    if (not isinstance(reference, str) or not re.fullmatch("[a-f0-9]{64}", reference)
            or environment(scope) is not True or descriptors(scope) is not True):
        raise ValueError("Transition evidence not verified")
    return reference


def _journal_digest(scope):
    data = asdict(scope)
    data.pop("action")
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@contextmanager
def _capacity_lock(state):
    fd = os.open("capacity.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600, dir_fd=state)
    try:
        if not _private(os.fstat(fd)):
            raise ValueError("Unverified capacity lock")
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _save(name, record, state):
    temporary = ".transition-part-" + uuid.uuid4().hex
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600, dir_fd=state)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(record, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, name, src_dir_fd=state, dst_dir_fd=state)
        os.fsync(state)
    finally:
        try:
            os.unlink(temporary, dir_fd=state)
        except FileNotFoundError:
            pass


def prepare(identifier, pairs, max_bytes, *, authority=None, environment=None, descriptors=None):
    v1.require_verified_transition()
    with _locked_root() as (root, state, lock):
        scope = _scope("prepare", identifier, pairs, max_bytes, root, state, lock)
        reference = _verified(scope, authority, environment, descriptors)
        _recheck(scope, pairs, root, state, lock)
        with _capacity_lock(state):
            _other_records()
            _recheck(scope, pairs, root, state, lock)
            name = "transition-" + identifier + ".json"
            record = {"version": 1, "id": identifier, "status": "PREPARED",
                      "scope": _journal_digest(scope), "authority": reference}
            # No overwrite, including of a previous or uncertain journal.
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=state)
            try:
                with os.fdopen(fd, "w") as stream:
                    json.dump(record, stream, sort_keys=True)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.fsync(state)
            except BaseException:
                # A partial record is intentionally retained as a blocker.
                raise
            return "PREPARED"


def rollback(identifier, pairs, max_bytes, *, authority=None, environment=None, descriptors=None):
    v1.require_verified_transition()
    with _locked_root() as (root, state, lock):
        scope = _scope("rollback", identifier, pairs, max_bytes, root, state, lock)
        reference = _verified(scope, authority, environment, descriptors)
        name = "transition-" + identifier + ".json"
        _recheck(scope, pairs, root, state, lock)
        with _capacity_lock(state):
            record = guard_recovery._read_record(state, name)
            if (record.get("version") != 1 or record.get("id") != identifier
                    or record.get("scope") != _journal_digest(scope)
                    or record.get("status") not in ("PREPARED", "ROLLED_BACK")
                    or set(record) != ({"version", "id", "status", "scope", "authority"}
                                       if record.get("status") == "PREPARED" else
                                       {"version", "id", "status", "scope", "authority",
                                        "rollback_authority"})
                    or not isinstance(record.get("authority"), str)
                    or not re.fullmatch("[a-f0-9]{64}", record["authority"])
                    or (record.get("status") == "ROLLED_BACK"
                        and (not isinstance(record.get("rollback_authority"), str)
                             or not re.fullmatch("[a-f0-9]{64}", record["rollback_authority"])))):
                raise ValueError("Unverifiable transition journal")
            _other_records(name)
            _recheck(scope, pairs, root, state, lock)
            if record["status"] == "ROLLED_BACK":
                return "ROLLED_BACK"
            record["status"] = "ROLLED_BACK"
            record["rollback_authority"] = reference
            _save(name, record, state)
            return "ROLLED_BACK"
