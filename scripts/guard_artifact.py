"""Bounded local copy and output-only reuse; no client activation is supplied.

The verifier is a trusted integration boundary, not a user-controlled flag.
Only a fixed forked worker copies already-open regular files. It cannot publish.
"""

from dataclasses import dataclass
import hashlib
import json
import math
import os
import signal
import stat
import time
import uuid

from scripts import resource_guard as v1


@dataclass(frozen=True)
class CopyRequest:
    source: str
    destination: str
    source_identity: tuple
    source_sha256: str
    max_bytes: int
    purpose: str = "output"


def identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _parent(path):
    if not isinstance(path, str) or not path.startswith("/") or "\x00" in path:
        raise ValueError("Absolute path required")
    parts = path.split("/")[1:]
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise ValueError("Unsafe path")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        return fd, parts[-1]
    except BaseException:
        os.close(fd)
        raise


def _open_regular(parent, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError("Regular file required")
    return fd


def _digest(fd, limit):
    os.lseek(fd, 0, os.SEEK_SET)
    digest = hashlib.sha256()
    size = 0
    while True:
        chunk = os.read(fd, 131072)
        if not chunk:
            break
        size += len(chunk)
        if size > limit:
            raise ValueError("Copy bound exceeded")
        digest.update(chunk)
    return digest.hexdigest()


def _space(fd, remaining=0):
    usage = os.fstatvfs(fd)
    floor, percent = v1.disk_limits()
    return usage.f_bavail * usage.f_frsize - remaining >= max(
        floor * v1.GIB, usage.f_blocks * usage.f_frsize * percent / 100)


def _worker(source, target, limit):
    """Fixed child: no subprocess, plugins, path lookup, or publication."""
    os.lseek(source, 0, os.SEEK_SET)
    copied = 0
    while True:
        chunk = os.read(source, 131072)
        if not chunk:
            break
        copied += len(chunk)
        if copied > limit:
            raise ValueError("Copy bound exceeded")
        view = memoryview(chunk)
        while view:
            count = os.write(target, view)
            if count <= 0:
                raise OSError("Short write")
            view = view[count:]
    os.fsync(target)


def copy_or_reuse(request, verify_request=None, timeout=60, interval=0.05):
    """Copy one verified local file or reuse identical output, never test/CI evidence."""
    if not callable(verify_request) or verify_request(request) is not True:
        raise ValueError("Untrusted copy request")
    v1.require_verified_transition()
    if (not isinstance(request, CopyRequest) or request.purpose != "output"
            or type(request.max_bytes) is not int or request.max_bytes < 0
            or not isinstance(request.source_identity, tuple) or len(request.source_identity) != 5
            or not isinstance(request.source_sha256, str) or len(request.source_sha256) != 64
            or any(c not in "0123456789abcdef" for c in request.source_sha256)
            or type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0
            or type(interval) not in (int, float) or not math.isfinite(interval) or interval <= 0):
        raise ValueError("Invalid copy request")
    srcdir, srcname = _parent(request.source)
    try:
        dstdir, dstname = _parent(request.destination)
        try:
            with v1.reservation():
                src = _open_regular(srcdir, srcname)
                try:
                    before = identity(os.fstat(src))
                    if (before != request.source_identity or before[2] > request.max_bytes
                            or _digest(src, request.max_bytes) != request.source_sha256
                            or identity(os.fstat(src)) != before
                            or identity(os.stat(srcname, dir_fd=srcdir, follow_symlinks=False)) != before):
                        raise ValueError("Source identity or content changed")
                    fingerprint = hashlib.sha256(json.dumps(
                        ["local-copy-v1", request.source, before, request.source_sha256,
                         request.destination, request.max_bytes],
                        separators=(",", ":")).encode()).hexdigest()
                    try:
                        existing = _open_regular(dstdir, dstname)
                    except FileNotFoundError:
                        existing = None
                    if existing is not None:
                        try:
                            output_before = identity(os.fstat(existing))
                            if (_digest(existing, request.max_bytes) != request.source_sha256
                                    or identity(os.fstat(existing)) != output_before
                                    or identity(os.stat(dstname, dir_fd=dstdir,
                                                        follow_symlinks=False)) != output_before
                                    or identity(os.fstat(src)) != before
                                    or identity(os.stat(srcname, dir_fd=srcdir,
                                                        follow_symlinks=False)) != before):
                                raise ValueError("Existing output is not verified")
                            return {"decision": "REUSE", "fingerprint": fingerprint,
                                    "sha256": request.source_sha256}
                        finally:
                            os.close(existing)
                    if not _space(dstdir, before[2]):
                        raise ValueError("Insufficient disk reserve")
                    return _copy(src, srcdir, srcname, dstdir, dstname, before, request, fingerprint,
                                 timeout, interval)
                finally:
                    os.close(src)
        finally:
            os.close(dstdir)
    finally:
        os.close(srcdir)


def _copy(src, srcdir, srcname, dstdir, dstname, before, request, fingerprint, timeout, interval):
    temp = ".guard-copy-" + uuid.uuid4().hex
    fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600, dir_fd=dstdir)
    pid = None
    reaped = False
    try:
        pid = os.fork()
        if pid == 0:
            try:
                _worker(src, fd, request.max_bytes)
                os._exit(0)
            except BaseException:
                os._exit(1)
        deadline = time.monotonic() + timeout
        while True:
            if not _space(dstdir):
                raise ValueError("Disk reserve exhausted")
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                reaped = True
                if not os.WIFEXITED(status) or os.WEXITSTATUS(status) != 0:
                    raise ValueError("Copy worker failed")
                break
            if time.monotonic() >= deadline:
                raise TimeoutError("Copy worker timed out")
            time.sleep(interval)
        if (identity(os.fstat(src)) != before or _digest(src, request.max_bytes) != request.source_sha256
                or identity(os.fstat(src)) != before
                or identity(os.stat(srcname, dir_fd=srcdir, follow_symlinks=False)) != before
                or _digest(fd, request.max_bytes) != request.source_sha256
                or identity(os.stat(temp, dir_fd=dstdir, follow_symlinks=False))
                != identity(os.fstat(fd))
                or not _space(dstdir)):
            raise ValueError("Copy verification failed")
        os.link(temp, dstname, src_dir_fd=dstdir, dst_dir_fd=dstdir, follow_symlinks=False)
        return {"decision": "COPY", "fingerprint": fingerprint, "sha256": request.source_sha256}
    finally:
        if pid and not reaped:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(pid, 0)
        os.close(fd)
        os.unlink(temp, dir_fd=dstdir)
