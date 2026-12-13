"""Inert, local-only adapter staging in a verified disposable Lab directory.

No client registration, activation, settings changes, or launcher changes occur.
The host must independently verify root ownership and exclusive access.
"""

from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import uuid

from scripts import resource_guard as v1


VERSION = 1
FILES = (
    "adapters/bridge-transport.mjs",
    "adapters/decision-effect.mjs",
    "adapters/opencode/index.mjs",
    "adapters/codex/index.mjs",
    "adapters/claude-code/index.mjs",
    "scripts/guard_bridge.py",
    "scripts/guard_contract.py",
)
MAX_FILE = 2 * 1024 * 1024
SOURCE = Path(__file__).resolve().parent.parent


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _open_directory(path):
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Unsafe directory")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        return fd
    except BaseException:
        os.close(fd)
        raise


def _root(root, action, verify):
    path = Path(root)
    temporary, _ = v1._validated_temp_root()
    parent = temporary / "engineering-skills-lab" / "offline-bundles"
    if path.parent != parent or not re.fullmatch("[a-f0-9]{32}", path.name):
        raise ValueError("Root is outside disposable Lab staging")
    fd = _open_directory(path)
    try:
        info = os.fstat(fd)
        if (info.st_uid != os.getuid() or info.st_mode & 0o077 or not callable(verify)
                or verify(action, path, _identity(info)) is not True):
            raise ValueError("Unverified private staging root")
        return path, fd
    except BaseException:
        os.close(fd)
        raise


