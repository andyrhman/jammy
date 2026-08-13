import sys
import tkinter as tk

from app import AudioSwitcherApp
from tray import TrayIcon
from resources import resource_path

ICON_PATH = resource_path("speaker.ico")


def main():
    start_minimized = "--minimized" in sys.argv or "--tray" in sys.argv

    root = tk.Tk()
    if start_minimized:
        root.withdraw()  # hide before anything paints - no flash on boot
    try:
        root.iconbitmap(default=str(ICON_PATH))
    except Exception:
        pass  # icon is cosmetic - don't let a missing/bad file crash startup

    app = AudioSwitcherApp(root)

    tray = TrayIcon(
        on_show=lambda: root.after(0, app.show_window),
        on_switch_now=lambda: root.after(0, app.switch_now),
        on_exit=lambda: root.after(0, app.quit_app),
        icon_path=ICON_PATH,
    )
    app.tray_icon = tray
    tray.run_detached()

    root.mainloop()


if __name__ == "__main__":
    main()
