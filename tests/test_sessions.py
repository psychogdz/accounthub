"""SessionManager: status transitions and safe reset behaviour."""

import pytest

from accounthub.core.sessions import SessionError


def test_status_new(sessions):
    assert sessions.status("account-001") == "new"
    assert not sessions.has_data("account-001")


def test_status_ready_after_profile_markers(sessions):
    directory = sessions.ensure("account-001")
    assert sessions.status("account-001") == "new"
    (directory / "Local State").write_text("{}", encoding="utf-8")
    assert sessions.status("account-001") == "ready"


def test_status_running_with_lockfile(sessions):
    directory = sessions.ensure("account-001")
    (directory / "lockfile").write_text("", encoding="utf-8")
    assert sessions.status("account-001") == "running"


def test_reset_refuses_while_running(sessions):
    directory = sessions.ensure("account-001")
    (directory / "lockfile").write_text("", encoding="utf-8")
    with pytest.raises(SessionError):
        sessions.reset("account-001")
    assert directory.exists()


def test_reset_clears_data(sessions):
    directory = sessions.ensure("account-001")
    (directory / "Default").mkdir()
    (directory / "Default" / "Preferences").write_text("{}", encoding="utf-8")
    sessions.reset("account-001")
    assert sessions.status("account-001") == "new"


def test_reset_missing_dir_is_noop(sessions):
    sessions.reset("account-does-not-exist")


def test_each_account_has_distinct_directory(sessions):
    assert sessions.dir_for("account-001") != sessions.dir_for("account-002")
    assert sessions.dir_for("account-001").name == "account-001"
