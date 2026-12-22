#!/usr/bin/env python3
"""Run ActivityWatch from the terminal only: no tray icon, no windows.

aw_stealth.py start           start in the background
aw_stealth.py stop            stop it
aw_stealth.py status          is it running, is private mode on
aw_stealth.py private 30      log nothing for 30 minutes
aw_stealth.py private 0       end private mode now
"""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

STATE_DIR = Path.home() / ".cache" / "aw-stealth"
PID_FILE = STATE_DIR / "pid"
LOG_FILE = STATE_DIR / "log"
MAC_APP = "/Applications/ActivityWatch.app/Contents/MacOS/aw-tauri"
# The server is local, so never go through a configured HTTP proxy.
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api(port: int, path: str, method: str = "GET"):
    # shortcut: sends no API key, add an Authorization header if `[auth] api_key` is ever set.
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/0/{path}", method=method
    )
    with OPENER.open(request, timeout=5) as response:
        return json.load(response)


def is_up(port: int) -> bool:
    try:
        api(port, "info")
        return True
    except (OSError, ValueError):
        return False


def running_pid():
    """PID of the aw-tauri we started, or None if it is gone."""
    try:
        pid = int(PID_FILE.read_text())
    except (OSError, ValueError):
        return None
    # The PID may have been reused since, so check what it is before trusting it.
    ps = subprocess.run(
        ["ps", "-p", str(pid), "-o", "stat=,args="], capture_output=True, text=True
    ).stdout.strip()
    return pid if "--daemon" in ps and not ps.startswith("Z") else None


def start(port: int) -> str:
    if is_up(port):
        sys.exit(f"ActivityWatch is already running on port {port}")
    binary = os.environ.get("AW_TAURI") or shutil.which("aw-tauri") or MAC_APP
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("w") as log:
        try:
            process = subprocess.Popen(
                [binary, "--daemon", "--port", str(port)],
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                start_new_session=True,  # survives closing the terminal
            )
        except OSError as e:
            sys.exit(f"Cannot run aw-tauri ({e}); install it or set AW_TAURI")
    PID_FILE.write_text(str(process.pid))
    # The first start may import an old database before the server answers.
    for _ in range(120):
        if process.poll() is not None:
            sys.exit(f"aw-tauri exited, see {LOG_FILE}")
        if is_up(port):
            return f"Started (pid {process.pid}), dashboard: http://localhost:{port}"
        time.sleep(0.5)
    sys.exit(f"Still not answering after 60 s, see {LOG_FILE}")


def stop() -> str:
    pid = running_pid()
    if pid is None:
        sys.exit("Not running (or not started with this command)")
    os.kill(pid, signal.SIGTERM)
    for _ in range(60):
        if running_pid() is None:
            PID_FILE.unlink()
            return "Stopped"
        time.sleep(0.5)
    sys.exit(f"pid {pid} is still shutting down after 30 s")


def private_status(window) -> str:
    """Describe a `[start, end]` window as returned by the server, or None."""
    if window:
        # Drop the fraction: chrono writes nanoseconds, older Pythons reject them.
        end = datetime.fromisoformat(window[1][:19] + "+00:00")
        if end.timestamp() > time.time():
            return f"private mode until {end.astimezone():%Y-%m-%d %H:%M}, nothing is logged"
    return "logging"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--port", type=int, default=5600)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("start", "stop", "status"):
        commands.add_parser(name)
    commands.add_parser("private").add_argument("minutes", type=int)
    args = parser.parse_args()

    if sys.platform == "win32":
        sys.exit("aw_stealth.py supports Linux and macOS only")
    if args.command == "start":
        print(start(args.port))
    elif args.command == "stop":
        print(stop())
    else:
        try:
            if args.command == "private":
                window = api(args.port, f"private?minutes={args.minutes}", "POST")
            else:
                window = api(args.port, "settings/private_window")
        except urllib.error.HTTPError as e:
            sys.exit(f"The server refused: {e}")
        except OSError:
            sys.exit(f"ActivityWatch is not running on port {args.port}")
        print(f"Running, {private_status(window)}")


if __name__ == "__main__":
    main()
