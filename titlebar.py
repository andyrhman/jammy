"""
Recolors the native Windows title bar (the OS-drawn chrome with the
minimize/maximize/close buttons) via the undocumented
DWMWA_USE_IMMERSIVE_DARK_MODE attribute - Windows 10 1809+ and Windows 11.
This is separate from Tk's own widget theme (theme.py); that only styles
the content area, not the chrome.
"""
import ctypes
from ctypes import wintypes
import winreg

import win32con
import win32gui

_DWMWA_USE_IMMERSIVE_DARK_MODE_NEW = 20  # Windows 10 20H1+ / Windows 11
_DWMWA_USE_IMMERSIVE_DARK_MODE_OLD = 19  # Windows 10 1809 - 1909


def system_uses_dark_mode() -> bool:
    """Reads the same registry value behind Settings > Personalization >
    Colors > 'Choose your default app mode'."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        )
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        winreg.CloseKey(key)
        return value == 0
    except Exception:
        return False  # assume light if we can't read it


def _set_dark(hwnd: int, dark: bool) -> bool:
    value = ctypes.c_int(1 if dark else 0)
    for attribute in (_DWMWA_USE_IMMERSIVE_DARK_MODE_NEW, _DWMWA_USE_IMMERSIVE_DARK_MODE_OLD):
        try:
            result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd), attribute, ctypes.byref(value), ctypes.sizeof(value)
            )
            if result == 0:
                # Nudge the window manager to actually repaint the frame now.
                win32gui.SetWindowPos(
                    hwnd, 0, 0, 0, 0, 0,
                    win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOZORDER | win32con.SWP_FRAMECHANGED,
                )
                return True
        except Exception:
            continue
    return False


def apply_titlebar_theme(root, mode: str):
    """mode: 'dark', 'light', or 'system'. Safe to call repeatedly (e.g. each
    time the user changes the setting)."""
    dark = system_uses_dark_mode() if mode == "system" else (mode == "dark")
    try:
        root.update_idletasks()
        hwnd = win32gui.GetParent(root.winfo_id()) or root.winfo_id()
        _set_dark(hwnd, dark)
    except Exception:
        pass  # unsupported Windows version, etc. - just keep the default titlebar
