"""Dark theme: fonts and the global stylesheet."""

from __future__ import annotations

BG = "#0e1015"
SURFACE = "#14171f"
SURFACE_HOVER = "#171b26"
BORDER = "#232836"
BORDER_HOVER = "#3d6fe0"
TEXT = "#e6e9f2"
MUTED = "#8a93a8"
ACCENT = "#3d6fe0"
ACCENT_HOVER = "#5580e8"
DANGER = "#c73840"

STYLESHEET = """
* { outline: none; }

QMainWindow, QDialog {
    background: #0e1015;
}

/* ---------- header ---------- */
#Header {
    background: #10131a;
    border-bottom: 1px solid #1e2330;
}
#BrandTitle {
    color: #e6e9f2;
    font-size: 17px;
    font-weight: 700;
}
#BrandSub {
    color: #8a93a8;
    font-size: 11px;
}
#SearchWrap {
    background: #141824;
    border: 1px solid #262b38;
    border-radius: 10px;
}
#SearchWrap:hover { border: 1px solid #303748; }
#SearchIcon {
    color: #8a93a8;
    background: transparent;
    border: none;
    font-size: 13px;
}
#SearchInner {
    background: transparent;
    border: none;
    color: #e6e9f2;
    font-size: 12.5px;
    padding: 0px;
    selection-background-color: #3d6fe0;
}

/* ---------- buttons ---------- */
QPushButton {
    background: transparent;
    border: none;
    color: #cfd5e4;
    padding: 6px 10px;
    border-radius: 8px;
    font-size: 12.5px;
}
QPushButton:hover { color: #e6e9f2; }
QPushButton[cls="primary"] {
    background: #3d6fe0;
    color: #ffffff;
    font-weight: 600;
    padding: 8px 16px;
    border-radius: 9px;
}
QPushButton[cls="primary"]:hover { background: #5580e8; }
QPushButton[cls="primary"]:pressed { background: #2f5cc4; }
QPushButton[cls="primary"]:disabled { background: #262b38; color: #5a6273; }
QPushButton[cls="secondary"] {
    background: transparent;
    border: 1px solid #2c3242;
    color: #cfd5e4;
    padding: 8px 16px;
    border-radius: 9px;
}
QPushButton[cls="secondary"]:hover { background: #1a1e2a; border: 1px solid #3a4154; }
QPushButton[cls="secondary"]:disabled { color: #5a6273; border: 1px solid #232836; }
QPushButton[cls="danger"] {
    background: #b32d33;
    color: #ffffff;
    font-weight: 600;
    padding: 8px 16px;
    border-radius: 9px;
}
QPushButton[cls="danger"]:hover { background: #c73840; }
QPushButton[cls="danger"]:pressed { background: #9b252b; }
QPushButton[cls="ghost"] {
    background: transparent;
    color: #8a93a8;
    border-radius: 9px;
    padding: 6px;
    font-size: 15px;
}
QPushButton[cls="ghost"]:hover { background: #1a1e2a; color: #dfe4f0; }
QPushButton[cls="openpill"] {
    background: #1a2130;
    border: 1px solid #2b3448;
    color: #9fc0ff;
    font-weight: 600;
    padding: 6px 22px;
    border-radius: 9px;
    font-size: 12px;
}
QPushButton[cls="openpill"]:hover { background: #1f2a44; border: 1px solid #3d6fe0; color: #c3d8ff; }

/* ---------- account cards ---------- */
#AccountCard {
    background: #14171f;
    border: 1px solid #232836;
    border-radius: 14px;
}
#AccountCard:hover {
    background: #171b26;
    border: 1px solid #3d6fe0;
}
#CardName {
    color: #e6e9f2;
    font-size: 13px;
    font-weight: 600;
    background: transparent;
    border: none;
}
#CardLastUsed {
    color: #7d8699;
    font-size: 10.5px;
    background: transparent;
    border: none;
}
#CardStatus {
    color: #aab3c5;
    font-size: 11.5px;
    background: transparent;
    border: none;
}
#CardMenuButton {
    background: transparent;
    color: #6a7386;
    border-radius: 7px;
    padding: 2px 8px;
    font-size: 15px;
    font-weight: 700;
}
#CardMenuButton:hover { background: #222836; color: #dfe4f0; }

QLabel#Dotrunning  { background: #30c85e; border-radius: 4px; }
QLabel#Dotready    { background: #4f8cff; border-radius: 4px; }
QLabel#Dotnew      { background: #5a6273; border-radius: 4px; }

/* ---------- recent chips ---------- */
#RecentChip {
    background: #161a24;
    border: 1px solid #242a38;
    border-radius: 18px;
}
#RecentChip:hover { border: 1px solid #3d6fe0; background: #181d2b; }
#ChipName { color: #dfe4f0; font-size: 12px; font-weight: 600; background: transparent; border: none; }
#ChipTime { color: #7d8699; font-size: 11px; background: transparent; border: none; }

/* ---------- misc widgets ---------- */
#SectionLabel {
    color: #8a93a8;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    background: transparent;
    border: none;
}
#MutedLabel { color: #7d8699; font-size: 12px; background: transparent; border: none; }
#DialogTitle { color: #e6e9f2; font-size: 15px; font-weight: 700; }
#DialogBody  { color: #aab3c5; font-size: 12.5px; }
#FieldLabel  { color: #8a93a8; font-size: 11.5px; font-weight: 600; }
#FieldValue  { color: #dfe4f0; font-size: 12.5px; }
#ErrorGlyph  { color: #f0a449; font-size: 26px; background: transparent; border: none; }

QLineEdit {
    background: #141824;
    border: 1px solid #262b38;
    border-radius: 9px;
    padding: 8px 12px;
    color: #e6e9f2;
    font-size: 12.5px;
    selection-background-color: #3d6fe0;
}
QLineEdit:focus { border: 1px solid #3d6fe0; }
QLineEdit[error="true"] { border: 1px solid #c73840; }
QLineEdit::placeholder { color: #5a6273; }

QComboBox {
    background: #141824;
    border: 1px solid #262b38;
    border-radius: 9px;
    padding: 7px 12px;
    color: #e6e9f2;
}
QComboBox:disabled { color: #8a93a8; }

QMenu {
    background: #1a1e29;
    border: 1px solid #2a3040;
    border-radius: 10px;
    padding: 6px;
}
QMenu::item {
    padding: 8px 26px 8px 14px;
    border-radius: 6px;
    color: #d6dbe8;
    font-size: 12.5px;
}
QMenu::item:selected { background: #262d44; color: #ffffff; }
QMenu::item:disabled { color: #5a6273; }
QMenu::separator { height: 1px; background: #2a3040; margin: 5px 8px; }

QToolTip {
    background: #1c202b;
    color: #dfe4f0;
    border: 1px solid #333a4d;
    padding: 6px 8px;
    border-radius: 6px;
}

QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #262c3a;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover { background: #39415a; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #262c3a;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover { background: #39415a; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }

QMessageBox { background: #13161e; }
QLabel { background: transparent; border: none; color: #dfe4f0; }
"""


def apply_theme(app) -> None:
    from PySide6.QtGui import QFont

    font = QFont("Segoe UI", 10)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)
    app.setStyleSheet(STYLESHEET)
