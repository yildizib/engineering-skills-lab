"""Install the local Engineering Skills Lab checkout into one project."""
import argparse
import base64
import errno
import fcntl
import hashlib
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

SOURCE = Path(__file__).resolve().parents[1] / "agents/skills"
ROLES = ("agent-sdlc", "developer", "mimar", "reviewer", "tester", "qa")
AGENTS = ("codex", "claude-code", "opencode")
RECORD = Path(".engineering-skills-lab.json")
LOCAL_TOOL_RULES = (
    b"/.rk/", b"/.serena/", b"/.beads/", b"/.beads.gate.lock*",
    b"/.agents/", b"/.codex/", b"/.opencode/", b"/.claude/",
    b"/.engineering-skills-lab.json",
)


def package(agents):
    files = {}
    folders = []
    roots = set(".claude" if agent == "claude-code" else ".agents" for agent in agents)
    for role in ROLES:
        source = SOURCE / role
        if not (source / "SKILL.md").is_file():
            raise ValueError(f"Eksik kaynak: {source}/SKILL.md")
        for root in sorted(roots):
            folder = Path(root, "skills", role)
            folders.append(folder)
            for item in sorted(source.rglob("*")):
                if item.is_file():
                    files[folder / item.relative_to(source)] = item.read_bytes()
        if "opencode" in agents:
            command = f"`{role}` skill’ini yükle ve aşağıdaki göreve uygula.\n\n$ARGUMENTS\n"
            files[Path(".opencode/commands", role + ".md")] = command.encode()
    return folders, files


def check_path(root, relative):
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Hedef dışına çıkan yol: {relative}")
    for parent in path.parents:
        if parent == root:
            break
        if (parent.exists() or parent.is_symlink()) and not parent.is_dir():
            raise ValueError(f"Dizin bekleniyordu: {parent}")
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def managed_root(key):
    path = Path(key)
    if ".." not in path.parts and str(path) == key:
        parent = Path(*path.parts[:2])
        if parent in (Path(".agents/skills"), Path(".claude/skills")) and len(path.parts) >= 4:
            return parent
        if parent == Path(".opencode/commands") and len(path.parts) == 3 and path.suffix == ".md":
            return parent
    raise ValueError(f"Geçersiz kurulum yolu: {key}")


