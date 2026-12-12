#!/usr/bin/env python3
"""Measure changed executable Python lines in an isolated committed snapshot."""

import argparse
import dis
import io
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tokenize
import types
import uuid


DEFAULT_BASE = "55657bd66e81181735733943fc7e7e8a4a774d7d"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def commit(repo, value):
    actual = git(repo, "rev-parse", "--verify", value + "^{commit}").decode().strip()
    if value != actual or not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError("Base and candidate must be exact full commit IDs")
    return actual


def archive(repo, candidate, destination):
    payload = git(repo, "archive", "--format=tar", candidate)
    with tarfile.open(fileobj=io.BytesIO(payload)) as source:
        members = source.getmembers()
        for member in members:
            path = PurePosixPath(member.name)
            if (path.is_absolute() or ".." in path.parts
                    or not (member.isfile() or member.isdir() or member.issym())):
                raise ValueError("Archive contains an unsafe or unsupported entry")
            if member.issym():
                target = posixpath.normpath(posixpath.join(posixpath.dirname(member.name), member.linkname))
                if member.linkname.startswith("/") or target == ".." or target.startswith("../"):
                    raise ValueError("Archive symlink escapes the snapshot")
        # Extract links last: no regular file may be written through an archive link.
        source.extractall(destination, members=[m for m in members if not m.issym()])
        source.extractall(destination, members=[m for m in members if m.issym()])
        for member in members:
            if member.issym():
                try:
                    (destination / member.name).resolve().relative_to(destination.resolve())
                except (ValueError, RuntimeError):
                    raise ValueError("Archive symlink resolves outside the snapshot") from None


def changed_lines(repo, base, candidate):
    names = git(repo, "diff", "--no-renames", "--name-only", "-z", "--diff-filter=ACMT",
                base, candidate, "--", "*.py").decode("utf-8").split("\0")
    changes = {}
    for name in filter(None, names):
        diff = git(repo, "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                   "--unified=0", base, candidate, "--", name).decode("utf-8")
        lines = set()
        number = None
        for line in diff.splitlines():
            match = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
            if match:
                number = int(match.group(1))
            elif number is not None and line.startswith("+") and not line.startswith("+++"):
                lines.add(number)
                number += 1
            elif number is not None and line.startswith(" "):
                number += 1
        changes[name] = lines
    return changes


def executable_lines(path):
    with tokenize.open(path) as source:
        code = compile(source.read(), str(path), "exec")

    def walk(unit):
        found = {line for _, line in dis.findlinestarts(unit) if line > 0}
        for item in unit.co_consts:
            if isinstance(item, types.CodeType):
                found.update(walk(item))
        return found

    return walk(code)


def collect(directory, token):
    records = list(directory.glob("*.json"))
    if not records:
        raise ValueError("No Python trace records were produced")
    hits = {}
    for path in records:
        data = json.loads(path.read_text(encoding="utf-8"))
        if (not isinstance(data, dict) or data.get("token") != token
                or type(data.get("pid")) is not int or not isinstance(data.get("lines"), dict)):
            raise ValueError("Invalid or mismatched trace record")
        for name, lines in data["lines"].items():
            if (not isinstance(name, str) or not name.endswith(".py")
                    or PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts
                    or not isinstance(lines, list)
                    or any(type(line) is not int or line <= 0 for line in lines)):
                raise ValueError("Invalid trace line data")
            hits.setdefault(name, set()).update(lines)
    if not hits:
        raise ValueError("Python trace records contain no line data")
    return hits, len(records)


def measure(repo, base, candidate, command):
    base, candidate = commit(repo, base), commit(repo, candidate)
    changes = changed_lines(repo, base, candidate)
    if not changes or not command:
        raise ValueError("No changed Python files or no test command")
    with tempfile.TemporaryDirectory(prefix="python-changed-coverage-") as temporary:
        root = Path(temporary)
        snapshot, injection, output = root / "snapshot", root / "inject", root / "records"
        snapshot.mkdir()
        injection.mkdir()
        output.mkdir()
        archive(repo, candidate, snapshot)
        shutil.copyfile(Path(__file__).with_name("sitecustomize.py"), injection / "sitecustomize.py")
        token = uuid.uuid4().hex
        env = os.environ.copy()
        env.update(PY_COVERAGE_ARCHIVE=str(snapshot), PY_COVERAGE_OUTPUT=str(output),
                   PY_COVERAGE_TOKEN=token,
                   PYTHONPATH=os.pathsep.join((str(injection), str(snapshot),
                                               env.get("PYTHONPATH", ""))))
        result = subprocess.run(command, cwd=snapshot, env=env, check=False, stdout=sys.stderr)
        if result.returncode:
            raise ValueError("Test command failed with exit code " + str(result.returncode))
        hits, processes = collect(output, token)
        files = {}
        for name, changed in sorted(changes.items()):
            path = snapshot / name
            executable = changed & executable_lines(path)
            executed = executable & hits.get(name, set())
            files[name] = {"executed": len(executed), "total": len(executable),
                           "missed_lines": sorted(executable - executed)}
        total = sum(item["total"] for item in files.values())
        covered = sum(item["executed"] for item in files.values())
        if not total:
            raise ValueError("No changed executable Python lines")
        return {"base": base, "candidate": candidate, "executed": covered, "total": total,
                "percent": round(100 * covered / total, 2), "process_records": processes,
                "files": files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", default=DEFAULT_BASE)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    try:
        print(json.dumps(measure(Path(args.repo).resolve(), args.base, args.candidate, command),
                         indent=2, sort_keys=True))
    except (ValueError, OSError, subprocess.CalledProcessError, SyntaxError,
            UnicodeError, json.JSONDecodeError, tarfile.TarError) as error:
        print("Coverage error: " + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
