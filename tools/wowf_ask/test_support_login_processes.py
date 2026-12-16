import json
import os
import signal
import time
from pathlib import Path

from wask.connect import jobobj


def read_pids(pidfile, timeout=15.0):
    pidfile = Path(pidfile)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            return json.loads(pidfile.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            time.sleep(0.05)
    return None


def wait_gone(pid, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not jobobj.pid_running(pid):
            return True
        time.sleep(0.05)
    return not jobobj.pid_running(pid)


def kill_owned(pids):
    for pid in pids:
        if not jobobj.pid_running(pid):
            continue
        if os.name == "nt":
            jobobj.taskkill_tree(pid)
        else:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
