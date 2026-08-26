"""End-to-end browser test with the real bundled Chromium.

Proves the core product promise with headless Chromium:
1. cookies + localStorage persist in a session directory across launches
2. a second session directory is fully isolated from the first.

Some hosts cannot run headless Chromium automation at all (corporate EDR,
automation sandboxes, background services blocked). The test pre-flights a
minimal data-URL render and skips instead of failing on such machines — the
GUI application path is not affected by those restrictions.
"""

import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from accounthub.core.launcher import BrowserLauncher
from accounthub.core.sessions import SessionManager

SET_PAGE = b"""<!doctype html><html><body><script>
document.cookie = "ah_probe=cookie42; path=/; max-age=3600";
localStorage.setItem("ah_probe", "ls42");
</script><p id="marker">PERSIST_WRITE_DONE</p></body></html>"""

GET_PAGE = b"""<!doctype html><html><body><script>
var c = (document.cookie.match(/(?:^|; )ah_probe=([^;]+)/) || [])[1] || "none";
var ls = localStorage.getItem("ah_probe") || "none";
document.write("<p id='out'>COOKIE=" + c + " LS=" + ls + "</p>");
</script></body></html>"""


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        page = SET_PAGE if self.path.startswith("/set") else GET_PAGE
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def _browser_exe():
    from accounthub import paths

    launcher = BrowserLauncher(SessionManager(paths.sessions_dir()), paths.browser_dir())
    return launcher.find_browser_exe()


def _headless_automation_works(exe) -> bool:
    """Pre-flight: can this host complete ANY headless dump within a deadline?"""
    try:
        result = subprocess.run(
            [
                str(exe), "--headless", "--no-sandbox", "--no-proxy-server",
                f"--user-data-dir={tempfile.mkdtemp(prefix='ah-preflight-')}",
                "--no-first-run", "--disable-gpu",
                "--virtual-time-budget=2000", "--dump-dom",
                "data:text/html,<p>PREFLIGHT_OK</p>",
            ],
            capture_output=True, text=True, timeout=60,
        )
        return "PREFLIGHT_OK" in (result.stdout or "")
    except (subprocess.TimeoutExpired, OSError):
        return False


def _dump(exe, user_data_dir, url):
    result = subprocess.run(
        [
            str(exe), "--headless",
            # Test-environment hardening: some automation hosts block
            # Chromium's sandbox broker or its background-service endpoints,
            # which would hang headless runs. The real GUI app passes none
            # of these flags.
            "--no-sandbox", "--no-proxy-server",
            f"--user-data-dir={user_data_dir}",
            "--no-first-run", "--disable-gpu", "--dump-dom", url,
        ],
        capture_output=True, text=True, timeout=120,
    )
    return result.stdout or ""


@pytest.mark.skipif(_browser_exe() is None, reason="bundled browser not downloaded yet")
def test_persistence_and_isolation(tmp_path, server):
    exe = _browser_exe()
    if not _headless_automation_works(exe):
        pytest.skip(
            "host cannot run headless Chromium automation "
            "(verify sessions via the GUI instead)"
        )
    dir_a = tmp_path / "account-a"
    dir_b = tmp_path / "account-b"

    # First visit in session A stores a cookie + localStorage entry.
    first = _dump(exe, dir_a, f"{server}/set")
    assert "PERSIST_WRITE_DONE" in first
    assert dir_a.exists()

    # Session A restart: the stored data survived.
    second = _dump(exe, dir_a, f"{server}/get")
    assert "COOKIE=cookie42" in second
    assert "LS=ls42" in second

    # Session B never sees session A's data.
    third = _dump(exe, dir_b, f"{server}/get")
    assert "COOKIE=none" in third
    assert "LS=none" in third
    assert dir_b.exists()

    # A remains intact after B ran.
    fourth = _dump(exe, dir_a, f"{server}/get")
    assert "COOKIE=cookie42" in fourth
