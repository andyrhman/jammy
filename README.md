# Audio Output Switcher

A little Windows tray app: press a hotkey and it flips your default sound
output device (e.g. Speakers ⇆ Headphones), so you never have to alt-tab out
of a fullscreen game to do it through Settings.

## How it works

- **Switching the device** goes through Windows' undocumented
  `IPolicyConfig` COM interface (`policy_config.py`) — the same thing the
  Settings app uses internally. There's no public API for this; it's been
  stable since Windows 7 and is the standard trick third-party switchers use.
- **The hotkey** uses the Win32 `RegisterHotKey` API (`hotkey.py`), not a
  keyboard hook. That means it fires system-wide — including while a
  fullscreen game has focus — and it's much less likely to get blocked or
  flagged by anti-cheat than a hook-based tool would be.
- **Listing devices** uses [`pycaw`](https://github.com/AndreMiras/pycaw),
  which wraps the normal, documented Core Audio API.

## Setup - the easy way (recommended)

1. Make sure Python 3.10+ is installed (get it from https://python.org if
   not — tick **"Add python.exe to PATH"** during setup). This is the only
   thing you need to do by hand.
2. Double-click **`build.bat`** in this folder. It creates a throwaway
   virtual environment (`.buildenv`), installs everything into *that*
   (not your main Python / site-packages), builds `AudioSwitcher.exe`,
   then deletes the virtual environment — so nothing lingers on your C:
   drive except the finished .exe. No typing, no manually running
   `python`/`pip` commands. Takes a minute or two the first time.
3. Double-click the resulting **`AudioSwitcher.exe`**. That's the app —
   keep it, move it, pin it, whatever. It writes its own `config.json`
   next to itself.

From here on you never need Python or a terminal again — just the .exe.

## Setup - manual (if you'd rather run it via Python instead of building an .exe)

1. Install Python 3.10+ on Windows (if you don't have it already).
2. Open a terminal in this folder and install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run it:
   ```
   python main.py
   ```
4. In the window that opens:
   - Check the 2+ devices you want to cycle between (e.g. Speakers +
     Headphones).
   - Click **Change hotkey** and press the combo you want (needs at least
     one modifier — Ctrl/Alt/Shift/Win — plus a key, e.g. `Ctrl+Alt+O`).
   - Pick a **Title bar** look — Light, Dark, or Match system.
   - Optionally turn on **Start with Windows** — it'll launch straight to
     the tray from then on, no window popping up at boot.
5. Click **Minimize to tray** (or just close the window — it minimizes to
   tray by default). The tray icon stays running; right-click it for
   Show / Switch now / Exit.

Now, while gaming, just hit your hotkey and it'll flip to the next checked
device and (optionally) pop a small notification telling you what it
switched to.

## Notes on the newer bits

- **Start with Windows** always opens straight to the tray (passes
  `--minimized` on launch) — no window flash at boot.
- **Title bar theme** uses the same undocumented DWM attribute Windows
  itself uses for dark title bars. "Match system" reads your current
  Settings > Personalization > Colors mode; it's set once when you pick
  it, not live-watched, so if you flip your system theme afterward, just
  re-click "Match system" to re-sync. Needs Windows 10 1809+ or Windows 11
  — on anything older it just quietly keeps the default title bar.
- The app icon (window, taskbar, and tray) comes from `speaker.ico` next
  to `main.py`. Swap that file for a different `.ico` any time you like
  and rebuild.

## Troubleshooting

- **"Couldn't register hotkey... already in use"** — pick a different combo;
  something else (another app, or Windows itself) already owns that one.
- **Hotkey doesn't fire while a specific game has focus** — try running the
  app (or the packaged .exe) as Administrator. If the game itself runs
  elevated, your hotkey listener generally needs to match that to receive
  input-related messages.
- **"Couldn't list audio devices" / device list is empty** — click "Refresh
  device list"; if it persists, your installed `pycaw` version may expose a
  slightly different API than expected — let me know the exact error text
  and I can patch it.
- **Switching silently does nothing** — same as above, the `IPolicyConfig`
  interface is undocumented, so if Microsoft ever changes its internal
  layout this would need a small update. It's been solid for years, but
  flagging it here since I can't test this on an actual Windows machine
  myself — if it errors, send me the message and I'll fix it fast.
- Windows Defender/antivirus may flag a freshly-built PyInstaller `.exe` as
  unrecognized (common for unsigned indie tools, not specific to this
  script) — add an exclusion or just run via `python main.py` instead.

## Notes

- I built and reviewed this carefully, but I don't have a Windows box to
  actually run it on here — so treat this first run as a test pass. If
  anything throws an error, paste it back to me and I'll fix it.
