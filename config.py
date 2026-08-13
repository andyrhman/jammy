"""Load/save settings for Audio Output Switcher (config.json next to the app)."""
import json
import sys
from pathlib import Path

DEFAULT_CONFIG = {
    "hotkey": {"combo": "ctrl+alt+o"},
    "devices": [],              # [{"id": ..., "name": ...}, ...] in cycle order
    "notifications": True,
    "minimize_to_tray": True,
    "start_with_windows": False,
    "titlebar_theme": "system",  # "light", "dark", or "system"
}


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):        # running as a PyInstaller .exe
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


CONFIG_PATH = _base_dir() / "config.json"


def load() -> dict:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = json.loads(json.dumps(DEFAULT_CONFIG))  # deep copy
            merged.update(data)
            return merged
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_CONFIG))


def save(settings: dict) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
