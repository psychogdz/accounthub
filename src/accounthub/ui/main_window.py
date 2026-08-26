"""MainWindow: the AccountHub dashboard."""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QPropertyAnimation, QTimer, Qt
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core.launcher import LaunchResult
from ..core.models import Account
from ..core.sessions import SessionError, SessionManager
from ..core.settings import AppSettings, save_settings
from ..core.store import AccountStore
from ..utils.timefmt import relative_time
from .. import paths
from .card import AccountCard
from .dialogs import (
    AddAccountDialog,
    ConfirmDialog,
    ErrorDialog,
    RenameAccountDialog,
    SettingsDialog,
)
from .flow import FlowLayout
from .icons import app_icon, avatar_pixmap

logger = logging.getLogger("accounthub.ui")

RECENT_LIMIT = 5


class MainWindow(QMainWindow):
    def __init__(self, store: AccountStore, sessions: SessionManager, launcher,
                 settings: AppSettings, log_file: Path) -> None:
        super().__init__()
        self.store = store
        self.sessions = sessions
        self.launcher = launcher
        self.settings = settings
        self.log_file = log_file

        self.setWindowTitle("AccountHub")
        self.setMinimumSize(880, 620)
        self.resize(1120, 740)
        self.setWindowIcon(app_icon())

        self._cards: dict[str, AccountCard] = {}
        self._chips: dict[str, QFrame] = {}

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_header())

        body = QScrollArea()
        body.setWidgetResizable(True)
        body.setFrameShape(QFrame.Shape.NoFrame)
        body.setObjectName("BodyScroll")
        container = QWidget()
        container.setObjectName("BodyContainer")
        body.setWidget(container)
        root.addWidget(body, 1)

        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(28, 18, 28, 28)
        container_layout.setSpacing(16)

        # ---- recent strip
        self._recent_panel = QWidget()
        recent_layout = QVBoxLayout(self._recent_panel)
        recent_layout.setContentsMargins(0, 0, 0, 0)
        recent_layout.setSpacing(10)
        recent_label = QLabel("RECENT")
        recent_label.setObjectName("SectionLabel")
        recent_layout.addWidget(recent_label)
        self._recent_row = QWidget()
        self._recent_row_layout = QHBoxLayout(self._recent_row)
        self._recent_row_layout.setContentsMargins(0, 0, 0, 0)
        self._recent_row_layout.setSpacing(10)
        self._recent_row_layout.addStretch(1)
        recent_layout.addWidget(self._recent_row)
        container_layout.addWidget(self._recent_panel)

        # ---- accounts section
        header_row = QHBoxLayout()
        accounts_label = QLabel("ACCOUNTS")
        accounts_label.setObjectName("SectionLabel")
        self._count_label = QLabel()
        self._count_label.setObjectName("MutedLabel")
        header_row.addWidget(accounts_label)
        header_row.addSpacing(8)
        header_row.addWidget(self._count_label)
        header_row.addStretch(1)
        container_layout.addLayout(header_row)

        self._cards_host = QWidget()
        self._flow = FlowLayout(self._cards_host, spacing=16)
        container_layout.addWidget(self._cards_host)

        # ---- empty / no-match states
        self._empty_state = self._build_empty_state()
        self._no_match_state = self._build_no_match_state()
        container_layout.addWidget(self._empty_state)
        container_layout.addWidget(self._no_match_state)
        container_layout.addStretch(1)

        self._search_edit.textChanged.connect(lambda _t: self.refresh())
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(4000)
        self._poll_timer.timeout.connect(self._tick)
        self._poll_timer.start()

        self.refresh()

    # ---------------------------------------------------------------- header
    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(96)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(28, 0, 24, 0)
        layout.setSpacing(16)

        logo = QLabel()
        logo.setPixmap(app_icon().pixmap(46, 46))
        layout.addWidget(logo)

        brand = QVBoxLayout()
        brand.setSpacing(0)
        title = QLabel("AccountHub")
        title.setObjectName("BrandTitle")
        subtitle = QLabel("Manage your browser sessions")
        subtitle.setObjectName("BrandSub")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        layout.addLayout(brand)

        layout.addStretch(1)

        search_wrap = QFrame()
        search_wrap.setObjectName("SearchWrap")
        search_wrap.setFixedSize(330, 40)
        search_layout = QHBoxLayout(search_wrap)
        search_layout.setContentsMargins(13, 0, 13, 0)
        search_layout.setSpacing(9)
        icon = QLabel("\U0001f50d")
        icon.setObjectName("SearchIcon")
        search_layout.addWidget(icon)
        self._search_edit = QLineEdit()
        self._search_edit.setObjectName("SearchInner")
        self._search_edit.setPlaceholderText("Search accounts...")
        self._search_edit.setFrame(False)
        self._search_edit.setClearButtonEnabled(True)
        search_layout.addWidget(self._search_edit, 1)
        layout.addWidget(search_wrap)

        settings_button = QPushButton("\u2699")
        settings_button.setProperty("cls", "ghost")
        settings_button.setFixedSize(40, 40)
        settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_button.setToolTip("Settings")
        settings_button.clicked.connect(self._open_settings)
        layout.addWidget(settings_button)

        add_button = QPushButton("+  Add Account")
        add_button.setProperty("cls", "primary")
        add_button.setFixedHeight(40)
        add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        add_button.clicked.connect(self._add_account)
        layout.addWidget(add_button)
        return header

    # ---------------------------------------------------------- empty states
    def _build_empty_state(self) -> QWidget:
        state = QWidget()
        layout = QVBoxLayout(state)
        layout.setContentsMargins(0, 60, 0, 40)
        layout.setSpacing(12)
        big_button = QPushButton("+")
        big_button.setProperty("cls", "primary")
        big_button.setFixedSize(74, 74)
        big_button.setCursor(Qt.CursorShape.PointingHandCursor)
        font = big_button.font()
        font.setPointSize(26)
        font.setBold(True)
        big_button.setFont(font)
        big_button.clicked.connect(self._add_account)
        title = QLabel("No accounts yet")
        title.setObjectName("DialogTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel("Create your first isolated browser session.")
        subtitle.setObjectName("MutedLabel")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(big_button, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        return state

    def _build_no_match_state(self) -> QWidget:
        state = QWidget()
        layout = QVBoxLayout(state)
        layout.setContentsMargins(0, 40, 0, 20)
        layout.setSpacing(8)
        self._no_match_label = QLabel("No accounts match your search.")
        self._no_match_label.setObjectName("DialogTitle")
        self._no_match_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint = QLabel("Try a different search term.")
        hint.setObjectName("MutedLabel")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._no_match_label)
        layout.addWidget(hint)
        return state

    # --------------------------------------------------------------- refresh
    def refresh(self) -> None:
        query = self._search_edit.text().strip().lower()
        accounts = self.store.list()
        visible = [a for a in accounts if query in a.name.lower()]

        # Rebuild the card grid.
        for card in self._cards.values():
            self._flow.removeWidget(card)
            card.deleteLater()
        self._cards.clear()
        self._flow.clear()
        for account in visible:
            card = AccountCard(account, self.sessions)
            card.openRequested.connect(self._open_by_id)
            card.menuRequested.connect(self._show_account_menu)
            self._flow.addWidget(card)
            self._cards[account.id] = card
            self._fade_in(card)

        self._count_label.setText(f"{len(visible)} of {len(accounts)}")
        self._empty_state.setVisible(len(accounts) == 0)
        self._no_match_state.setVisible(len(accounts) > 0 and len(visible) == 0)
        self._cards_host.setVisible(len(visible) > 0)
        if query:
            self._no_match_label.setText(f"No accounts match \u201c{self._search_edit.text().strip()}\u201d")

        self._refresh_recent()
        self._recent_panel.setVisible(not query and bool(self.store.recent(RECENT_LIMIT)))

    def _refresh_recent(self) -> None:
        for chip in self._chips.values():
            self._recent_row_layout.removeWidget(chip)
            chip.deleteLater()
        self._chips.clear()
        for account in self.store.recent(RECENT_LIMIT):
            self._chips[account.id] = self._build_recent_chip(account)

    def _build_recent_chip(self, account: Account) -> QFrame:
        chip = QFrame()
        chip.setObjectName("RecentChip")
        chip.setFixedHeight(42)
        chip.setCursor(Qt.CursorShape.PointingHandCursor)
        chip.setToolTip("Open this account")
        layout = QHBoxLayout(chip)
        layout.setContentsMargins(15, 0, 15, 0)
        layout.setSpacing(8)
        avatar = QLabel()
        avatar.setPixmap(avatar_pixmap(account.name, 22))
        name = QLabel(account.name)
        name.setObjectName("ChipName")
        when = QLabel(relative_time(account.last_used))
        when.setObjectName("ChipTime")
        layout.addWidget(avatar)
        layout.addWidget(name)
        layout.addWidget(when)
        chip.mousePressEvent = lambda event, a=account: (
            self._open_by_id(a.id) if event.button() == Qt.MouseButton.LeftButton else None
        )
        self._recent_row_layout.insertWidget(self._recent_row_layout.count() - 1, chip)
        return chip

    def _fade_in(self, card: AccountCard) -> None:
        try:
            effect = QGraphicsOpacityEffect(card)
            card.setGraphicsEffect(effect)
            animation = QPropertyAnimation(effect, b"opacity", card)
            animation.setDuration(150)
            animation.setStartValue(0.0)
            animation.setEndValue(1.0)
            animation.finished.connect(lambda c=card: c.setGraphicsEffect(None))
            animation.start()
        except Exception:
            pass

    def _tick(self) -> None:
        for account_id, card in self._cards.items():
            account = self.store.get(account_id)
            if account is not None:
                card.set_account(account)
            else:
                card.refresh_state()
        self._refresh_recent()

    # ---------------------------------------------------------------- actions
    def _open_by_id(self, account_id: str) -> None:
        account = self.store.get(account_id)
        if account is not None:
            self._open_account(account)

    def _open_account(self, account: Account) -> None:
        while True:
            result = self.launcher.open_account(account, self.settings.start_url)
            if result.ok:
                self.store.touch(account.id)
                self.refresh()
                return
            dialog = ErrorDialog(self, self._launch_error_message(result))
            if dialog.exec() != ErrorDialog.DialogCode.Accepted:
                return

    @staticmethod
    def _launch_error_message(result: LaunchResult) -> str:
        if result.kind == "missing-browser":
            return ("Unable to open this account.\n\n"
                    "The bundled browser could not be found.\n"
                    "Make sure the browser folder is next to AccountHub.exe.")
        return ("Unable to open this account.\n\n"
                "The browser could not be started.")

    def _add_account(self) -> None:
        dialog = AddAccountDialog(self, self.store.suggested_name())
        if dialog.exec() != AddAccountDialog.DialogCode.Accepted:
            return
        try:
            account = self.store.create(dialog.name())
        except ValueError:
            return
        self.refresh()
        self._open_account(account)

    def _show_account_menu(self, account_id: str, global_pos) -> None:
        account = self.store.get(account_id)
        if account is None:
            return
        # popup() displays the menu asynchronously (no nested event loop),
        # so dismissing happens through normal clicks — including none at all.
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        open_action = menu.addAction("Open Session")
        rename_action = menu.addAction("Rename")
        menu.addSeparator()
        reset_action = menu.addAction("Reset Session")
        delete_action = menu.addAction("Delete Account")

        open_action.triggered.connect(lambda: self._open_account(account))
        rename_action.triggered.connect(lambda: self._rename_account(account))
        reset_action.triggered.connect(lambda: self._reset_account(account))
        delete_action.triggered.connect(lambda: self._delete_account(account))
        menu.popup(global_pos)

    def _rename_account(self, account: Account) -> None:
        dialog = RenameAccountDialog(self, account.name)
        if dialog.exec() != RenameAccountDialog.DialogCode.Accepted:
            return
        try:
            self.store.rename(account.id, dialog.name())
        except ValueError:
            return
        self.refresh()

    def _reset_account(self, account: Account) -> None:
        if self.sessions.is_running(account.id):
            self._notify_running(account, "reset")
            return
        dialog = ConfirmDialog(
            self,
            "Reset Session?",
            "This will remove the saved browser data for this account.",
            "Reset",
            danger=True,
        )
        if dialog.exec() != ConfirmDialog.DialogCode.Accepted:
            return
        try:
            self.sessions.reset(account.id)
        except SessionError as exc:
            self._notify(str(exc))
        self.refresh()

    def _delete_account(self, account: Account) -> None:
        if self.sessions.is_running(account.id):
            self._notify_running(account, "delete")
            return
        dialog = ConfirmDialog(
            self,
            "Delete Account?",
            "The account configuration and its saved session will be removed.",
            "Delete",
            danger=True,
        )
        if dialog.exec() != ConfirmDialog.DialogCode.Accepted:
            return
        try:
            self.sessions.remove_data(account.id)
        except SessionError:
            pass  # config is removed regardless; leftover files can be cleared manually
        self.store.delete(account.id)
        self.refresh()

    def _notify_running(self, account: Account, action: str) -> None:
        self._notify(
            "This account's browser is currently running.\n\n"
            f"Close its window before you {action} the account."
        )

    def _notify(self, message: str) -> None:
        from PySide6.QtWidgets import QMessageBox

        QMessageBox.information(self, "AccountHub", message)

    def _open_settings(self) -> None:
        dialog = SettingsDialog(self, self.settings, self.launcher.find_browser_exe())
        if dialog.exec() == SettingsDialog.DialogCode.Accepted and dialog.saved():
            save_settings(paths.config_dir(), self.settings)

    # ------------------------------------------------------------- lifecycle
    def bring_to_front(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event) -> None:  # noqa: N802
        self._poll_timer.stop()
        self.launcher.shutdown()
        self.store.save()
        super().closeEvent(event)
