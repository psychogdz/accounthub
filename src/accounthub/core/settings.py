"""Minimal application settings (start page + theme). Everything else is fixed."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

logger = logging.getLogger("accounthub.settings")

DEFAULT_START_URL = "https://www.google.com"


@dataclass
class AppSettings:
    start_url: str = DEFAULT_START_URL
    theme: str = "dark"


def normalize_url(raw: str) -> str | None:
    """Return a usable http(s) URL from loose user input, or None if invalid."""
    value = (raw or "").strip()
    if not value or any(ch.isspace() for ch in value):
        return None
    scheme_match = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*)://", value)
    if scheme_match:
        if scheme_match.group(1).lower() not in ("http", "https"):
            return None
    else:
        if ":" in value.split("/", 1)[0]:  # e.g. "javascript:..." — not a web URL
            return None
        value = f"https://{value}"
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return value


def load_settings(config_dir: Path) -> AppSettings:
    file = Path(config_dir) / "settings.json"
    if not file.exists():
        return AppSettings()
    try:
        raw = json.loads(file.read_text(encoding="utf-8"))
        settings = AppSettings(
            start_url=raw.get("start_url") if isinstance(raw.get("start_url"), str) else DEFAULT_START_URL,
            theme=raw.get("theme") if isinstance(raw.get("theme"), str) else "dark",
        )
    except (OSError, json.JSONDecodeError, AttributeError) as exc:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        try:
            file.rename(file.with_name(f"settings.json.corrupt-{stamp}"))
        except OSError:
            pass
        logger.warning("settings.json was corrupted (%s); using defaults", exc)
        return AppSettings()
    if not normalize_url(settings.start_url):
        settings.start_url = DEFAULT_START_URL
    return settings


def save_settings(config_dir: Path, settings: AppSettings) -> None:
    file = Path(config_dir) / "settings.json"
    file.parent.mkdir(parents=True, exist_ok=True)
    tmp = file.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")
    os.replace(tmp, file)
