"""Host the live docs for 12 hours, independent of the process that starts it.

A server started by the desktop app's preview or by an agent's shell is closed with
it. This one is started through WMI (Windows) or in a new session (elsewhere), so it
outlives both.

    pixi run docs-host           start it, or reuse this checkout's and restart its 12 h
    pixi run docs-host --stop    stop it (needed before deleting its worktree)
"""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BUILD = REPO / "docs" / "_build"
STATE = BUILD / "host.json"
LOG = BUILD / "host.log"
HOURS = 12
WINDOWS = os.name == "nt"


def read_state():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return None


def write_state(state):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    os.replace(tmp, STATE)


def listening(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


def alive():
    """Whether the supervisor is running: it touches LOG every 2 s."""
    return LOG.exists() and time.time() - LOG.stat().st_mtime < 15


def free_port():
    """First free port from one derived from this checkout's path.

    The port is picked before the first build but bound after it, so worktrees
    starting together, or previews (which count up from 8000), must not share it.
    """
    first = 8100 + zlib.crc32(str(REPO).encode()) % 800
    return next(p for p in range(first, first + 100) if not listening(p))


def spawn_detached(cmd):
    if not WINDOWS:
        subprocess.Popen(cmd, cwd=REPO, start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    env = dict(os.environ, HOST_CMD=subprocess.list2cmdline(cmd), HOST_CWD=str(REPO))
    script = (
        "$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments "
        "@{CommandLine=$env:HOST_CMD; CurrentDirectory=$env:HOST_CWD}; exit $r.ReturnValue"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script], env=env, check=True)


def kill_tree(proc):
    if proc.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        os.killpg(proc.pid, 15)
    proc.wait()


def supervise(port, pixi):
    """Run docs-serve until the deadline in STATE, or until STATE is removed or replaced."""
    with LOG.open("w") as log:
        proc = subprocess.Popen(
            [pixi, "run", "--manifest-path", str(REPO / "pixi.toml"), "docs-serve", "--port", str(port)],
            cwd=REPO, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            start_new_session=not WINDOWS,
            creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0,
        )
        try:
            while proc.poll() is None:
                state = read_state()
                if not state or state["port"] != port or time.time() > state["deadline"]:
                    break
                os.utime(LOG)
                time.sleep(2)
        finally:
            kill_tree(proc)
            state = read_state()
            if state and state["port"] == port:
                STATE.unlink(missing_ok=True)


def wait_for(check, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(1)
    return False


def start():
    BUILD.mkdir(parents=True, exist_ok=True)
    state = read_state()
    if state and alive():
        port = state["port"]
        write_state({"port": port, "deadline": time.time() + HOURS * 3600})
    else:
        port = free_port()
        write_state({"port": port, "deadline": time.time() + HOURS * 3600})
        python = Path(sys.executable)
        if WINDOWS:
            python = python.with_name("pythonw.exe")  # no console window
        pixi = os.environ.get("PIXI_EXE") or shutil.which("pixi")
        spawn_detached([str(python), str(Path(__file__).resolve()), "--supervise", str(port), pixi])
    # The first build runs before the server starts listening.
    if not wait_for(lambda: listening(port), 300):
        sys.exit(f"Not listening on port {port} after 5 minutes; see {LOG}")
    # If another process took the port first, ours exits and the supervisor drops STATE.
    time.sleep(5)
    state = read_state()
    if not (state and state["port"] == port and alive()):
        sys.exit(f"Another process took port {port}; run again. See {LOG}")
    until = time.strftime("%a %H:%M", time.localtime(time.time() + HOURS * 3600))
    print(f"http://127.0.0.1:{port} until {until}")


def stop():
    state = read_state()
    running = state and alive()
    STATE.unlink(missing_ok=True)
    if not running:
        print("Not running")
    elif wait_for(lambda: not listening(state["port"]), 20):
        print(f"Stopped port {state['port']}")
    else:
        sys.exit(f"Port {state['port']} is still listening")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--supervise", nargs=2, metavar=("PORT", "PIXI"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.supervise:
        supervise(int(args.supervise[0]), args.supervise[1])
    elif args.stop:
        stop()
    else:
        start()
