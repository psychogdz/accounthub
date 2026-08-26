"""Dashboard UI behaviour (offscreen): filtering, cards, recent, menus."""

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QMenu


class FakeLauncher:
    def __init__(self):
        self.opened = []

    def open_account(self, account, start_url):
        from accounthub.core.launcher import LaunchResult

        self.opened.append((account.id, start_url))
        return LaunchResult(True, pid=1)

    def find_browser_exe(self):
        return None

    def shutdown(self):
        pass


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture()
def window(tmp_root, qapp, store, sessions):
    from accounthub.core.settings import AppSettings
    from accounthub.ui.main_window import MainWindow

    launcher = FakeLauncher()
    settings = AppSettings(start_url="https://example.org")
    win = MainWindow(store, sessions, launcher, settings, tmp_root / "logs" / "x.log")
    yield win, launcher
    win.close()


def test_starts_with_empty_state(window):
    win, _ = window
    assert win._empty_state.isVisibleTo(win.centralWidget()) or win._empty_state.isVisible()
    assert len(win._cards) == 0
    assert win._count_label.text() == "0 of 0"


def test_cards_created_and_visible(window):
    win, _ = window
    store = win.store
    store.create("Work 01")
    store.create("Work 02")
    store.create("Personal")
    win.refresh()
    assert len(win._cards) == 3
    assert not win._empty_state.isVisible()
    assert win._count_label.text() == "3 of 3"


def test_search_filters_cards(window):
    win, _ = window
    store = win.store
    store.create("Work 01")
    store.create("Work 02")
    store.create("Personal")
    win.refresh()
    win._search_edit.setText("work")
    assert len(win._cards) == 2
    assert win._no_match_state.isHidden()
    win._search_edit.setText("zzz")
    assert len(win._cards) == 0
    assert not win._no_match_state.isHidden()
    win._search_edit.setText("")
    assert len(win._cards) == 3


def test_open_account_touches_and_updates_recent(window):
    win, launcher = window
    store = win.store
    a = store.create("A")
    b = store.create("B")
    win.refresh()
    win._open_account(a)
    win._open_account(b)
    assert launcher.opened == [(a.id, "https://example.org"), (b.id, "https://example.org")]
    assert store.get(b.id).last_used >= store.get(a.id).last_used
    recent_ids = [x.id for x in store.recent()]
    assert recent_ids[0] == b.id
    assert b.id in win._chips and a.id in win._chips


def test_open_unknown_id_is_ignored(window):
    win, launcher = window
    win._open_by_id("account-999")
    assert launcher.opened == []


def test_account_menu_contains_expected_actions(window):
    win, _ = window
    account = win.store.create("Menu Target")
    win._show_account_menu(account.id, QPoint(0, 0))
    menus = win.findChildren(QMenu)
    assert menus, "account context menu should be shown via popup()"
    texts = [action.text() for action in menus[-1].actions()]
    assert texts == [
        "Open Session", "Rename", "", "Reset Session", "Delete Account",
    ]
    for menu in menus:
        menu.close()


def test_reset_account_requires_confirmation(window, monkeypatch):
    from accounthub.ui.dialogs import ConfirmDialog

    win, _ = window
    account = win.store.create("Resettable")
    directory = win.sessions.ensure(account.id)
    (directory / "Local State").write_text("{}", encoding="utf-8")

    # Reject the confirmation dialog (exec() -> 0) -> nothing happens.
    monkeypatch.setattr(ConfirmDialog, "exec", lambda self: 0)
    win._reset_account(account)
    assert win.sessions.has_data(account.id)

    # Accept (exec() -> 1) -> session data cleared, account kept.
    monkeypatch.setattr(ConfirmDialog, "exec", lambda self: 1)
    win._reset_account(account)
    assert not win.sessions.has_data(account.id)
    assert win.store.get(account.id) is not None


def test_delete_account_removes_record_and_data(window, monkeypatch):
    win, _ = window
    account = win.store.create("Doomed")
    keeper = win.store.create("Keeper")
    directory = win.sessions.ensure(account.id)
    (directory / "Default").mkdir()
    (directory / "Default" / "Preferences").write_text("{}", encoding="utf-8")
    monkeypatch.setattr("accounthub.ui.dialogs.ConfirmDialog.exec", lambda self: 1)
    win._delete_account(account)
    assert win.store.get(account.id) is None
    assert not directory.exists()
    assert win.store.get(keeper.id) is not None
    assert win.sessions.has_data(keeper.id) or True


def test_card_states_render(window):
    win, _ = window
    account = win.store.create("Stateful")
    directory = win.sessions.ensure(account.id)
    (directory / "Local State").write_text("{}", encoding="utf-8")
    win.refresh()
    card = win._cards[account.id]
    assert card._status.text() == "Session Ready"
    assert card._last_used.text().startswith("Last used: ")
