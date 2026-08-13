"""Resolves bundled resource paths, whether running from source or packaged
as a PyInstaller onefile .exe (where data files get extracted to a temp
folder referenced by sys._MEIPASS)."""
import sys
from pathlib import Path


def resource_path(relative: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent
    return base / relative
