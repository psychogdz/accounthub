"""AccountCard: one dashboard card. The whole card is clickable."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from ..core.models import Account
from ..core.sessions import SessionManager
from ..utils.timefmt import relative_time
from .icons import avatar_pixmap

STATUS_TEXT = {"running": "Running", "ready": "Session Ready", "new": "New Session"}


class AccountCard(QFrame):
    openRequested = Signal(str)            # account id
    menuRequested = Signal(str, QPoint)    # account id, global menu position

    def __init__(self, account: Account, sessions: SessionManager, parent=None) -> None:
        super().__init__(parent)
        self._sessions = sessions
        self._account = account
        self.setObjectName("AccountCard")
        self.setFixedSize(QSize(238, 172))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 14, 14)
        root.setSpacing(0)

        top = QHBoxLayout()
        top.setSpacing(12)
        self._avatar = QLabel()
        self._avatar.setFixedSize(42, 42)
        top.addWidget(self._avatar, 0, Qt.AlignmentFlag.AlignTop)

        title_column = QVBoxLayout()
        title_column.setSpacing(2)
        self._name = QLabel()
        self._name.setObjectName("CardName")
        self._last_used = QLabel()
        self._last_used.setObjectName("CardLastUsed")
        title_column.addWidget(self._name)
        title_column.addWidget(self._last_used)
        top.addLayout(title_column, 1)

        self._menu_button = QPushButton("\u22ee")  # vertical ellipsis
        self._menu_button.setObjectName("CardMenuButton")
        self._menu_button.setFixedSize(32, 30)
        self._menu_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._menu_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._menu_button.setToolTip("Account options")
        self._menu_button.clicked.connect(self._emit_menu)
        top.addWidget(self._menu_button, 0, Qt.AlignmentFlag.AlignTop)
        root.addLayout(top)

        root.addStretch(1)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self._dot = QLabel()
        self._dot.setFixedSize(8, 8)
        self._status = QLabel()
        self._status.setObjectName("CardStatus")
        status_row.addWidget(self._dot)
        status_row.addWidget(self._status)
        status_row.addStretch(1)
        root.addLayout(status_row)

        root.addSpacing(10)
        open_row = QHBoxLayout()
        open_row.addStretch(1)
        open_button = QPushButton("Open")
        open_button.setProperty("cls", "openpill")
        open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        open_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        open_button.clicked.connect(lambda: self.openRequested.emit(self._account.id))
        open_row.addWidget(open_button)
        open_row.addStretch(1)
        root.addLayout(open_row)

        self.set_account(account)

    def account(self) -> Account:
        return self._account

    def set_account(self, account: Account) -> None:
        self._account = account
        self._render()

    def refresh_state(self) -> None:
        self._render()

    def _render(self) -> None:
        metrics = self._name.fontMetrics()
        self._name.setText(
            metrics.elidedText(self._account.name, Qt.TextElideMode.ElideRight, 132)
        )
        self._avatar.setPixmap(avatar_pixmap(self._account.name, 42))
        self._last_used.setText(
            "Last used: " + relative_time(self._account.last_used)
        )
        status = self._sessions.status(self._account.id)
        self._dot.setObjectName(f"Dot{status}")
        self._dot.style().unpolish(self._dot)
        self._dot.style().polish(self._dot)
        self._status.setText(STATUS_TEXT[status])

    def _emit_menu(self) -> None:
        button = self._menu_button
        self.menuRequested.emit(
            self._account.id, button.mapToGlobal(QPoint(button.width(), 0))
        )

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.openRequested.emit(self._account.id)
        elif event.button() == Qt.MouseButton.RightButton:
            self.menuRequested.emit(self._account.id, event.globalPosition().toPoint())
        else:
            super().mousePressEvent(event)
