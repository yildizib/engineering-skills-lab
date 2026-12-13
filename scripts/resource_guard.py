#!/usr/bin/env python3
"""Local, cooperative resource guard for Engineering Skills Lab (POSIX)."""
import argparse
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from types import MappingProxyType

API = 1
GIB = 1024 ** 3
HOME = Path(os.environ.get("ENGINEERING_SKILLS_LAB_HOME", Path.home() / ".engineering-skills-lab"))
STATE = HOME / "state"
TOOLS = ("flutter", "dart", "java", "gradle", "sdkmanager", "docker", "node", "npm",
         "python3", "go", "cargo", "dotnet", "mise", "fvm", "pod", "xcodebuild")


def private_dir(path):
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Mutlak Lab yolu gerekli")
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise ValueError(f"Unsafe Lab directory: {path}")
    return path


def check_unresolved_runs(verify_legacy_release=None, lock_fd=None):
    """Do not infer process death from a released lock or missing PID."""
    for path in list(STATE.glob("run-*.json")) + list(STATE.glob("v2-run-*.json")):
        data, _ = _read_owned_record(path)
        record = json.loads(data)
        if (not isinstance(record, dict) or
                ((record.get("status") not in ("PASS", "FAIL") or _ambiguous_terminal(path, record))
                 and not _trusted_legacy_release(path, data, record, verify_legacy_release, lock_fd))):
            raise ValueError("An unfinished or unverifiable run requires reconciliation")
    for path in STATE.glob("transition-*.json"):
        require_closed_transition(path)


