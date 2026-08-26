"""Account model. Only metadata lives here — never credentials or cookies."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone

ACCOUNT_ID_PATTERN = re.compile(r"^account-[a-z0-9]+(?:-[a-z0-9]+)*$")


def utc_now_iso() -> str:
    # Millisecond precision keeps ordering stable for rapid successive updates.
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _valid_timestamp(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        datetime.fromisoformat(value)
        return True
    except ValueError:
        return False


@dataclass
class Account:
    id: str
    name: str
    created_at: str
    last_used: str | None = None

    def to_record(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at,
            "last_used": self.last_used,
        }

    @staticmethod
    def from_record(data: dict) -> "Account | None":
        """Return an Account, or None when the record is invalid/corrupted."""
        if not isinstance(data, dict):
            return None
        account_id = data.get("id")
        name = data.get("name")
        created_at = data.get("created_at")
        last_used = data.get("last_used")
        if not isinstance(account_id, str) or not ACCOUNT_ID_PATTERN.match(account_id):
            return None
        if not isinstance(name, str) or not name.strip():
            return None
        if not _valid_timestamp(created_at):
            return None
        if last_used is not None and not _valid_timestamp(last_used):
            last_used = None
        return Account(
            id=account_id, name=name.strip(), created_at=created_at, last_used=last_used
        )