def _lock(fd, create=True):
    if not create:
        lock = os.open(".bundle.lock", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        info = os.fstat(lock)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            os.close(lock)
            raise ValueError("Invalid staging lock")
        fcntl.flock(lock, fcntl.LOCK_EX)
        return lock
    try:
        lock = os.open(".bundle.lock", os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW,
                       0o600, dir_fd=fd)
    except FileExistsError:
        lock = os.open(".bundle.lock", os.O_RDWR | os.O_NOFOLLOW, dir_fd=fd)
    info = os.fstat(lock)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        os.close(lock)
        raise ValueError("Invalid staging lock")
    fcntl.flock(lock, fcntl.LOCK_EX)
    return lock


def _reverify(path, root_fd, action, verify):
    current = _open_directory(path)
    try:
        original, observed = os.fstat(root_fd), os.fstat(current)
        if ((original.st_dev, original.st_ino) != (observed.st_dev, observed.st_ino)
                or verify(action, path, _identity(observed)) is not True):
            raise ValueError("Staging ownership changed")
    finally:
        os.close(current)


def _read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > MAX_FILE:
            raise ValueError("Unverifiable bundle file")
        chunks = []
        remaining = MAX_FILE + 1
        while remaining:
            chunk = os.read(fd, min(65536, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
        if len(data) > MAX_FILE or _identity(os.fstat(fd)) != _identity(before):
            raise ValueError("Bundle file changed")
        return data, _identity(before)
    finally:
        os.close(fd)


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _mkdir(path):
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        pass
    fd = _open_directory(path)
    try:
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Unverified staging directory")
    finally:
        os.close(fd)


def _atomic_create(path, data):
    temporary = path.parent / (".guard-part-" + uuid.uuid4().hex)
    fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path, follow_symlinks=False)
        parent = _open_directory(path.parent)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)
    finally:
        os.unlink(temporary)


def _snapshot():
    result = {}
    for name in FILES:
        parent = _open_directory(SOURCE / Path(name).parent)
        os.close(parent)
        data, _ = _read(SOURCE / name)
        result[name] = data
    return result


def _manifest(files):
    root, identity = v1._validated_temp_root()
    return json.dumps({"version": VERSION, "temp_root": [str(root), *identity],
                       "files": {name: _digest(files[name]) for name in FILES}},
                      sort_keys=True, separators=(",", ":")).encode()


def _bundle(root, identifier):
    if not isinstance(identifier, str) or not re.fullmatch("[a-f0-9]{64}", identifier):
        raise ValueError("Invalid bundle ID")
    return root / "bundles" / identifier


def _inspect(bundle, identifier):
    directory = _open_directory(bundle)
    os.close(directory)
    data, manifest_identity = _read(bundle / "manifest.json")
    if _digest(data) != identifier:
        raise ValueError("Bundle manifest changed")
    manifest = json.loads(data)
    if (not isinstance(manifest, dict) or manifest.get("version") != VERSION
            or set(manifest) != {"version", "files", "temp_root"} or not isinstance(manifest["files"], dict)
            or set(manifest["files"]) != set(FILES)
            or any(not isinstance(x, str) or not re.fullmatch("[a-f0-9]{64}", x)
                   for x in manifest["files"].values())):
        raise ValueError("Invalid bundle manifest")
    root = v1._verify_temp_root(manifest["temp_root"])
    if bundle.parents[4] != root:
        raise ValueError("Bundle temporary root changed")
    identities = [("manifest.json", manifest_identity)]
    for name in FILES:
        parent = _open_directory(bundle / Path(name).parent)
        os.close(parent)
        content, identity = _read(bundle / name)
        if _digest(content) != manifest["files"][name]:
            raise ValueError("Bundle file changed")
        identities.append((name, identity))
    return tuple(identities)


def stage(root, verify=None):
    path, root_fd = _root(root, "stage", verify)
    lock = None
    try:
        lock = _lock(root_fd)
        _reverify(path, root_fd, "stage", verify)
        files = _snapshot()
        manifest = _manifest(files)
        identifier = _digest(manifest)
        usage = os.fstatvfs(root_fd)
        floor, percent = v1.disk_limits()
        required = sum(map(len, files.values())) + len(manifest)
        if usage.f_bavail * usage.f_frsize - required < max(
                floor * v1.GIB, usage.f_blocks * usage.f_frsize * percent / 100):
            raise ValueError("Insufficient disk reserve")
        _mkdir(path / "bundles")
        bundle = _bundle(path, identifier)
        _mkdir(bundle)
        for name, content in files.items():
            target = bundle / name
            current = bundle
            for part in Path(name).parts[:-1]:
                current /= part
                _mkdir(current)
            try:
                _atomic_create(target, content)
            except FileExistsError:
                if _read(target)[0] != content:
                    raise ValueError("Existing staged file differs") from None
        try:
            _atomic_create(bundle / "manifest.json", manifest)
        except FileExistsError:
            if _read(bundle / "manifest.json")[0] != manifest:
                raise ValueError("Existing manifest differs") from None
        _inspect(bundle, identifier)
        return identifier
    finally:
        if lock is not None:
            os.close(lock)
        os.close(root_fd)


@dataclass(frozen=True)
class RollbackPreview:
    identifier: str
    identities: tuple
    temp_root: tuple


def preview_rollback(root, identifier, verify=None):
    path, root_fd = _root(root, "preview", verify)
    lock = None
    try:
        lock = _lock(root_fd, create=False)
        _reverify(path, root_fd, "preview", verify)
        root, identity = v1._validated_temp_root()
        identities = _inspect(_bundle(path, identifier), identifier)
        v1._verify_temp_root([str(root), *identity])
        return RollbackPreview(identifier, identities, (str(root), *identity))
    finally:
        if lock is not None:
            os.close(lock)
        os.close(root_fd)


def rollback(root, preview, verify=None):
    if (not isinstance(preview, RollbackPreview)
            or tuple(name for name, _ in preview.identities) != ("manifest.json", *FILES)):
        raise ValueError("Prior rollback preview required")
    v1._verify_temp_root(list(preview.temp_root))
    path, root_fd = _root(root, "rollback", verify)
    lock = None
    try:
        lock = _lock(root_fd)
        _reverify(path, root_fd, "rollback", verify)
        bundle = _bundle(path, preview.identifier)
        receipt = json.dumps({"bundle": preview.identifier, "identities": preview.identities,
                              "temp_root": preview.temp_root},
                             separators=(",", ":")).encode()
        receipt_path = path / (".rollback-" + _digest(receipt) + ".json")
        try:
            existing, _ = _read(receipt_path)
            if existing != receipt:
                raise ValueError("Rollback receipt changed")
            resumed = True
        except FileNotFoundError:
            if _inspect(bundle, preview.identifier) != preview.identities:
                raise ValueError("Rollback preview changed")
            _atomic_create(receipt_path, receipt)
            resumed = False
        # Validate the complete remaining set before deleting any file.
        remaining = []
        for name, identity in preview.identities:
            target = bundle / name
            parent = _open_directory(target.parent)
            os.close(parent)
            try:
                _, current = _read(target)
            except FileNotFoundError:
                if resumed:
                    continue
                raise ValueError("Rollback target disappeared") from None
            if current != identity:
                raise ValueError("Rollback target changed")
            remaining.append((name, identity))
        # The verifier guarantees no consumers and exclusive mutation throughout.
        v1._verify_temp_root(list(preview.temp_root))
        _reverify(path, root_fd, "rollback", verify)
        for name, identity in reversed(remaining):
            target = bundle / name
            _, current = _read(target)
            if current != identity:
                raise ValueError("Rollback target changed")
            target.unlink()
        return "ROLLED_BACK"
    finally:
        if lock is not None:
            os.close(lock)
        os.close(root_fd)


def resume_rollback(root, receipt_id, verify=None):
    """Reconstruct a prior preview from a validated, retained rollback receipt."""
    if not isinstance(receipt_id, str) or not re.fullmatch("[a-f0-9]{64}", receipt_id):
        raise ValueError("Invalid rollback receipt ID")
    path, root_fd = _root(root, "resume", verify)
    lock = None
    try:
        lock = _lock(root_fd)
        _reverify(path, root_fd, "resume", verify)
        data, _ = _read(path / (".rollback-" + receipt_id + ".json"))
        if _digest(data) != receipt_id:
            raise ValueError("Rollback receipt changed")
        record = json.loads(data)
        if (not isinstance(record, dict) or set(record) != {"bundle", "identities", "temp_root"}
                or not isinstance(record["bundle"], str)
                or not re.fullmatch("[a-f0-9]{64}", record["bundle"])
                or not isinstance(record["identities"], list)
                or len(record["identities"]) != len(FILES) + 1):
            raise ValueError("Invalid rollback receipt")
        v1._verify_temp_root(record["temp_root"])
        identities = []
        for item in record["identities"]:
            if (not isinstance(item, list) or len(item) != 2 or not isinstance(item[0], str)
                    or not isinstance(item[1], list) or len(item[1]) != 5
                    or any(type(value) is not int or value < 0 for value in item[1])):
                raise ValueError("Invalid rollback receipt")
            identities.append((item[0], tuple(item[1])))
        if tuple(name for name, _ in identities) != ("manifest.json", *FILES):
            raise ValueError("Invalid rollback receipt")
        preview = RollbackPreview(record["bundle"], tuple(identities), tuple(record["temp_root"]))
    finally:
        if lock is not None:
            os.close(lock)
        os.close(root_fd)
    # rollback reacquires the lock, revalidates the receipt, root and every
    # remaining file, and obtains fresh no-consumer/exclusivity proof.
    return rollback(root, preview, verify)


def doctor(root, identifier, client, version, config, tool_path, verify=None, probe=None):
    """Read-only report: stage integrity does not imply client activity."""
    if not all(isinstance(x, str) and x for x in (client, version, config, tool_path)):
        raise ValueError("Incomplete doctor scope")
    path, root_fd = _root(root, "doctor", verify)
    try:
        try:
            _inspect(_bundle(path, identifier), identifier)
            integrity = "VERIFIED"
        except (OSError, ValueError, json.JSONDecodeError):
            integrity = "DEGRADED"
        scope = (client, version, config, tool_path)
        facts = probe(scope) if callable(probe) else None
        if not isinstance(facts, dict):
            facts = {}
        return {"scope": scope, "integrity": integrity,
                "registration": facts.get("registration", "UNKNOWN")
                if facts.get("registration") in ("VERIFIED", "DEGRADED") else "UNKNOWN",
                "activation": facts.get("activation", "UNKNOWN")
                if facts.get("activation") in ("VERIFIED", "DEGRADED") else "UNKNOWN",
                "last_verified_probe": facts.get("last_verified_probe", "UNKNOWN")
                if isinstance(facts.get("last_verified_probe"), str) else "UNKNOWN"}
    finally:
        os.close(root_fd)
