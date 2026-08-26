"""Programmatically drawn icons: avatars, the app logo and the .ico asset."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QRect, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPixmap

AVATAR_PALETTE = (
    "#4f8cff", "#7c5cff", "#e0619c", "#38bdf8",
    "#34d399", "#f59e0b", "#f87171", "#22d3ee",
)


def _initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def avatar_pixmap(name: str, size: int = 80) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    digest = hashlib.md5(name.lower().encode("utf-8")).digest()
    color = QColor(AVATAR_PALETTE[digest[0] % len(AVATAR_PALETTE)])
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    painter.drawEllipse(0, 0, size, size)
    painter.setPen(QColor(255, 255, 255, 46))
    painter.drawEllipse(1, 1, size - 2, size - 2)
    font = QFont("Segoe UI")
    font.setPixelSize(max(1, int(size * 0.36)))
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QColor("#ffffff"))
    painter.drawText(QRect(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, _initials(name))
    painter.end()
    return pixmap


def _render_logo(size: int) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    radius = max(2, int(size * 0.22))
    gradient = QLinearGradient(0, 0, 0, size)
    gradient.setColorAt(0.0, QColor("#5b8dff"))
    gradient.setColorAt(1.0, QColor("#7c3aed"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(gradient)
    painter.drawRoundedRect(0, 0, size, size, radius, radius)
    font = QFont("Segoe UI")
    font.setPixelSize(max(6, int(size * 0.58)))
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QColor("#ffffff"))
    painter.drawText(QRect(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, "A")
    painter.end()
    return pixmap


def app_icon() -> QIcon:
    return QIcon(_render_logo(256))


def write_ico(path: Path) -> None:
    """Pack PNG frames into a modern .ico (used for the executable icon)."""
    sizes = (16, 24, 32, 48, 64, 128, 256)
    frames: list[bytes] = []
    for size in sizes:
        pixmap = _render_logo(size)
        buffer = QByteArray()
        stream = QBuffer(buffer)
        stream.open(QBuffer.OpenModeFlag.WriteOnly)
        pixmap.save(stream, "PNG")
        frames.append(bytes(buffer))
    header = struct.pack("<HHH", 0, 1, len(sizes))
    entries = b""
    offset = 6 + 16 * len(sizes)
    for size, frame in zip(sizes, frames):
        entries += struct.pack(
            "<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(frame), offset
        )
        offset += len(frame)
    Path(path).write_bytes(header + entries + b"".join(frames))