def _read_owned_record(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 65536:
            raise ValueError("Unverifiable run record")
        data = os.read(fd, 65537)
        if len(data) > 65536:
            raise ValueError("Unverifiable run record")
        return data, (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    finally:
        os.close(fd)


def _recover_published_link(path, prefix, validate, repair=True):
    """Finish an interrupted no-clobber link while holding the heavy lock."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return
    try:
        directory = STATE.lstat()
        info = os.fstat(fd)
        if info.st_nlink == 1:
            return
        if (not stat.S_ISDIR(directory.st_mode) or directory.st_uid != os.getuid()
                or directory.st_mode & 0o022 or not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_nlink != 2
                or info.st_size > 65536):
            raise ValueError("Unverifiable interrupted publication")
        data = os.read(fd, 65537)
        if len(data) > 65536 or not validate(data):
            raise ValueError("Unverifiable interrupted publication")
        pattern = re.compile(re.escape(prefix) + r"[a-f0-9]{32}\.tmp")
        matches = []
        for candidate in STATE.iterdir():
            if not pattern.fullmatch(candidate.name):
                continue
            entry = candidate.lstat()
            if (entry.st_dev, entry.st_ino) == (info.st_dev, info.st_ino):
                matches.append(candidate)
        named = path.lstat()
        if len(matches) != 1 or (named.st_dev, named.st_ino) != (info.st_dev, info.st_ino):
            raise ValueError("Unverifiable interrupted publication")
        temporary_info = matches[0].lstat()
        current = os.fstat(fd)
        if ((temporary_info.st_dev, temporary_info.st_ino) != (info.st_dev, info.st_ino)
                or (current.st_dev, current.st_ino, current.st_nlink, current.st_size,
                    current.st_mtime_ns, current.st_ctime_ns)
                != (info.st_dev, info.st_ino, info.st_nlink, info.st_size,
                    info.st_mtime_ns, info.st_ctime_ns)):
            raise ValueError("Interrupted publication changed")
        if not repair:
            return True
        matches[0].unlink()
        directory_fd = os.open(STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        os.close(fd)


def _ambiguous_terminal(path, record):
    return (re.fullmatch(r"run-[a-f0-9]{32}\.json", path.name) is not None
            and record.get("status") in ("PASS", "FAIL")
            and "child_exit_code" in record)


def _legacy_output_failure(path, record):
    return (record.get("status") == "UNKNOWN"
            and (record.get("unverified") is True
                 or record.get("output_failure") in ("missing", "unchanged"))) or _ambiguous_terminal(path, record)


def _verified_legacy_release(path, original, record):
    if (not re.fullmatch(r"run-[a-f0-9]{32}\.json", path.name)
            or not _legacy_output_failure(path, record)):
        return False
    sidecar = STATE / ("legacy-output-" + path.name[4:])
    try:
        data, _ = _read_owned_record(sidecar)
        evidence = json.loads(data)
        return (isinstance(evidence, dict) and set(evidence) == {"version", "run", "record_sha256", "evidence"}
                and evidence["version"] == 1 and evidence["run"] == path.name[4:-5]
                and evidence["record_sha256"] == hashlib.sha256(original).hexdigest()
                and isinstance(evidence["evidence"], str)
                and re.fullmatch("[a-f0-9]{64}", evidence["evidence"]) is not None)
    except (OSError, ValueError, TypeError):
        return False


def _trusted_legacy_release(path, original, record, verify, lock_fd):
    """Evidence references are never authority without record-bound verification."""
    if not callable(verify) or type(lock_fd) is not int:
        return False
    sidecar = STATE / ("legacy-output-" + path.name[4:])
    data, sidecar_identity = None, None
    if _verified_legacy_release(path, original, record):
        data, sidecar_identity = _read_owned_record(sidecar)
        reference = json.loads(data)["evidence"]
    else:
        reference = record.get("quiescence_evidence") if _ambiguous_terminal(path, record) else None
        if not isinstance(reference, str) or not re.fullmatch("[a-f0-9]{64}", reference):
            return False
    home, state, lock = HOME.lstat(), STATE.lstat(), os.fstat(lock_fd)
    named_lock = (STATE / "heavy.lock").lstat()
    if ((named_lock.st_dev, named_lock.st_ino) != (lock.st_dev, lock.st_ino)
            or not stat.S_ISREG(named_lock.st_mode)):
        return False
    current, record_identity = _read_owned_record(path)
    if current != original or (data is not None and not _verified_legacy_release(path, original, record)):
        return False
    binding = MappingProxyType({"root": str(HOME),
                                "root_identity": (home.st_dev, home.st_ino),
                                "state_identity": (state.st_dev, state.st_ino),
                                "lock_identity": (lock.st_dev, lock.st_ino)})
    if verify(MappingProxyType(dict(record)), hashlib.sha256(original).hexdigest(),
              reference, binding) is not True:
        return False
    current, current_identity = _read_owned_record(path)
    if data is not None:
        current_sidecar, current_sidecar_identity = _read_owned_record(sidecar)
        if current_sidecar != data or current_sidecar_identity != sidecar_identity:
            return False
    named_home, named_state, named_lock = HOME.lstat(), STATE.lstat(), (STATE / "heavy.lock").lstat()
    return (current == original and current_identity == record_identity
            and (named_home.st_dev, named_home.st_ino) == binding["root_identity"]
            and (named_state.st_dev, named_state.st_ino) == binding["state_identity"]
            and (named_lock.st_dev, named_lock.st_ino) == binding["lock_identity"])


def reconcile_legacy_output(run_id, verify=None):
    """Preserve a legacy record; require independent provenance and quiescence proof.

    The trusted verifier must authenticate the record digest, root/lock binding,
    origin and actual quiescence. Prior-session recovery needs independently
    verified same-host/changed-session evidence, strictly local work, and proof
    of no relaunch or consumers; it proves interruption, never success. No
    verifier or CLI flag is provided. Protect the state root from untrusted writes.
    """
    if not isinstance(run_id, str) or not re.fullmatch("[a-f0-9]{32}", run_id) or not callable(verify):
        raise ValueError("Trusted legacy evidence required")
    fd = os.open(STATE / "heavy.lock", os.O_RDWR | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        home_info = HOME.lstat()
        state_info = STATE.lstat()
        lock_info = os.fstat(fd)
        if (not stat.S_ISDIR(home_info.st_mode) or not stat.S_ISDIR(state_info.st_mode)
                or home_info.st_uid != os.getuid() or state_info.st_uid != os.getuid()
                or home_info.st_mode & 0o022 or state_info.st_mode & 0o022
                or not stat.S_ISREG(lock_info.st_mode) or lock_info.st_nlink != 1
                or lock_info.st_uid != os.getuid()):
            raise ValueError("Unverifiable Lab root or lock")
        binding = MappingProxyType({"root": str(HOME),
                                    "root_identity": (home_info.st_dev, home_info.st_ino),
                                    "state_identity": (state_info.st_dev, state_info.st_ino),
                                    "lock_identity": (lock_info.st_dev, lock_info.st_ino)})
        path = STATE / ("run-" + run_id + ".json")
        data, identity = _read_owned_record(path)
        record = json.loads(data)
        if (not isinstance(record, dict) or record.get("run") != run_id
                or not _legacy_output_failure(path, record)
                or type(record.get("pid")) is not int or record["pid"] <= 0
                or not isinstance(record.get("project"), str) or not record["project"]
                or not isinstance(record.get("task"), str) or not record["task"]):
            raise ValueError("Unverifiable legacy output failure")
        reference = verify(MappingProxyType(record), hashlib.sha256(data).hexdigest(), binding)
        if not isinstance(reference, str) or not re.fullmatch("[a-f0-9]{64}", reference):
            raise ValueError("Legacy quiescence is unverified")
        current, current_identity = _read_owned_record(path)
        named_lock = (STATE / "heavy.lock").lstat()
        named_home, named_state = HOME.lstat(), STATE.lstat()
        if (current != data or current_identity != identity
                or (named_home.st_dev, named_home.st_ino) != binding["root_identity"]
                or (named_state.st_dev, named_state.st_ino) != binding["state_identity"]
                or (named_lock.st_dev, named_lock.st_ino) != binding["lock_identity"]
                or not stat.S_ISREG(named_lock.st_mode)):
            raise ValueError("Legacy record changed")
        sidecar = STATE / ("legacy-output-" + run_id + ".json")
        payload = {"version": 1, "run": run_id, "record_sha256": hashlib.sha256(data).hexdigest(),
                   "evidence": reference}
        def valid_interrupted_evidence(raw):
            try:
                candidate = json.loads(raw)
                return (isinstance(candidate, dict) and set(candidate) == set(payload)
                        and all(candidate[k] == payload[k] for k in ("version", "run", "record_sha256"))
                        and isinstance(candidate["evidence"], str)
                        and re.fullmatch("[a-f0-9]{64}", candidate["evidence"]) is not None)
            except (ValueError, TypeError):
                return False
        _recover_published_link(sidecar, ".legacy-output-", valid_interrupted_evidence)
        temporary = STATE / (".legacy-output-" + uuid.uuid4().hex + ".tmp")
        output = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(output, "w") as stream:
                json.dump(payload, stream, sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temporary, sidecar)
            except FileExistsError:
                if not _verified_legacy_release(path, data, record):
                    raise ValueError("Unverifiable legacy evidence") from None
        finally:
            temporary.unlink(missing_ok=True)
        directory = os.open(STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        return "RECONCILED"
    finally:
        os.close(fd)


def legacy_output_status(run_id):
    """Read-only, actionable status; no PID or age is interpreted as proof."""
    if not isinstance(run_id, str) or not re.fullmatch("[a-f0-9]{32}", run_id):
        raise ValueError("Invalid run ID")
    path = STATE / ("run-" + run_id + ".json")
    data, _ = _read_owned_record(path)
    record = json.loads(data)
    if not isinstance(record, dict) or record.get("run") != run_id:
        raise ValueError("Unverifiable run record")
    if _verified_legacy_release(path, data, record):
        return {"run": run_id, "status": "EVIDENCE_RECORDED",
                "retry": "A trusted host must revalidate evidence and quiescence at admission."}
    if not _legacy_output_failure(path, record):
        return {"run": run_id, "status": "BLOCKED",
                "missing_evidence": "record is not a supported legacy output failure",
                "retry": "Retain the hold and seek owner-specific reconciliation."}
    return {"run": run_id, "status": "BLOCKED",
            "missing_evidence": "trusted provenance and process-tree quiescence",
            "retry": "Use trusted host reconciliation when evidence is available; otherwise retain the hold."}


def require_closed_transition(path):
    """Validate the journal without importing a non-installed v2 package."""
    if not re.fullmatch(r"transition-[a-f0-9]{32}\.json", path.name):
        raise ValueError("Invalid transition journal")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 65536:
            raise ValueError("Unverifiable transition journal")
        data = os.read(fd, 65537)
        if len(data) > 65536:
            raise ValueError("Unverifiable transition journal")
        record = json.loads(data)
    finally:
        os.close(fd)
    if (not isinstance(record, dict)
            or set(record) != {"version", "id", "status", "scope", "authority", "rollback_authority"}
            or record.get("version") != 1 or record.get("id") != path.name[11:-5]
            or record.get("status") != "ROLLED_BACK"
            or any(not isinstance(record.get(key), str)
                   or not re.fullmatch("[a-f0-9]{64}", record[key])
                   for key in ("scope", "authority", "rollback_authority"))):
        raise ValueError("Unfinished or unverifiable transition requires reconciliation")


def reconcile_run(run_id, verify=None):
    """Owner transition for a v1 run, requiring independently verified evidence."""
    from scripts import guard_recovery
    return guard_recovery._owner_reconcile("run", run_id, verify)


def require_verified_transition():
    """No trusted source yet proves older launchers cannot bypass records."""
    raise ValueError("Launcher transition is not verified")


@contextmanager
def reservation(verify_legacy_release=None):
    private_dir(HOME)
    private_dir(STATE)
    fd = os.open(STATE / "heavy.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another heavy operation is active; reassess the need when it finishes") from None
        for path in STATE.glob("capacity-*.json"):
            record = json.loads(path.read_text())
            if not isinstance(record, dict) or record.get("status") != "CLOSED":
                raise ValueError("An unresolved capacity reservation requires reconciliation")
        check_unresolved_runs(verify_legacy_release=verify_legacy_release, lock_fd=fd)
        yield fd
    finally:
        os.close(fd)


@contextmanager
def readonly_reservation(verify_legacy_release=None):
    """Acquire the existing lock without creating or repairing filesystem state."""
    for path in (HOME, STATE):
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022):
            raise ValueError("Unsafe Lab directory")
    fd = os.open(STATE / "heavy.lock", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = os.fstat(fd)
        named = (STATE / "heavy.lock").lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                or (info.st_dev, info.st_ino) != (named.st_dev, named.st_ino)):
            raise ValueError("Unverifiable Lab lock")
        for path in STATE.glob("capacity-*.json"):
            record = json.loads(path.read_text())
            if not isinstance(record, dict) or record.get("status") != "CLOSED":
                raise ValueError("An unresolved capacity reservation requires reconciliation")
        check_unresolved_runs(verify_legacy_release=verify_legacy_release, lock_fd=fd)
        yield fd
    finally:
        os.close(fd)


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=STATE, delete=False, mode="w") as stream:
        staged = Path(stream.name)
        try:
            json.dump(data, stream)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def disk_limits():
    config = HOME / "config/resources.json"
    settings = json.loads(config.read_text()) if config.exists() else {}
    if not isinstance(settings, dict) or set(settings) - {"min_free_gib", "min_free_percent"}:
        raise ValueError("Invalid resource settings")
    floor = settings.get("min_free_gib", 10)
    percent = settings.get("min_free_percent", 5)
    if not (type(floor) in (int, float) and math.isfinite(floor) and floor >= 10
            and type(percent) in (int, float) and 0 <= percent <= 100):
        raise ValueError("Invalid disk threshold")
    return floor, percent


def _validated_temp_root():
    """Select one usable canonical temp root without creating probe files."""
    candidates = ([tempfile.tempdir] if tempfile.tempdir is not None else
                  [os.environ.get(k) for k in ("TMPDIR", "TEMP", "TMP")] + ["/tmp", "/var/tmp", "/usr/tmp"])
    for candidate in candidates:
        if not candidate:
            continue
        try:
            path = Path(os.fsdecode(candidate)).resolve(strict=True)
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except (FileNotFoundError, NotADirectoryError, PermissionError):
            continue
        try:
            opened = os.fstat(fd)
            named = path.stat()
            source = os.stat(candidate)
            if ((opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
                    or (opened.st_dev, opened.st_ino) != (source.st_dev, source.st_ino)
                    or not stat.S_ISDIR(opened.st_mode)):
                raise ValueError("Temporary root changed")
            if not opened.st_mode & 0o222 or not os.access(path, os.W_OK | os.X_OK):
                continue
            return path, (opened.st_dev, opened.st_ino)
        finally:
            os.close(fd)
    raise ValueError("No verifiable usable temporary root")


def _verify_temp_root(identity):
    path, observed = _validated_temp_root()
    if not isinstance(identity, list) or identity != [str(path), *observed]:
        raise ValueError("Temporary root binding changed or is unavailable")
    return path


def volumes(extra):
    for path in extra:
        if not path.is_dir():
            raise ValueError(f"Additional disk directory does not exist: {path}")
    seen = set()
    for path in (Path.cwd(), HOME, _validated_temp_root()[0], *extra):
        while not path.exists():
            if path == path.parent:
                raise ValueError("Disk not found")
            path = path.parent
        device = path.stat().st_dev
        if device not in seen:
            seen.add(device)
            yield path


def preflight(peak, extra, download=False):
    if not math.isfinite(peak) or peak < 0:
        raise ValueError("Invalid peak space")
    floor, percent = disk_limits()
    checks = []
    for path in volumes(extra):
        usage = shutil.disk_usage(path)
        reserve = max(floor * GIB, usage.total * percent / 100)
        free = usage.free / GIB
        band = "critical" if free < 10 else "low" if free < 25 else "watch" if free < 50 else "normal"
        checks.append(dict(volume=str(path), band=band, free_bytes=usage.free,
                           allowed=usage.free - peak * GIB >= reserve and not (download and free < 25)))
    return {"volumes": checks, "allowed": all(c["allowed"] for c in checks)}


def scratch_parent(project, task, root=None):
    root = root if root is not None else _validated_temp_root()[0]
    for part in ("engineering-skills-lab", project, task):
        root = private_dir(root / part)
    return root


def token(value):
    return hashlib.sha256(value.encode()).hexdigest()[:24]


def task_id(value):
    if not re.fullmatch(r"[A-Za-z0-9._/-]{1,128}", value):
        raise ValueError("Invalid task ID")
    return value


def lifecycle(args):
    """Advisory ownership only. Never remove an external resource from its record."""
    resource = token(args.kind + ":" + args.identity)
    path = STATE / f"resource-{resource}.json"
    actor = project_id() + ":" + task_id(args.task)
    with reservation():
        if path.exists():
            record = json.loads(path.read_text())
            if record["id"] != resource or record["kind"] != args.kind:
                raise ValueError("Resource record does not match")
        elif args.event == "create":
            record = dict(id=resource, kind=args.kind, owner=actor, consumers=[],
                          created=time.time(), status="ACTIVE", scope=args.scope)
        else:
            raise ValueError("Resource record not found")
        owner = record["owner"]
        users = set(record["consumers"])
        if record["status"] == "CLEANED":
            raise ValueError("Do not reuse a closed resource")
        if args.event == "join":
            if record["scope"] == "task" or actor == owner:
                raise ValueError("Resource is not shareable")
            if record["scope"] == "project" and actor.split(":")[0] != owner.split(":")[0]:
                raise ValueError("Different project")
            users.add(actor)
        elif args.event == "leave":
            users.discard(actor)
        elif actor != owner:
            raise ValueError("Resource is not active for this task")
        elif args.event == "transfer":
            if not args.to or args.to not in users:
                raise ValueError("The inheriting consumer must first accept with join")
            record["owner"] = args.to
            users.remove(args.to)
        elif args.event == "cleaned":
            if users:
                raise ValueError("Active consumers exist")
            record["status"] = "CLEANED"
        elif args.event in ("retain", "pending"):
            record["status"] = "RETAINED" if args.event == "retain" else "CLEANUP_PENDING"
        record.update(consumers=sorted(users), updated=time.time())
        save(path, record)
        return record


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def project_id():
    git = shutil.which("git")
    if git:
        result = subprocess.run([git, "rev-parse", "--git-common-dir"], capture_output=True, text=True)
        if result.returncode == 0:
            return token(str(Path(result.stdout.rstrip("\n")).resolve()))
    return token(str(Path.cwd().resolve()))


def image_id(image):
    result = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", "--", image],
                            capture_output=True, text=True, timeout=30)
    if result.returncode and "no such image" in result.stderr.lower():
        return None
    result.check_returncode()
    identity = result.stdout.strip()
    if not re.fullmatch("sha256:[a-f0-9]{64}", identity):
        raise ValueError("Could not verify Docker image ID")
    return identity


def output_identity(args):
    if args.image:
        return image_id(args.image)
    artifact = args.artifact.absolute()
    if (not artifact.resolve().is_relative_to(Path.cwd()) or artifact.is_symlink()
            or artifact.exists() and not artifact.is_file()):
        raise ValueError("Artifact must be a regular file in the workspace")
    return sha256(artifact) if artifact.exists() else None


def execute(args, verify_quiescent=None, verify_legacy_release=None):
    command = args.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command or not args.peak_gib > 0:
        raise ValueError("A command and positive peak space are required")
    if bool(args.artifact or args.image) != (args.fingerprint is not None):
        raise ValueError("An artifact or image and an input fingerprint are required together")
    if args.fingerprint is not None and not re.fullmatch("[a-f0-9]{64}", args.fingerprint):
        raise ValueError("Input fingerprint must be SHA-256")
    task_id(args.task)
    if not callable(verify_quiescent):
        raise ValueError("F-001 execution unavailable without trusted quiescence verification")
    with reservation(verify_legacy_release=verify_legacy_release) as fd:
        project = project_id()
        if args.fingerprint:
            target = "docker:" + args.image if args.image else str(args.artifact.absolute())
            key = token(project + ":" + target)
            cache = STATE / f"artifact-{key}.json"
            before = output_identity(args)
            if cache.exists() and before:
                old = json.loads(cache.read_text())
                if old == {"inputs": args.fingerprint, "sha256": before}:
                    return {"reused": True, **old}, 0
        checks = preflight(args.peak_gib, args.volume, args.download)
        if not checks["allowed"]:
            return checks, 2
        run_id = uuid.uuid4().hex
        path = STATE / f"run-{run_id}.json"
        record = dict(run=run_id, project=project, task=args.task, started=time.time(),
                      pid=os.getpid(), peak_gib=args.peak_gib, status="RUNNING")
        env = os.environ.copy()
        if args.scratch:
            root, root_identity = _validated_temp_root()
            parent = scratch_parent(project, token(args.task), root)
            scratch = parent / run_id
            scratch.mkdir(mode=0o700)
            info = scratch.stat()
            if _validated_temp_root() != (root, root_identity):
                raise ValueError("Temporary root changed during scratch creation")
            record.update(scratch=str(scratch), device=info.st_dev, inode=info.st_ino,
                          temp_root=[str(root), *root_identity])
            env.update(TMPDIR=str(scratch), TMP=str(scratch), TEMP=str(scratch))
        save(path, record)
        try:
            result = subprocess.run(command, env=env, pass_fds=(fd,))
            record["child_exit_code"] = result.returncode
            # Leader exit alone does not prove descendants or handoff stopped.
            record["status"] = "UNKNOWN"
            output_failure = None
            if args.fingerprint and result.returncode == 0:
                after = output_identity(args)
                if not after:
                    output_failure = "missing"
                elif after == before:
                    output_failure = "unchanged"
                else:
                    record["sha256"] = after
            if output_failure:
                record["output_failure"] = output_failure
            proof = (verify_quiescent(MappingProxyType(dict(record)), result)
                     if callable(verify_quiescent) else None)
            proven = isinstance(proof, str) and re.fullmatch("[a-f0-9]{64}", proof) is not None
            if not proven:
                if output_failure:
                    raise ValueError("Output failed; process-tree quiescence is unverified")
                return record, result.returncode if result.returncode else 2
            record["quiescence_evidence"] = proof
            if output_failure == "missing":
                record["status"] = "FAIL"
                raise ValueError("Expected output is missing")
            if output_failure == "unchanged":
                record["status"] = "FAIL"
                raise ValueError("Output did not change; separately verify its relationship to the new inputs")
            record["status"] = "PASS" if result.returncode == 0 else "FAIL"
            if args.fingerprint and result.returncode == 0:
                save(cache, {"inputs": args.fingerprint, "sha256": record["sha256"]})
            return record, result.returncode
        finally:
            if record["status"] == "RUNNING":
                record["status"] = "UNKNOWN"
            record["finished"] = time.time()
            save(path, record)


def _cleanup_receipt_path(run_id):
    return STATE / ("cleanup-" + run_id + ".json")


def _cleanup_receipt_payload(record, original):
    return {"version": 1, "run": record["run"],
            "record_sha256": hashlib.sha256(original).hexdigest(),
            "scratch": record["scratch"], "device": record["device"], "inode": record["inode"]}


def _cleanup_receipt(record, original):
    receipt = _cleanup_receipt_path(record["run"])
    try:
        data, _ = _read_owned_record(receipt)
    except FileNotFoundError:
        return False
    expected = _cleanup_receipt_payload(record, original)
    if json.loads(data) != expected:
        raise ValueError("Unverifiable cleanup receipt")
    try:
        Path(record["scratch"]).lstat()
    except FileNotFoundError:
        return True
    raise ValueError("Cleanup receipt conflicts with existing scratch")


def _publish_cleanup_receipt(record, original):
    payload = _cleanup_receipt_payload(record, original)
    temporary = STATE / (".cleanup-" + uuid.uuid4().hex + ".tmp")
    output = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(output, "w") as stream:
            json.dump(payload, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, _cleanup_receipt_path(record["run"]))
        temporary.unlink()
        directory = os.open(STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        temporary.unlink(missing_ok=True)


def _status_run(record, original):
    if record.get("scratch") and not record.get("cleaned"):
        try:
            cleaned = _cleanup_receipt(record, original)
        except (OSError, ValueError, TypeError, KeyError):
            return {**record, "cleanup_conflict": "unverifiable_or_conflicting_receipt"}
        if not cleaned:
            return record
    return record if record.get("status") == "RUNNING" else None


def _preview_scratch(record, project, run_id):
    parent = _verify_temp_root(record.get("temp_root"))
    for part in ("engineering-skills-lab", project, token(record["task"])):
        parent = parent / part
        info = parent.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022):
            raise ValueError("Unsafe scratch parent")
    return parent / run_id


def cleanup(run_id, apply, verify_legacy_release=None):
    if not re.fullmatch("[a-f0-9]{32}", run_id):
        raise ValueError("Invalid run ID")
    reserve = reservation if apply else readonly_reservation
    with reserve(verify_legacy_release=verify_legacy_release):
        path = STATE / f"run-{run_id}.json"
        original, _ = _read_owned_record(path)
        record = json.loads(original)
        project = project_id()
        if (record.get("project") != project or record.get("run") != run_id
                or record.get("status") not in ("PASS", "FAIL") or not record.get("scratch")):
            raise ValueError("Could not verify ownership or completion")
        root = _verify_temp_root(record.get("temp_root"))
        if record.get("cleaned"):
            return {"status": "CLEANED"}
        def valid_interrupted_receipt(data):
            try:
                return json.loads(data) == _cleanup_receipt_payload(record, original)
            except (ValueError, TypeError):
                return False
        pending_repair = _recover_published_link(_cleanup_receipt_path(run_id), ".cleanup-",
                                                 valid_interrupted_receipt, repair=apply)
        if pending_repair:
            try:
                Path(record["scratch"]).lstat()
            except FileNotFoundError:
                return {"status": "REPAIR_PENDING", "reason": "Interrupted receipt publication; apply must reverify"}
            raise ValueError("Cleanup receipt conflicts with existing scratch")
        if _cleanup_receipt(record, original):
            return {"status": "CLEANED"}
        scratch = (scratch_parent(project, token(record["task"]), root) / run_id if apply
                   else _preview_scratch(record, project, run_id))
        info = scratch.lstat()
        if (str(scratch) != record["scratch"] or not stat.S_ISDIR(info.st_mode)
                or (info.st_dev, info.st_ino) != (record["device"], record["inode"])):
            raise ValueError("TMP identity has changed")
        if any(scratch.iterdir()):
            return {"status": "CLEANUP_PENDING", "reason": "Directory is not empty"}
        if apply:
            _verify_temp_root(record.get("temp_root"))
            scratch.rmdir()
            _publish_cleanup_receipt(record, original)
        return {"status": "CLEANED" if apply else "WOULD_REMOVE", "scratch": str(scratch)}


def audit():
    roots = {".gradle-home", ".gradle", ".pub-cache", ".dart_tool", "build", "node_modules",
             ".venv", "flutter-sdk", "android-sdk", ".worktrees", "coverage", "target",
             "graphify-out", ".terraform", ".next", ".cache", "DerivedData", ".cxx"}
    sizes = {}
    def measure(path):
        out = subprocess.check_output(["du", "-sk", path.absolute()], text=True)
        sizes[str(path)] = int(out.split()[0]) * 1024

    def inaccessible(error):
        raise error

    for parent, dirs, _ in os.walk(".", onerror=inaccessible):
        for name in dirs.copy():
            path = Path(parent, name)
            if name == ".git" or path.is_symlink() or path.is_mount():
                dirs.remove(name)
            elif name in roots:
                measure(path)
                dirs.remove(name)
    result = {"local_bytes": sizes, "project": project_id()}
    if Path(".git").is_dir() and not Path(".git").is_symlink():
        measure(Path(".git"))
        worktrees = subprocess.check_output(["git", "worktree", "list", "--porcelain"])
        result["worktrees"] = sum(line.startswith(b"worktree ") for line in worktrees.splitlines())
        files = subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0")
        result["tracked_candidates"] = sum(bool(set(os.fsdecode(f).split("/")[:-1]) & roots)
                                           for f in files)
    return result


def staged():
    """Check index blobs, including partially staged and force-added paths."""
    changed = subprocess.check_output(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z", "--"])
    names = set(changed.split(b"\0"))
    entries = subprocess.check_output(["git", "ls-files", "--stage", "--full-name", "-z", "--", ":/"])
    blobs = {}
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, oid, stage = header.split()
        if name in names and stage == b"0" and mode != b"160000":
            blobs[name] = oid
    if not blobs:
        return []
    sizes = subprocess.check_output(["git", "cat-file", "--batch-check=%(objectsize)"],
                                    input=b"\n".join(blobs.values()) + b"\n").splitlines()
    if len(sizes) != len(blobs):
        raise ValueError("Could not verify Git object sizes")
    findings = []
    for name, raw in zip(blobs, sizes):
        size = int(raw)
        parts = os.fsdecode(name).split("/")
        local = bool(set(parts[:-1]) & {".gradle-home", ".pub-cache", "node_modules", ".rtk",
                                        ".dart_tool", ".engineering-skills-lab", ".beads", ".serena"})
        if local or size > 5_000_000:
            action = "local" if local else ("approval" if size > 50_000_000 else
                                            "justify" if size > 10_000_000 else "review")
            findings.append(dict(path=os.fsdecode(name), bytes=size, action=action))
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("inspect", "discover", "status", "audit", "report", "doctor", "staged"):
        commands.add_parser(name)
    legacy = commands.add_parser("legacy-output-status")
    legacy.add_argument("--run", required=True)
    resource = commands.add_parser("resource")
    resource.add_argument("event", choices=("create", "join", "leave", "transfer", "retain",
                                            "pending", "cleaned"))
    resource.add_argument("--task", required=True)
    resource.add_argument("--kind", required=True, choices=("worktree", "docker", "artifact", "service",
                                                           "environment", "temporary"))
    resource.add_argument("--identity", required=True)
    resource.add_argument("--scope", choices=("shared", "project", "task"), default="task")
    resource.add_argument("--to")
    for name in ("preflight", "run"):
        sub = commands.add_parser(name)
        sub.add_argument("--peak-gib", type=float, required=True)
        sub.add_argument("--volume", type=Path, action="append", default=[])
        sub.add_argument("--download", action="store_true")
    sub.add_argument("--task", required=True)
    sub.add_argument("--scratch", action="store_true")
    output = sub.add_mutually_exclusive_group()
    output.add_argument("--artifact", type=Path)
    output.add_argument("--image")
    sub.add_argument("--fingerprint")
    sub.add_argument("command", nargs=argparse.REMAINDER)
    clean = commands.add_parser("cleanup")
    clean.add_argument("--run", required=True)
    mode = clean.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.action == "resource":
        return lifecycle(args), 0
    if args.action == "run":
        return execute(args)
    if args.action == "cleanup":
        result = cleanup(args.run, args.apply)
        return result, int(result["status"] == "CLEANUP_PENDING")
    if args.action == "legacy-output-status":
        return legacy_output_status(args.run), 0
    if args.action == "audit":
        return audit(), 0
    if args.action == "staged":
        findings = staged()
        return findings, int(bool(findings))
    if args.action == "discover":
        return {name: shutil.which(name) for name in TOOLS}, 0
    if args.action in ("report", "status"):
        project = project_id()
        records = [(p, p.read_bytes()) for p in STATE.glob("run-*.json")]
        records = [(json.loads(data), data) for _, data in records]
        resources = [json.loads(p.read_text()) for p in STATE.glob("resource-*.json")]
        if args.action == "status":
            runs = [_status_run(r, data) for r, data in records]
            return {"runs": [r for r in runs if r is not None],
                    "resources": [r for r in resources if r["status"] != "CLEANED"]}, 0
        own = [r for r, _ in records if r["project"] == project]
        return {"project": project, "runs": len(own),
                "resources": [r for r in resources if r["owner"].startswith(project + ":")],
                "successful": sum(r["status"] == "PASS" for r in own)}, 0
    if args.action == "doctor":
        disk_limits()
        return {"api": API, "home": str(HOME), "project": project_id()}, 0
    result = preflight(getattr(args, "peak_gib", 0), getattr(args, "volume", []),
                       getattr(args, "download", False))
    return result, 0 if result["allowed"] else 2


if __name__ == "__main__":
    try:
        output, code = main()
        print(json.dumps(output, ensure_ascii=False))
        sys.exit(code)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        sys.exit(f"Resource Guard: {error}")
