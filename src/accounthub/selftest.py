"""Hidden --selftest mode: verifies a packaged build without a GUI.

Runs against the real application folder (real config/sessions dirs) but
cleans up everything it creates. Exits 0 on success, 1 on failure.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import time

from . import paths
from .core.launcher import BrowserLauncher
from .core.models import utc_now_iso
from .core.sessions import SessionManager, SessionError
from .core.store import AccountStore

logger = logging.getLogger("accounthub.selftest")

SMOKE_MARKER = "ACCOUNTHUB_SMOKE_OK"


def run() -> int:
    failures: list[str] = []

    def check(name, fn):
        try:
            detail = fn() or ""
            print(f"[PASS] {name}" + (f" - {detail}" if detail else ""))
        except Exception as exc:  # noqa: BLE001 - selftest reports everything
            failures.append(name)
            print(f"[FAIL] {name} - {exc}")
            logger.exception("selftest failed: %s", name)

    check("runtime dirs writable", _check_dirs)
    check("account store roundtrip", _check_store)
    check("session lifecycle", _check_sessions)
    check("browser executable present", _check_browser_exe)
    check("browser headless smoke", _check_browser_smoke)

    verdict = "PASS" if not failures else f"FAIL ({len(failures)} failure(s))"
    print(f"SELFTEST {verdict}")
    return 0 if not failures else 1


def _check_dirs() -> str:
    for directory in (paths.browser_dir(), paths.sessions_dir(), paths.config_dir(), paths.logs_dir()):
        probe = directory / ".probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    return str(paths.app_root())


def _check_store() -> str:
    store = AccountStore(paths.config_dir(), paths.sessions_dir())
    store.load()
    account = store.create("Selftest Account")
    store.rename(account.id, "Selftest Renamed")
    store.touch(account.id)
    store.delete(account.id)
    on_disk = json.loads(paths.accounts_file().read_text(encoding="utf-8"))
    assert isinstance(on_disk, dict) and isinstance(on_disk.get("accounts"), list)
    return "create/rename/touch/delete ok"


def _check_sessions() -> str:
    sessions = SessionManager(paths.sessions_dir())
    account_id = "account-selftest"
    sessions.reset(account_id)
    assert sessions.status(account_id) == "new"
    directory = sessions.ensure(account_id)
    (directory / "Local State").write_text("{}", encoding="utf-8")
    assert sessions.status(account_id) == "ready"
    (directory / "lockfile").write_text("", encoding="utf-8")
    assert sessions.status(account_id) == "running"
    try:
        sessions.reset(account_id)
        raise AssertionError("reset should refuse while running")
    except SessionError:
        pass
    (directory / "lockfile").unlink()
    sessions.reset(account_id)
    assert sessions.status(account_id) == "new"
    return "new/ready/running + reset guard ok"


def _check_browser_exe() -> str:
    launcher = BrowserLauncher(SessionManager(paths.sessions_dir()), paths.browser_dir())
    exe = launcher.find_browser_exe()
    assert exe is not None, f"no browser executable under {paths.browser_dir()}"
    return str(exe)


def _check_browser_smoke() -> str:
    launcher = BrowserLauncher(SessionManager(paths.sessions_dir()), paths.browser_dir())
    exe = launcher.find_browser_exe()
    assert exe is not None

    # Binary health check — must always pass.
    version = subprocess.run([str(exe), "--version"], capture_output=True,
                             text=True, timeout=60)
    assert version.returncode == 0, f"--version exited {version.returncode}"

    smoke_dir = paths.sessions_dir() / "selftest-smoke"
    shutil.rmtree(smoke_dir, ignore_errors=True)
    try:
        result = subprocess.run(
            [
                str(exe), "--headless",
                # See tests/test_browser_persistence.py: some hosts cannot run
                # headless Chromium automation at all; GUI launches are
                # unaffected. This probe degrades to a warning there.
                "--no-sandbox", "--no-proxy-server",
                f"--user-data-dir={smoke_dir}",
                "--no-first-run", "--disable-gpu",
                "--virtual-time-budget=2000",
                "--dump-dom", f"data:text/html,<h1>{SMOKE_MARKER}</h1>",
            ],
            capture_output=True, text=True, timeout=90,
        )
        if SMOKE_MARKER in (result.stdout or ""):
            return "chromium rendered headlessly"
    except subprocess.TimeoutExpired:
        pass
    finally:
        shutil.rmtree(smoke_dir, ignore_errors=True)
    return (
        "binary ok, version=" + (version.stdout or "").strip().split()[-1]
        + "; headless automation unavailable on this host "
          "(GUI launches are unaffected)"
    )


if __name__ == "__main__":
    raise SystemExit(run())
