"""AccountStore: CRUD, persistence, validation and corruption safety."""

import json

import pytest

from accounthub.core.store import AccountStore


def _reload(store) -> AccountStore:
    from accounthub import paths

    fresh = AccountStore(paths.config_dir(), paths.sessions_dir())
    fresh.load()
    return fresh


def test_create_assigns_sequential_ids(store):
    a1 = store.create("Account 01")
    a2 = store.create("Account 02")
    assert (a1.id, a2.id) == ("account-001", "account-002")
    assert store.suggested_name() == "Account 03"


def test_create_rejects_empty_name(store):
    with pytest.raises(ValueError):
        store.create("   ")


def test_persist_across_reload(store):
    store.create("Work 01")
    store.create("Work 02")
    reloaded = _reload(store)
    assert [a.name for a in reloaded.list()] == ["Work 01", "Work 02"]
    assert [a.id for a in reloaded.list()] == ["account-001", "account-002"]


def test_rename_persists(store):
    account = store.create("Old Name")
    store.rename(account.id, "New Name")
    reloaded = _reload(store)
    assert reloaded.get(account.id).name == "New Name"


def test_touch_updates_last_used_and_recent_order(store):
    a = store.create("A")
    b = store.create("B")
    # Use well-separated timestamps: wall-clock granularity can collapse
    # rapid successive touches into the same instant.
    from accounthub.core.models import utc_now_iso

    base = utc_now_iso()
    a.last_used = base
    b.last_used = "2026-01-01T00:00:00.000+00:00"
    store.save()
    store.touch(a.id)
    assert store.recent()[0].id == a.id
    a.last_used = "2026-01-01T00:00:00.000+00:00"
    b.last_used = base
    store.save()
    assert [x.id for x in store.recent()] == [b.id, a.id]


def test_delete_removes_only_target(store):
    a = store.create("A")
    b = store.create("B")
    store.delete(a.id)
    reloaded = _reload(store)
    assert [x.id for x in reloaded.list()] == [b.id]


def test_create_clears_leftover_session_dir(tmp_path, store):
    from accounthub import paths

    leftover = paths.sessions_dir() / "account-001"
    leftover.mkdir(parents=True)
    (leftover / "Local State").write_text("{}", encoding="utf-8")
    store.create("Fresh")
    assert not leftover.exists()  # recycled id never adopts stale data


def test_corrupt_file_is_quarantined(tmp_path):
    from accounthub import paths

    paths.config_dir().mkdir(parents=True, exist_ok=True)
    paths.accounts_file().write_text("{not json at all", encoding="utf-8")
    store = AccountStore(paths.config_dir(), paths.sessions_dir())
    store.load()
    assert store.list() == []
    backups = list(paths.config_dir().glob("accounts.json.corrupt-*"))
    assert backups, "corrupt file should be quarantined"


def test_invalid_records_are_skipped(tmp_path):
    from accounthub import paths

    payload = {
        "version": 1,
        "accounts": [
            {"id": "account-001", "name": "Good", "created_at": "2026-01-01T00:00:00+00:00"},
            {"id": "../evil", "name": "Bad id", "created_at": "2026-01-01T00:00:00+00:00"},
            {"id": "account-003", "name": "", "created_at": "2026-01-01T00:00:00+00:00"},
            {"id": "account-004", "name": "Bad date", "created_at": "not-a-date"},
            "not-a-record",
        ],
    }
    paths.config_dir().mkdir(parents=True, exist_ok=True)
    paths.accounts_file().write_text(json.dumps(payload), encoding="utf-8")
    store = AccountStore(paths.config_dir(), paths.sessions_dir())
    store.load()
    assert [a.id for a in store.list()] == ["account-001"]


def test_atomic_write_leaves_no_temp(tmp_path, store):
    store.create("A")
    store.save()
    from accounthub import paths

    assert not (paths.config_dir() / "accounts.json.tmp").exists()
    data = json.loads(paths.accounts_file().read_text(encoding="utf-8"))
    assert data["version"] == 1