def file_hash(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Kurulum çakışması: {path}")
    return digest(path.read_bytes()) if path.exists() else None


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def ensure_directory(path):
    if not path.is_dir():
        ensure_directory(path.parent)
        path.mkdir()
        sync_directory(path.parent)


def atomic_write(path, data):
    ensure_directory(path.parent)
    with NamedTemporaryFile(dir=path.parent, prefix=".engineering-skills-", delete=False) as temp:
        staged = Path(temp.name)
        try:
            if path.exists():
                mode = path.stat().st_mode & 0o777
            else:
                mask = os.umask(0)
                os.umask(mask)
                mode = 0o666 & ~mask
            temp.write(data)
            temp.flush()
            os.fchmod(temp.fileno(), mode)
            os.fsync(temp.fileno())
            os.replace(staged, path)
            sync_directory(path.parent)
        finally:
            staged.unlink(missing_ok=True)


def write_record(path, record):
    atomic_write(path, (json.dumps(record, indent=2, sort_keys=True) + "\n").encode())


def tool_ignore_update(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Kurulum çakışması: {path}")
    original = path.read_bytes() if path.exists() else b""
    lines = original.splitlines()
    # Existing negations can override earlier rules. Put protective rules last.
    last_negation = max((i for i, line in enumerate(lines) if line.startswith(b"!")), default=-1)
    missing = [rule for rule in LOCAL_TOOL_RULES if rule not in lines[last_negation + 1:]]
    if not missing:
        return None
    newline = b"\r\n" if b"\r\n" in original else b"\n"
    separator = newline if original and not original.endswith(b"\n") else b""
    return original + separator + newline.join(missing) + newline


def finish_transaction(root, record, state):
    # The journal contains the intended bytes so a retry can finish even from
    # a different package version or with a different selection of agents.
    hashes = state["files"].copy()
    writes = {}
    retired = []
    for key, operation in state["pending"].items():
        boundary = managed_root(key)
        path = check_path(root, key)
        if not isinstance(operation, (list, tuple)) or len(operation) != 2:
            raise ValueError(f"Geçersiz kurulum işlemi: {key}")
        before, content = operation
        if before is not None and before != state["files"].get(key):
            raise ValueError(f"Geçersiz önceki dosya özeti: {key}")
        if (content is None and key not in hashes) or (content is not None and not isinstance(content, str)):
            raise ValueError(f"Geçersiz kurulum içeriği: {key}")
        data = None if content is None else base64.b64decode(content, validate=True)
        after = None if data is None else digest(data)
        current = file_hash(path)
        if current not in (before, after):
            raise ValueError(f"Kurulum çakışması: {key}")
        if current != after:
            writes[path] = data
        if data is None:
            del hashes[key]
            retired.append((path.parent, root / boundary))
        else:
            hashes[key] = after
    for path, data in writes.items():
        if data is None:
            path.unlink()
            sync_directory(path.parent)
        else:
            atomic_write(path, data)
    for directory, boundary in retired:
        while directory != boundary and not directory.is_symlink():
            try:
                directory.rmdir()
                sync_directory(directory.parent)
            except FileNotFoundError:
                pass
            except OSError as error:
                if error.errno in (errno.ENOTEMPTY, errno.EEXIST):
                    break
                raise
            directory = directory.parent
    write_record(record, {"version": 1, "files": hashes})
    return hashes


def installed_files(root, record):
    if record.is_symlink() or (record.exists() and not record.is_file()):
        raise ValueError(f"Kurulum kaydı çakışıyor: {record}")
    if not record.exists():
        return {}
    state = json.loads(record.read_bytes())
    if not isinstance(state, dict) or not isinstance(state.get("files"), dict):
        raise ValueError(f"Geçersiz kurulum kaydı: {record}")
    if state.get("version") == 2 and isinstance(state.get("pending"), dict):
        recovered = finish_transaction(root, record, state)
        print(f"{root} · Yarım kalan kurulum tamamlandı.")
        return recovered
    if state.get("version") != 1:
        raise ValueError(f"Geçersiz kurulum kaydı: {record}")
    return state["files"]


def install(root, agents):
    folders, files = package(agents)
    record = check_path(root, RECORD)
    previous = installed_files(root, record)
    selected = {folder.parent for folder in folders}
    if "opencode" in agents:
        selected.add(Path(".opencode/commands"))
    pending = {}
    conflicts = []
    for folder in folders:
        path = check_path(root, folder)
        if (path.exists() or path.is_symlink()) and str(folder / "SKILL.md") not in previous:
            conflicts.append(str(folder))
    for key in previous:
        if managed_root(key) in selected and Path(key) not in files:
            files[Path(key)] = None
    for relative, data in files.items():
        path = check_path(root, relative)
        key = str(relative)
        current = file_hash(path)
        if current is not None and current != previous.get(key):
            conflicts.append(key)
            continue
        if data is None:
            pending[key] = (current, None)
        elif current != digest(data):
            pending[key] = (current, base64.b64encode(data).decode("ascii"))
    if conflicts:
        raise ValueError("Kurulum çakışması:\n" + "\n".join(sorted(set(conflicts))))
    ignore_path = root / ".gitignore"
    ignore_data = tool_ignore_update(ignore_path)
    if pending:
        state = {"version": 2, "files": previous, "pending": pending}
        write_record(record, state)
        finish_transaction(root, record, state)
    if ignore_data is not None:
        atomic_write(ignore_path, ignore_data)
    print(f"{root} · {len(pending) + int(ignore_data is not None)} dosya güncellendi.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--agent", action="append", choices=AGENTS)
    args = parser.parse_args()
    root = args.project.expanduser().resolve(strict=True)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        install(root, args.agent or AGENTS)
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(str(error))
