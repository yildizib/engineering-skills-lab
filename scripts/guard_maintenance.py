"""Preview and remove only empty, verified v1 run scratch directories."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from scripts import guard_recovery
from scripts import resource_guard as v1


@dataclass(frozen=True)
class Preview:
    run: str
    device: int
    inode: int
    record_hash: str


def _open_parent(path):
    parts = path.parts
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in parts[1:-1]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        return fd
    except BaseException:
        os.close(fd)
        raise


def _inspect(run, verify):
    if not isinstance(run, str) or not re.fullmatch("[a-f0-9]{32}", run):
        raise ValueError("Invalid run ID")
    state_fd = os.open(v1.STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        record = guard_recovery._read_record(state_fd, "run-" + run + ".json")
    finally:
        os.close(state_fd)
    if record.get("cleaned") is True:
        return None, None, None
    if (record.get("run") != run or record.get("status") not in ("PASS", "FAIL")
            or not isinstance(record.get("project"), str)
            or not re.fullmatch("[a-f0-9]{24}", record["project"])
            or not isinstance(record.get("task"), str)
            or type(record.get("device")) is not int or type(record.get("inode")) is not int):
        raise ValueError("Unverified scratch ownership")
    v1.task_id(record["task"])
    path = (v1._verify_temp_root(record.get("temp_root")) / "engineering-skills-lab" /
            record["project"] / v1.token(record["task"]) / run)
    if record.get("scratch") != str(path):
        raise ValueError("Scratch path mismatch")
    parent = _open_parent(path)
    try:
        info = os.stat(run, dir_fd=parent, follow_symlinks=False)
        if (not stat.S_ISDIR(info.st_mode)
                or (info.st_dev, info.st_ino) != (record["device"], record["inode"])):
            raise ValueError("Scratch identity changed")
        child = os.open(run, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        try:
            if os.listdir(child):
                raise ValueError("Scratch is not empty")
        finally:
            os.close(child)
        # The host must establish Lab ownership, no consumers, no protected or
        # tracked data, expired retention, and exclusive mutation of the parent.
        if not callable(verify) or verify(record, path, info) is not True:
            raise ValueError("Cleanup safety is unverified")
        digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
        return Preview(run, info.st_dev, info.st_ino, digest), parent, record
    except BaseException:
        os.close(parent)
        raise


def preview(run, verify=None):
    with v1.readonly_reservation():
        candidate, parent, _ = _inspect(run, verify)
        if parent is not None:
            os.close(parent)
        return candidate


def apply(candidate, verify=None):
    if not isinstance(candidate, Preview):
        raise ValueError("A prior preview is required")
    v1.require_verified_transition()
    with v1.reservation():
        current, parent, record = _inspect(candidate.run, verify)
        if current is None:
            return "CLEANED"
        try:
            if current != candidate:
                raise ValueError("Preview is stale")
            v1._verify_temp_root(record.get("temp_root"))
            state_fd = os.open(v1.STATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                latest = guard_recovery._read_record(state_fd, "run-" + candidate.run + ".json")
            finally:
                os.close(state_fd)
            if hashlib.sha256(json.dumps(latest, sort_keys=True).encode()).hexdigest() != candidate.record_hash:
                raise ValueError("Record changed during verification")
            info = os.stat(candidate.run, dir_fd=parent, follow_symlinks=False)
            if not stat.S_ISDIR(info.st_mode) or (info.st_dev, info.st_ino) != (
                    candidate.device, candidate.inode):
                raise ValueError("Scratch identity changed")
            os.rmdir(candidate.run, dir_fd=parent)
            record["cleaned"] = True
            v1.save(v1.STATE / ("run-" + candidate.run + ".json"), record)
            return "CLEANED"
        finally:
            os.close(parent)
