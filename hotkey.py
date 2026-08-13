"""
Two different mechanisms are used on purpose:

- capture_hotkey_async() uses the `keyboard` library so the user can just
  press a combo once while configuring the app - easy UX.

- GlobalHotkey uses the native Win32 RegisterHotKey API for actually
  listening at runtime. RegisterHotKey is a lightweight OS-level
  registration (the same mechanism many global-shortcut utilities use) and
  fires while any other window - including a fullscreen game - has focus.
  It does not install a keyboard hook, so it's much less likely to be
  blocked or flagged by anti-cheat than a hook-based approach.
"""
import threading

import win32gui
import win32con
import win32api
import keyboard

HOTKEY_ID = 1
WM_HOTKEY = 0x0312
MOD_NOREPEAT = getattr(win32con, "MOD_NOREPEAT", 0x4000)

MODIFIER_MAP = {
    "ctrl": win32con.MOD_CONTROL,
    "alt": win32con.MOD_ALT,
    "shift": win32con.MOD_SHIFT,
    "windows": win32con.MOD_WIN,
}

_VK_MAP = {chr(c): 0x41 + (c - ord("a")) for c in range(ord("a"), ord("z") + 1)}
_VK_MAP.update({str(d): 0x30 + d for d in range(10)})
_VK_MAP.update({f"f{n}": 0x70 + (n - 1) for n in range(1, 13)})
_VK_MAP.update({
    "space": 0x20, "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "insert": 0x2D, "delete": 0x2E, "home": 0x24, "end": 0x23,
    "page up": 0x21, "page down": 0x22, "print screen": 0x2C,
    "scroll lock": 0x91, "pause": 0x13, "caps lock": 0x14,
    "-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, ";": 0xBA, "'": 0xDE,
    ",": 0xBC, ".": 0xBE, "/": 0xBF, "`": 0xC0, "\\": 0xDC,
})


def combo_to_hotkey(combo: str):
    """Turns a 'ctrl+alt+o' style string (as returned by keyboard.read_hotkey)
    into (modifiers_bitmask, vk_code, display_string). Raises ValueError if
    the combo can't be mapped to a Win32 hotkey."""
    parts = [p.strip().lower() for p in combo.split("+") if p.strip()]
    if not parts:
        raise ValueError("Empty hotkey")

    modifiers = 0
    key_part = None
    for part in parts:
        if part in MODIFIER_MAP:
            modifiers |= MODIFIER_MAP[part]
        else:
            key_part = part

    if key_part is None or key_part not in _VK_MAP:
        raise ValueError(f"Unsupported key: '{key_part}'. Try a letter, number, or F-key.")
    if modifiers == 0:
        raise ValueError("Include at least one modifier (Ctrl/Alt/Shift/Win) to avoid clashing with normal typing.")

    vk = _VK_MAP[key_part]
    display_parts = ["Win" if p == "windows" else p.capitalize() for p in parts if p in MODIFIER_MAP]
    display_parts.append(key_part.upper())
    return modifiers, vk, "+".join(display_parts)


def capture_hotkey_async(on_captured, on_error=None):
    """Blocks in a background thread until the user presses a key combo, then
    calls on_captured(combo_string) - or on_error(exception) on failure. The
    caller must marshal the callback back onto the GUI thread itself."""
    def _worker():
        try:
            combo = keyboard.read_hotkey(suppress=False)
            on_captured(combo)
        except Exception as e:
            if on_error:
                on_error(e)
    threading.Thread(target=_worker, daemon=True).start()


class GlobalHotkey:
    """Registers a single system-wide hotkey via RegisterHotKey, running a
    tiny hidden window + message loop on its own background thread."""

    def __init__(self, callback):
        self._callback = callback
        self._thread = None
        self._hwnd = None
        self._modifiers = 0
        self._vk = 0
        self.last_error = None

    def start(self, modifiers: int, vk: int):
        """(Re)registers the hotkey. Returns None on success, or the
        exception raised during registration."""
        self.stop()
        self._modifiers = modifiers
        self._vk = vk
        self.last_error = None
        ready = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(ready,), daemon=True)
        self._thread.start()
        ready.wait(timeout=2)
        return self.last_error

    def _run(self, ready):
        wc = win32gui.WNDCLASS()
        wc.lpfnWndProc = self._wnd_proc
        wc.lpszClassName = "AudioSwitcherHotkeyWnd"
        wc.hInstance = win32api.GetModuleHandle(None)
        try:
            class_atom = win32gui.RegisterClass(wc)
        except Exception:
            class_atom = wc.lpszClassName

        self._hwnd = win32gui.CreateWindow(
            class_atom, "AudioSwitcherHotkeyWnd", 0,
            0, 0, 0, 0, 0, 0, wc.hInstance, None,
        )

        try:
            win32gui.RegisterHotKey(self._hwnd, HOTKEY_ID, self._modifiers | MOD_NOREPEAT, self._vk)
        except Exception as e:
            self.last_error = e

        ready.set()
        win32gui.PumpMessages()

    def _wnd_proc(self, hwnd, msg, wparam, lparam):
        if msg == WM_HOTKEY and wparam == HOTKEY_ID:
            try:
                self._callback()
            except Exception:
                pass
            return 0
        elif msg == win32con.WM_CLOSE:
            win32gui.DestroyWindow(hwnd)
            return 0
        elif msg == win32con.WM_DESTROY:
            win32gui.PostQuitMessage(0)
            return 0
        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

    def stop(self):
        if self._hwnd:
            try:
                win32gui.UnregisterHotKey(self._hwnd, HOTKEY_ID)
            except Exception:
                pass
            try:
                win32gui.PostMessage(self._hwnd, win32con.WM_CLOSE, 0, 0)
            except Exception:
                pass
        self._hwnd = None
        self._thread = None
