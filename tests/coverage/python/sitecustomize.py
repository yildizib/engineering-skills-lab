"""Private child-process tracer installed only in an isolated measurement run."""

import atexit
import json
import os
from pathlib import Path
import sys
import threading
import uuid


ROOT = Path(os.environ["PY_COVERAGE_ARCHIVE"]).resolve()
OUTPUT = Path(os.environ["PY_COVERAGE_OUTPUT"])
TOKEN = os.environ["PY_COVERAGE_TOKEN"]
LINES = {}
PATHS = {}


def trace(frame, event, arg):
    filename = frame.f_code.co_filename
    if filename not in PATHS:
        path = Path(filename)
        if not path.is_absolute():
            path = Path.cwd() / path
        try:
            relative = path.resolve().relative_to(ROOT).as_posix()
        except (ValueError, OSError):
            relative = ""
        PATHS[filename] = relative if relative.endswith(".py") else ""
    relative = PATHS[filename]
    if not relative:
        return None
    if event == "line":
        LINES.setdefault(relative, set()).add(frame.f_lineno)
    return trace


def save():
    record = {"token": TOKEN, "pid": os.getpid(),
              "lines": {path: sorted(lines) for path, lines in LINES.items()}}
    target = OUTPUT / (str(os.getpid()) + "-" + uuid.uuid4().hex + ".json")
    target.write_text(json.dumps(record), encoding="utf-8")


atexit.register(save)
threading.settrace(trace)
sys.settrace(trace)
