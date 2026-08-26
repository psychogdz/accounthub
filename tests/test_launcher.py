"""BrowserLauncher: exe discovery, argument construction and failure paths."""

import threading
import time

import pytest

from accounthub.core.launcher import BrowserLauncher
from accounthub.core.models import Account
from accounthub.core.sessions import SessionManager


def _account(id="account-001", name="Test"):
    return Account(id=id, name=name, created_at="2026-01-01T00:00:00+00:00")


def test_find_browser_exe_none(tmp_root):
    launcher = BrowserLauncher(SessionManager(tmp_root / "sessions"), tmp_root / "browser")
    assert launcher.find_browser_exe() is None


def test_find_browser_exe_discovers_chrome(tmp_root):
    exe = tmp_root / "browser" / "chrome-win64" / "chrome.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    launcher = BrowserLauncher(SessionManager(tmp_root / "sessions"), tmp_root / "browser")
    assert launcher.find_browser_exe() == exe


def test_open_account_missing_browser(tmp_root, sessions):
    launcher = BrowserLauncher(sessions, tmp_root / "browser")
    result = launcher.open_account(_account(), "https://example.com")
    assert not result.ok
    assert result.kind == "missing-browser"


def test_open_account_launch_failure(tmp_root, sessions, monkeypatch):
    exe = tmp_root / "browser" / "chrome-win64" / "chrome.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")

    def boom(*args, **kwargs):
        raise OSError("permission denied")

    monkeypatch.setattr("accounthub.core.launcher.subprocess.Popen", boom)
    launcher = BrowserLauncher(sessions, tmp_root / "browser")
    result = launcher.open_account(_account(), "https://example.com")
    assert not result.ok
    assert result.kind == "launch-failed"


class _FakeProc:
    def __init__(self):
        self.pid = 4242

    def wait(self, timeout=None):
        return 0

    def poll(self):
        return 0


@pytest.fixture()
def capture_spawn(monkeypatch):
    captured = {}

    def fake_popen(args, cwd=None, close_fds=False):
        captured["args"] = args
        captured["cwd"] = cwd
        return _FakeProc()

    monkeypatch.setattr("accounthub.core.launcher.subprocess.Popen", fake_popen)
    return captured


def _make_browser(tmp_root):
    exe = tmp_root / "browser" / "chrome-win64" / "chrome.exe"
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_bytes(b"")
    return exe


def test_fresh_session_opens_start_url(tmp_root, sessions, capture_spawn):
    exe = _make_browser(tmp_root)
    launcher = BrowserLauncher(sessions, tmp_root / "browser")
    result = launcher.open_account(_account(), "https://target.example")
    assert result.ok and result.pid == 4242
    args = capture_spawn["args"]
    assert args[0] == str(exe)
    user_data = [a for a in args if a.startswith("--user-data-dir=")]
    assert len(user_data) == 1
    assert user_data[0].endswith("account-001")
    assert args[-1] == "https://target.example"
    assert "--restore-last-session" not in args
    assert capture_spawn["cwd"] == str(exe.parent)


def test_existing_session_restores_instead_of_url(tmp_root, sessions, capture_spawn):
    _make_browser(tmp_root)
    directory = sessions.ensure("account-001")
    (directory / "Local State").write_text("{}", encoding="utf-8")
    launcher = BrowserLauncher(sessions, tmp_root / "browser")
    result = launcher.open_account(_account(), "https://target.example")
    assert result.ok
    args = capture_spawn["args"]
    assert "--restore-last-session" in args
    assert "https://target.example" not in args


def test_session_dirs_isolated_between_accounts(tmp_root, sessions, capture_spawn):
    _make_browser(tmp_root)
    launcher = BrowserLauncher(sessions, tmp_root / "browser")
    launcher.open_account(_account("account-001"), "https://target.example")
    first = [a for a in capture_spawn["args"] if a.startswith("--user-data-dir=")][0]
    launcher.open_account(_account("account-002"), "https://target.example")
    second = [a for a in capture_spawn["args"] if a.startswith("--user-data-dir=")][0]
    assert first != second
    assert first.endswith("account-001") and second.endswith("account-002")
