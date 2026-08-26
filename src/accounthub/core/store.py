"""AccountStore: durable, validated persistence for account metadata.

The file is written atomically (write-to-temp + replace) and corrupted files
are quarantined instead of crashing the app. Session data never lives here.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import time
from pathlib import Path

from .models import Account, utc_now_iso

logger = logging.getLogger("accounthub.store")

FILE_VERSION = 1


class AccountStore:
    def __init__(self, config_dir: Path, sessions_dir: Path) -> None:
        self._config_dir = Path(config_dir)
        self._sessions_dir = Path(sessions_dir)
        self._file = self._config_dir / "accounts.json"
        self._accounts: list[Account] = []

    # ------------------------------------------------------------------ load
    def load(self) -> None:
        self._accounts = []
        if not self._file.exists():
            self.save()
            return
        try:
            raw = json.loads(self._file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            self._quarantine(exc)
            return
        records = raw.get("accounts") if isinstance(raw, dict) else None
        if not isinstance(records, list):
            self._quarantine(ValueError("missing 'accounts' list"))
            return
        seen: set[str] = set()
        for record in records:
            account = Account.from_record(record)
            if account is None or account.id in seen:
                logger.warning("Skipping invalid account record: %r", record)
                continue
            seen.add(account.id)
            self._accounts.append(account)
        self._accounts.sort(key=lambda a: (a.created_at, a.id))
        logger.info("Loaded %d account(s)", len(self._accounts))

    def _quarantine(self, exc: Exception) -> None:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        backup = self._file.with_name(f"accounts.json.corrupt-{stamp}")
        try:
            self._file.rename(backup)
            logger.error(
                "accounts.json was corrupted (%s); moved to %s", exc, backup.name
            )
        except OSError:
            logger.error("accounts.json was corrupted (%s) and could not be moved", exc)

    # ------------------------------------------------------------------ save
    def save(self) -> None:
        self._config_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": FILE_VERSION,
            "accounts": [account.to_record() for account in self._accounts],
        }
        tmp = self._file.with_suffix(".json.tmp")
        try:
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            os.replace(tmp, self._file)
        except OSError:
            logger.exception("Could not write accounts.json")
            raise

    # ----------------------------------------------------------------- query
    def list(self) -> list[Account]:
        return list(self._accounts)

    def get(self, account_id: str) -> Account | None:
        return next((a for a in self._accounts if a.id == account_id), None)

    def next_number(self) -> int:
        used = {a.id for a in self._accounts}
        number = 1
        while f"account-{number:03d}" in used:
            number += 1
        return number

    def suggested_name(self) -> str:
        return f"Account {self.next_number():02d}"

    def recent(self, limit: int = 5) -> list[Account]:
        used = [a for a in self._accounts if a.last_used]
        used.sort(key=lambda a: a.last_used or "", reverse=True)
        return used[:limit]

    # --------------------------------------------------------------- mutate
    def create(self, name: str) -> Account:
        name = name.strip()
        if not name:
            raise ValueError("Account name cannot be empty")
        account = Account(
            id=f"account-{self.next_number():03d}",
            name=name,
            created_at=utc_now_iso(),
        )
        leftover = self._sessions_dir / account.id
        if leftover.exists():
            # A recycled id must never adopt an old session's data.
            logger.info("Clearing leftover session dir for reused id %s", account.id)
            shutil.rmtree(leftover, ignore_errors=True)
        self._accounts.append(account)
        self.save()
        logger.info("Created account %s (%r)", account.id, account.name)
        return account

    def rename(self, account_id: str, new_name: str) -> Account:
        account = self.get(account_id)
        if account is None:
            raise KeyError(account_id)
        new_name = new_name.strip()
        if not new_name:
            raise ValueError("Account name cannot be empty")
        account.name = new_name
        self.save()
        logger.info("Renamed %s to %r", account_id, new_name)
        return account

    def delete(self, account_id: str) -> None:
        self._accounts = [a for a in self._accounts if a.id != account_id]
        self.save()
        logger.info("Deleted account %s", account_id)

    def touch(self, account_id: str) -> None:
        account = self.get(account_id)
        if account is None:
            return
        account.last_used = utc_now_iso()
        self.save()
