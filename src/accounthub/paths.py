"""Portable path resolution.

All app-owned data (browser, sessions, config, logs) lives under the
application root: the folder containing AccountHub.exe in a packaged build,
or the project root during development. Nothing is stored in AppData.
"""

from __future__ import annotations

import sys
from pathlib import Path

_override: Path | None = None


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def default_root() -> Path:
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def set_root_override(root: Path | None) -> None:
    """Redirect the portable root (used by tests and the self-test)."""
    global _override
    _override = Path(root).resolve() if root is not None else None


def clear_override() -> None:
    set_root_override(None)


def app_root() -> Path:
    return _override if _override is not None else default_root()


def browser_dir() -> Path:
    return app_root() / "browser"


def sessions_dir() -> Path:
    return app_root() / "sessions"


def config_dir() -> Path:
    return app_root() / "config"


def logs_dir() -> Path:
    return app_root() / "logs"


def accounts_file() -> Path:
    return config_dir() / "accounts.json"


def settings_file() -> Path:
    return config_dir() / "settings.json"


def ensure_runtime_dirs() -> None:
    for directory in (browser_dir(), sessions_dir(), config_dir(), logs_dir()):
        directory.mkdir(parents=True, exist_ok=True)
