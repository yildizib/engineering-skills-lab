"""Install the local Engineering Skills Lab checkout into one project."""
import argparse
import fcntl
import hashlib
import json
import os
import sys
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parents[1] / "agents/skills"
ROLES = ("agent-sdlc", "developer", "mimar", "reviewer", "tester", "qa")
AGENTS = ("codex", "claude-code", "opencode")
RECORD = Path(".engineering-skills-lab.json")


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


def read_record(path):
    if not path.exists() and not path.is_symlink():
        return {}
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Kurulum kaydı çakışıyor: {path}")
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("files"), dict):
        raise ValueError(f"Geçersiz kurulum kaydı: {path}")
    return data["files"]


def install(root, agents):
    folders, files = package(agents)
    record = check_path(root, RECORD)
    previous = read_record(record)
    hashes = previous.copy()
    changes = {}
    conflicts = []
    for folder in folders:
        path = check_path(root, folder)
        if (path.exists() or path.is_symlink()) and str(folder / "SKILL.md") not in previous:
            conflicts.append(str(folder))
    for relative, data in files.items():
        path = check_path(root, relative)
        key = str(relative)
        if path.exists() or path.is_symlink():
            if path.is_symlink() or not path.is_file() or key not in previous:
                conflicts.append(key)
                continue
            current = digest(path.read_bytes())
            if current != previous[key]:
                conflicts.append(key)
                continue
            if current == digest(data):
                continue
        changes[path] = data
        hashes[key] = digest(data)
    if conflicts:
        raise ValueError("Kurulum çakışması:\n" + "\n".join(sorted(set(conflicts))))
    if hashes != previous:
        changes[record] = (json.dumps({"version": 1, "files": hashes}, sort_keys=True, indent=2) + "\n").encode()
    # Stage all contents before replacing any existing file. Publish the record last.
    with ExitStack() as cleanup:
        staged = {}
        backups = {}
        created_dirs = []
        published = []
        try:
            for path, data in changes.items():
                missing = []
                parent = path.parent
                while not parent.exists():
                    missing.append(parent)
                    parent = parent.parent
                for directory in reversed(missing):
                    directory.mkdir()
                    created_dirs.append(directory)
                work = Path(cleanup.enter_context(TemporaryDirectory(dir=path.parent)))
                temp = work / "new"
                temp.write_bytes(data)
                if path.exists():
                    original = work / "original"
                    os.link(path, original)
                    backups[path] = original
                    temp.chmod(path.stat().st_mode & 0o777)
                staged[path] = temp
            for path, temp in staged.items():
                os.replace(temp, path)
                published.append(path)
        except BaseException:
            for path in reversed(published):
                if path in backups:
                    os.replace(backups[path], path)
                else:
                    path.unlink()
            cleanup.close()
            for directory in reversed(created_dirs):
                directory.rmdir()
            raise
    print(f"{root} · {len(changes)} dosya güncellendi.")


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
