"""Bounded macOS process observations; not an arbitrary containment guarantee.

Only processes launched and owned by the caller may be passed to these helpers.
Unknown, detached, inaccessible and raced observations never imply completion.
"""

import ctypes
from dataclasses import asdict, dataclass
import os
import subprocess
import sys

from scripts import resource_guard as v1


class BSDInfo(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint32) for name in (
        "flags", "status", "xstatus", "pid", "ppid", "uid", "gid", "ruid",
        "rgid", "svuid", "svgid", "reserved"
    )] + [
        ("comm", ctypes.c_char * 16), ("name", ctypes.c_char * 32),
        ("nfiles", ctypes.c_uint32), ("pgid", ctypes.c_uint32),
        ("jobc", ctypes.c_uint32), ("tdev", ctypes.c_uint32),
        ("tpgid", ctypes.c_uint32), ("nice", ctypes.c_int32),
        ("start_sec", ctypes.c_uint64), ("start_usec", ctypes.c_uint64),
    ]


@dataclass(frozen=True)
class Identity:
    pid: int
    uid: int
    pgid: int
    sid: int
    start_sec: int
    start_usec: int


class MacProcessSource:
    """Use libproc for BSD identity and group membership; no process-wide scan."""

    def __init__(self):
        if sys.platform != "darwin":
            raise OSError("macOS libproc unavailable")
        self.lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
        self.lib.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                                          ctypes.c_void_p, ctypes.c_int]
        self.lib.proc_pidinfo.restype = ctypes.c_int
        self.lib.proc_listpids.argtypes = [ctypes.c_uint32, ctypes.c_uint32,
                                           ctypes.c_void_p, ctypes.c_int]
        self.lib.proc_listpids.restype = ctypes.c_int

    def identity(self, pid):
        info = BSDInfo()
        size = self.lib.proc_pidinfo(pid, 3, 0, ctypes.byref(info), ctypes.sizeof(info))
        if size != ctypes.sizeof(info) or info.pid != pid:
            raise OSError("Process identity unavailable")
        return Identity(info.pid, info.uid, info.pgid, os.getsid(pid),
                        info.start_sec, info.start_usec)

    def group(self, pgid):
        entries = (ctypes.c_int * 4096)()
        ctypes.set_errno(0)
        size = self.lib.proc_listpids(2, pgid, entries, ctypes.sizeof(entries))
        if size < 0 or size >= ctypes.sizeof(entries) or size % ctypes.sizeof(ctypes.c_int):
            raise OSError("Process group membership unavailable or truncated")
        if size == 0 and ctypes.get_errno():
            raise OSError("Process group membership unavailable")
        return tuple(pid for pid in entries[:size // ctypes.sizeof(ctypes.c_int)] if pid > 0)


def capture(process, source):
    """Capture only an owned session leader immediately after Popen."""
    identity = source.identity(process.pid)
    if (identity.pid != process.pid or identity.uid != os.getuid()
            or identity.pgid != identity.pid or identity.sid != identity.pid
            or identity.start_sec <= 0 or not 0 <= identity.start_usec < 1_000_000):
        raise ValueError("Unverified owned process identity")
    return identity


def observe_group(identity, source):
    """Report corroborated membership without treating absence as containment."""
    try:
        members = source.group(identity.pgid)
        observed = []
        for pid in members:
            current = source.identity(pid)
            if (current.uid != identity.uid or current.pgid != identity.pgid
                    or current.sid != identity.sid
                    or (current.start_sec, current.start_usec) < (identity.start_sec, identity.start_usec)
                    or (pid == identity.pid and current != identity)):
                return {"status": "UNKNOWN", "reason": "identity_mismatch"}
            observed.append(asdict(current))
        return {"status": "LIVE" if observed else "UNKNOWN", "members": observed,
                "reason": "members_observed" if observed else "absence_not_containment"}
    except (OSError, ValueError):
        return {"status": "UNKNOWN", "reason": "observation_unavailable"}


def cancel_child(process, identity, source, timeout):
    """Signal only the unreaped owned child after verifying its full identity."""
    if process.pid != identity.pid or process.poll() is not None:
        return {"status": "UNKNOWN", "reason": "child_not_live"}
    try:
        current = source.identity(process.pid)
    except OSError:
        return {"status": "UNKNOWN", "reason": "identity_unavailable"}
    if current != identity or identity.uid != os.getuid():
        return {"status": "UNKNOWN", "reason": "identity_mismatch"}
    try:
        process.terminate()
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"status": "UNKNOWN", "reason": "termination_timeout"}
    return {"status": "UNKNOWN", "reason": "child_reaped_descendants_unverified",
            "exit_code": process.returncode, "group": observe_group(identity, source)}


def save_evidence(identifier, identity, observation):
    """Persist bounded metadata in the existing private Guard state."""
    if not isinstance(identifier, str) or len(identifier) != 32 or any(
            c not in "0123456789abcdef" for c in identifier):
        raise ValueError("Invalid evidence ID")
    v1.save(v1.STATE / ("process-" + identifier + ".json"),
            {"version": 1, "identity": asdict(identity), "observation": observation})
