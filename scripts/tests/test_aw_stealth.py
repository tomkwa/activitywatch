import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "aw_stealth.py"
sys.path.insert(0, str(SCRIPT.parent))

import aw_stealth  # noqa: E402

PORT = "56789"
FAKE_AW_TAURI = f"""#!{sys.executable}
import http.server, sys
class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"null")
assert sys.argv[1] == "--daemon"
http.server.HTTPServer(("127.0.0.1", int(sys.argv[3])), Handler).serve_forever()
"""


def test_private_status():
    def window(minutes):
        end = datetime.now(timezone.utc) + timedelta(minutes=minutes)
        # chrono's format: nanoseconds and a Z suffix
        return ["", f"{end:%Y-%m-%dT%H:%M:%S}.123456789Z"]

    assert aw_stealth.private_status(None) == "logging"
    assert aw_stealth.private_status(window(-1)) == "logging"
    assert "nothing is logged" in aw_stealth.private_status(window(5))


def test_start_status_stop(tmp_path):
    fake = tmp_path / "aw-tauri"
    fake.write_text(FAKE_AW_TAURI)
    fake.chmod(0o755)
    env = {**os.environ, "HOME": str(tmp_path), "AW_TAURI": str(fake)}

    def run(command):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--port", PORT, command],
            env=env, capture_output=True, text=True, timeout=60,
        )

    assert run("status").returncode != 0
    assert run("start").returncode == 0
    try:
        assert run("status").stdout.strip() == "Running, logging"
        assert "already running" in run("start").stderr
    finally:
        assert run("stop").returncode == 0
    assert run("stop").returncode != 0
