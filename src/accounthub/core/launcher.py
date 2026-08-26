"""BrowserLauncher: start the bundled Chromium with a per-account profile.

Chromium is launched as an independent process with --user-data-dir pointing
at the account's session directory. Launching an account whose browser is
already running makes Chromium delegate to the existing instance and open a
new window in that same isolated profile (the spawned process exits at once),
which is exactly the fast account-switching behaviour we want.
"""

from __future__ import annotations

import logging
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from .models import Account
from .sessions import SessionManager

logger = logging.getLogger("accounthub.launcher")

_EXE_PATTERNS = (
    "chrome.exe",
    "chrome-win64/chrome.exe",
    "chrome-win*/chrome.exe",
    "chromium*/chrome.exe",
    "chrome*/chrome.exe",
)


@dataclass
class LaunchResult:
    ok: bool
    pid: int | None = None
    kind: str = ""  # "" | "missing-browser" | "launch-failed"
    detail: str = ""


class BrowserLauncher(QObject):
    launched = Signal(str)   # account id
    exited = Signal(str)     # account id (spawned process ended)

    def __init__(self, sessions: SessionManager, browser_dir: Path, parent=None) -> None:
        super().__init__(parent)
        self._sessions = sessions
        self._browser_dir = Path(browser_dir)
        self._procs: dict[str, subprocess.Popen] = {}

    # ---------------------------------------------------------------- locate
    def find_browser_exe(self) -> Path | None:
        for pattern in _EXE_PATTERNS:
            matches = sorted(self._browser_dir.glob(pattern))
            if matches:
                return matches[0]
        return None

    # ---------------------------------------------------------------- launch
    def open_account(self, account: Account, start_url: str) -> LaunchResult:
        exe = self.find_browser_exe()
        if exe is None:
            logger.error("Browser executable not found under %s", self._browser_dir)
            return LaunchResult(
                False, kind="missing-browser", detail=f"no executable under {self._browser_dir}"
            )
        session_dir = self._sessions.ensure(account.id)
        args = [
            str(exe),
            f"--user-data-dir={session_dir}",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        restore = self._sessions.has_data(account.id)
        if restore:
            args.append("--restore-last-session")
        elif start_url:
            args.append(start_url)
        logger.info(
            "Launching browser for %s (%s session): %s",
            account.id, "restoring" if restore else "fresh", exe,
        )
        try:
            proc = subprocess.Popen(args, cwd=str(exe.parent), close_fds=True)
        except OSError as exc:
            logger.exception("Browser process could not be started")
            return LaunchResult(False, kind="launch-failed", detail=str(exc))
        self._procs[account.id] = proc
        self.launched.emit(account.id)
        threading.Thread(
            target=self._watch, args=(account.id, proc), daemon=True, name=f"watch-{account.id}"
        ).start()
        return LaunchResult(True, pid=proc.pid)

    def _watch(self, account_id: str, proc: subprocess.Popen) -> None:
        try:
            code = proc.wait()
        except Exception:
            code = None
        self._procs.pop(account_id, None)
        logger.debug("Browser process for %s exited (code=%s)", account_id, code)
        self.exited.emit(account_id)

    # ----------------------------------------------------------------- state
    def is_running_here(self, account_id: str) -> bool:
        proc = self._procs.get(account_id)
        return proc is not None and proc.poll() is None

    def shutdown(self) -> None:
        # Browsers are independent processes that persist their own state on
        # close; AccountHub never force-kills a user's browsing session.
        self._procs.clear()
