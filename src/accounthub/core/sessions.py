"""SessionManager: one isolated, persistent browser profile per account.

Each account maps to sessions/<account-id>/ which is passed to Chromium as
its --user-data-dir. Chromium itself enforces single-ownership of a profile
while it runs (via its lockfile), which is what the running-state check reads.
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path


class SessionError(Exception):
    """Raised when session data cannot be safely modified."""


class SessionManager:
    def __init__(self, sessions_dir: Path) -> None:
        self._root = Path(sessions_dir)

    # ------------------------------------------------------------- locations
    def dir_for(self, account_id: str) -> Path:
        return self._root / account_id

    def ensure(self, account_id: str) -> Path:
        directory = self.dir_for(account_id)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def lockfile(self, account_id: str) -> Path:
        return self.dir_for(account_id) / "lockfile"

    # ----------------------------------------------------------------- state
    def is_running(self, account_id: str) -> bool:
        return self.lockfile(account_id).exists()

    def has_data(self, account_id: str) -> bool:
        directory = self.dir_for(account_id)
        if not directory.exists():
            return False
        markers = (
            directory / "Local State",
            directory / "Default" / "Preferences",
            directory / "Default" / "Network" / "Cookies",
            directory / "Default" / "Cookies",
        )
        return any(marker.exists() for marker in markers)

    def status(self, account_id: str) -> str:
        """One of 'running', 'ready' (has saved data) or 'new'."""
        if self.is_running(account_id):
            return "running"
        if self.has_data(account_id):
            return "ready"
        return "new"

    # ---------------------------------------------------------------- modify
    def _remove_dir(self, account_id: str) -> None:
        directory = self.dir_for(account_id)
        if not directory.exists():
            return
        if self.is_running(account_id):
            raise SessionError(
                "This account's browser is currently running. "
                "Close its window before continuing."
            )
        last_error: OSError | None = None
        for _ in range(3):
            try:
                shutil.rmtree(directory)
                return
            except OSError as exc:  # files can stay locked briefly after close
                last_error = exc
                time.sleep(0.6)
        raise SessionError(
            "Some session files are still locked. Close the browser and try again."
        ) from last_error

    def reset(self, account_id: str) -> None:
        """Remove saved browser data; the account itself is kept."""
        self._remove_dir(account_id)

    def remove_data(self, account_id: str) -> None:
        """Remove saved browser data as part of account deletion."""
        self._remove_dir(account_id)
