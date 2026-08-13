"""System tray icon: Show / Switch Now / Exit, plus balloon notifications."""
import threading
from pathlib import Path

from PIL import Image, ImageDraw
import pystray


def _make_fallback_icon_image():
    """Used only if speaker.ico can't be found/loaded for some reason."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((4, 4, size - 4, size - 4), fill=(91, 141, 239, 255))
    draw.polygon([(20, 24), (28, 24), (40, 14), (40, 50), (28, 40), (20, 40)], fill=(255, 255, 255, 255))
    draw.arc((34, 18, 50, 46), start=300, end=60, fill=(255, 255, 255, 255), width=3)
    return img


def _load_icon_image(icon_path):
    if icon_path:
        try:
            img = Image.open(Path(icon_path))
            img.load()
            return img
        except Exception:
            pass
    return _make_fallback_icon_image()


class TrayIcon:
    def __init__(self, on_show, on_switch_now, on_exit, icon_path=None):
        self.icon = pystray.Icon(
            "AudioSwitcher",
            _load_icon_image(icon_path),
            "Audio Output Switcher",
            menu=pystray.Menu(
                pystray.MenuItem("Show", lambda: on_show(), default=True),
                pystray.MenuItem("Switch now", lambda: on_switch_now()),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Exit", lambda: on_exit()),
            ),
        )
        self._thread = None

    def set_tooltip(self, text: str):
        try:
            self.icon.title = text[:127]
        except Exception:
            pass

    def notify(self, message: str, title: str = "Audio Output Switcher"):
        try:
            self.icon.notify(message, title)
        except Exception:
            pass  # notifications aren't critical - fail silently

    def run_detached(self):
        self._thread = threading.Thread(target=self.icon.run, daemon=True)
        self._thread.start()

    def stop(self):
        try:
            self.icon.stop()
        except Exception:
            pass
