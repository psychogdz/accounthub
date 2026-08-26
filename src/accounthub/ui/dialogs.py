"""Application dialogs: add/rename account, confirmations, settings, errors."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from ..core.settings import AppSettings, normalize_url

_NAME_LIMIT = 60


class _NameDialog(QDialog):
    """Shared implementation for Add / Rename (both collect an account name)."""

    def __init__(self, parent, title: str, field_label: str, initial: str,
                 confirm_label: str) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setFixedWidth(430)
        self.setObjectName("FormDialog")

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(14)

        heading = QLabel(title)
        heading.setObjectName("DialogTitle")
        root.addWidget(heading)

        field = QLabel(field_label)
        field.setObjectName("FieldLabel")
        root.addWidget(field)

        self.edit = QLineEdit(initial)
        self.edit.selectAll()
        self.edit.setMaxLength(_NAME_LIMIT)
        root.addWidget(self.edit)

        hint = QLabel(self._hint_text())
        hint.setObjectName("DialogBody")
        hint.setWordWrap(True)
        root.addWidget(hint)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.setProperty("cls", "secondary")
        cancel.clicked.connect(self.reject)
        confirm = QPushButton(confirm_label)
        confirm.setProperty("cls", "primary")
        confirm.setDefault(True)
        confirm.clicked.connect(self._confirm)
        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        root.addLayout(buttons)

        self._confirm_button = confirm
        self._hint = hint
        self.edit.textChanged.connect(self._validate)
        self.edit.returnPressed.connect(self._confirm)

    def _hint_text(self) -> str:
        return ""

    def _confirm(self) -> None:
        if self.name().strip():
            self.accept()

    def _validate(self) -> None:
        ok = bool(self.edit.text().strip())
        self._confirm_button.setEnabled(ok)
        self.edit.setProperty("error", "false" if ok else "true")
        self.edit.style().unpolish(self.edit)
        self.edit.style().polish(self.edit)

    def name(self) -> str:
        return self.edit.text().strip()


class AddAccountDialog(_NameDialog):
    def __init__(self, parent, suggested: str) -> None:
        super().__init__(parent, "Add New Account", "Account Name", suggested, "Create")

    def _hint_text(self) -> str:
        return "A new isolated browser session will be created."


class RenameAccountDialog(_NameDialog):
    def __init__(self, parent, current: str) -> None:
        super().__init__(parent, "Rename Account", "Account Name", current, "Rename")

    def _hint_text(self) -> str:
        return "The account's session data is not affected."


class ConfirmDialog(QDialog):
    def __init__(self, parent, title: str, body: str, confirm_label: str,
                 danger: bool = False) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setFixedWidth(430)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(12)
        glyph = QLabel("\u26a0")
        glyph.setObjectName("ErrorGlyph")
        glyph.setFixedWidth(34)
        heading = QLabel(title)
        heading.setObjectName("DialogTitle")
        heading.setWordWrap(True)
        header.addWidget(glyph, 0, Qt.AlignmentFlag.AlignTop)
        header.addWidget(heading, 1)
        root.addLayout(header)

        body_label = QLabel(body)
        body_label.setObjectName("DialogBody")
        body_label.setWordWrap(True)
        root.addWidget(body_label)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.setProperty("cls", "secondary")
        cancel.clicked.connect(self.reject)
        confirm = QPushButton(confirm_label)
        confirm.setProperty("cls", "danger" if danger else "primary")
        confirm.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        root.addLayout(buttons)


class ErrorDialog(QDialog):
    """Launch-failure dialog: Retry (accepted) or Close (rejected)."""

    def __init__(self, parent, message: str) -> None:
        super().__init__(parent)
        self.setWindowTitle("Unable to Open Account")
        self.setModal(True)
        self.setFixedWidth(440)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(12)
        glyph = QLabel("\u26a0")
        glyph.setObjectName("ErrorGlyph")
        glyph.setFixedWidth(34)
        text = QLabel(message)
        text.setObjectName("DialogBody")
        text.setWordWrap(True)
        header.addWidget(glyph, 0, Qt.AlignmentFlag.AlignTop)
        header.addWidget(text, 1)
        root.addLayout(header)

        details = QLabel("Technical details were written to the log file.")
        details.setObjectName("MutedLabel")
        root.addWidget(details)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        close = QPushButton("Close")
        close.setProperty("cls", "secondary")
        close.clicked.connect(self.reject)
        retry = QPushButton("Retry")
        retry.setProperty("cls", "primary")
        retry.setDefault(True)
        retry.clicked.connect(self.accept)
        buttons.addWidget(close)
        buttons.addWidget(retry)
        root.addLayout(buttons)


class SettingsDialog(QDialog):
    def __init__(self, parent, settings: AppSettings, browser_exe) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setModal(True)
        self.setFixedWidth(480)
        self._settings = settings
        self._saved = False

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(10)

        heading = QLabel("Settings")
        heading.setObjectName("DialogTitle")
        root.addWidget(heading)
        root.addSpacing(4)

        root.addWidget(self._group("Browser", [
            ("Browser Engine", "Bundled Chromium", None),
            ("Browser Location", "Application Folder", None),
            ("Browser Status",
             "Found" if browser_exe else "Not found \u2014 copy the browser folder next to the app",
             "ok" if browser_exe else "warn"),
            ("Start Page URL", None, "edit"),
        ]))

        root.addWidget(self._group("Sessions", [
            ("Storage Mode", "Portable (application folder)", None),
            ("Auto Save", "Enabled", None),
        ]))

        root.addWidget(self._group("Appearance", [
            ("Theme", "Dark", None),
        ]))

        self._url_edit = self.findChild(QLineEdit, "StartPageUrlEdit")

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        close_button = QPushButton("Close")
        close_button.setProperty("cls", "secondary")
        close_button.clicked.connect(self.reject)
        save_button = QPushButton("Save")
        save_button.setProperty("cls", "primary")
        save_button.clicked.connect(self._save)
        buttons.addWidget(close_button)
        buttons.addWidget(save_button)
        root.addLayout(buttons)

    def _group(self, title: str, rows) -> QFrame:
        frame = QFrame()
        frame.setObjectName("SettingsGroup")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        label = QLabel(title.upper())
        label.setObjectName("SectionLabel")
        layout.addWidget(label)
        for row_label, value, kind in rows:
            row = QHBoxLayout()
            name = QLabel(row_label)
            name.setObjectName("FieldLabel")
            row.addWidget(name, 1)
            if kind == "edit":
                edit = QLineEdit(self._settings.start_url)
                edit.setObjectName("StartPageUrlEdit")
                edit.setMinimumWidth(220)
                row.addWidget(edit, 2)
            else:
                value_label = QLabel(value)
                value_label.setObjectName("FieldValue")
                if kind == "warn":
                    value_label.setObjectName("MutedLabel")
                value_label.setWordWrap(True)
                row.addWidget(value_label, 2)
            layout.addLayout(row)
        return frame

    def _save(self) -> None:
        url = normalize_url(self._url_edit.text() if self._url_edit else "")
        if url is None:
            self._url_edit.setProperty("error", "true")
            self._url_edit.style().unpolish(self._url_edit)
            self._url_edit.style().polish(self._url_edit)
            return
        self._settings.start_url = url
        self._saved = True
        self.accept()

    def saved(self) -> bool:
        return self._saved
