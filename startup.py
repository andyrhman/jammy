"""Adds/removes a HKCU Run key entry so the app can start with Windows."""
import sys
import winreg
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "AudioOutputSwitcher"


def _startup_command() -> str:
    if getattr(sys, "frozen", False):  # packaged .exe
        return f'"{sys.executable}" --minimized'
    script = Path(__file__).resolve().parent / "main.py"
    return f'"{sys.executable}" "{script}" --minimized'


def set_start_with_windows(enabled: bool):
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE)
    try:
        if enabled:
            winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, _startup_command())
        else:
            try:
                winreg.DeleteValue(key, APP_REG_NAME)
            except FileNotFoundError:
                pass
    finally:
        winreg.CloseKey(key)
