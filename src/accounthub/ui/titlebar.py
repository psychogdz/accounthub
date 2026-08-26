"""Native dark title bar on Windows 10/11 via the DWM attribute."""

from __future__ import annotations


def apply_dark_titlebar(widget) -> None:
    try:
        import ctypes

        hwnd = int(widget.winId())
        for attribute in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE
            value = ctypes.c_int(1)
            result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
            )
            if result == 0:
                break
    except Exception:
        pass  # cosmetic only; never fail the app over the title bar
