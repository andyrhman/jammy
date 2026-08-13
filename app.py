import queue
import tkinter as tk
from tkinter import ttk, messagebox

import audio
import config as cfg
import startup
import theme
import titlebar
from hotkey import GlobalHotkey, capture_hotkey_async, combo_to_hotkey


class AudioSwitcherApp:
    def __init__(self, root):
        self.root = root
        self.tray_icon = None  # set from main.py once the tray icon exists
        self.settings = cfg.load()
        self.devices = []
        self.device_vars = {}
        self._queue = queue.Queue()
        self._last_switched_id = None  # what WE last set as default, tracked internally

        self.root.title("Audio Output Switcher")
        self.root.geometry("440x580")
        self.root.minsize(400, 520)
        theme.apply(self.root)

        self.global_hotkey = GlobalHotkey(self._on_hotkey_pressed)

        self._build_ui()
        self.refresh_devices()
        self._apply_hotkey_from_settings()
        titlebar.apply_titlebar_theme(self.root, self.titlebar_var.get())

        if self.settings.get("start_with_windows"):
            # Re-write the startup command in case it changed (e.g. picked
            # up the --minimized flag) since it was first enabled.
            try:
                startup.set_start_with_windows(True)
            except Exception:
                pass

        self.root.protocol("WM_DELETE_WINDOW", self._on_close_button)
        self.root.after(100, self._poll_queue)

    # ---------------------------------------------------------- UI layout --
    def _build_ui(self):
        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=16, pady=(16, 8))
        ttk.Label(header, text="Audio Output Switcher", style="Header.TLabel").pack(anchor="w")
        self.current_device_label = ttk.Label(header, text="Current: —", style="Muted.TLabel")
        self.current_device_label.pack(anchor="w", pady=(2, 0))

        dev_frame = ttk.LabelFrame(self.root, text="Devices to cycle through")
        dev_frame.pack(fill="both", expand=True, padx=16, pady=8)
        self.dev_list_frame = ttk.Frame(dev_frame)
        self.dev_list_frame.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(dev_frame, text="Refresh device list", command=self.refresh_devices).pack(
            anchor="e", padx=8, pady=(0, 8)
        )

        hk_frame = ttk.LabelFrame(self.root, text="Hotkey")
        hk_frame.pack(fill="x", padx=16, pady=8)
        hk_inner = ttk.Frame(hk_frame)
        hk_inner.pack(fill="x", padx=8, pady=8)
        self.hotkey_label = ttk.Label(hk_inner, text="—", style="TLabel")
        self.hotkey_label.pack(side="left")
        ttk.Button(hk_inner, text="Change hotkey", command=self._start_hotkey_capture).pack(side="right")

        opt_frame = ttk.LabelFrame(self.root, text="Options")
        opt_frame.pack(fill="x", padx=16, pady=8)
        self.notif_var = tk.BooleanVar(value=self.settings.get("notifications", True))
        ttk.Checkbutton(opt_frame, text="Show a notification when switching",
                         variable=self.notif_var, command=self._save_settings).pack(anchor="w", padx=8, pady=4)
        self.tray_var = tk.BooleanVar(value=self.settings.get("minimize_to_tray", True))
        ttk.Checkbutton(opt_frame, text="Minimize to tray when closed",
                         variable=self.tray_var, command=self._save_settings).pack(anchor="w", padx=8, pady=4)
        self.startup_var = tk.BooleanVar(value=self.settings.get("start_with_windows", False))
        ttk.Checkbutton(opt_frame, text="Start with Windows (opens minimized to tray)",
                         variable=self.startup_var, command=self._toggle_startup).pack(anchor="w", padx=8, pady=4)

        tb_frame = ttk.LabelFrame(self.root, text="Title bar")
        tb_frame.pack(fill="x", padx=16, pady=8)
        tb_inner = ttk.Frame(tb_frame)
        tb_inner.pack(fill="x", padx=8, pady=8)
        self.titlebar_var = tk.StringVar(value=self.settings.get("titlebar_theme", "system"))
        for label, value in (("Light", "light"), ("Dark", "dark"), ("Match system", "system")):
            ttk.Radiobutton(tb_inner, text=label, variable=self.titlebar_var, value=value,
                             command=self._on_titlebar_changed).pack(side="left", padx=(0, 14))

        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="x", padx=16, pady=(8, 16))
        ttk.Button(btn_frame, text="Switch now", command=self.switch_now).pack(side="left")
        ttk.Button(btn_frame, text="Minimize to tray", style="Accent.TButton",
                   command=self.hide_to_tray).pack(side="right")

    def _rebuild_device_checkboxes(self):
        for child in self.dev_list_frame.winfo_children():
            child.destroy()
        self.device_vars = {}
        saved_ids = {d["id"] for d in self.settings.get("devices", [])}
        if not self.devices:
            ttk.Label(self.dev_list_frame, text="No output devices found.", style="Muted.TLabel").pack(anchor="w")
            return
        for dev in self.devices:
            default_checked = (dev["id"] in saved_ids) if saved_ids else True
            var = tk.BooleanVar(value=default_checked)
            self.device_vars[dev["id"]] = var
            ttk.Checkbutton(self.dev_list_frame, text=dev["name"], variable=var,
                             command=self._save_settings).pack(anchor="w", pady=2)

    # ------------------------------------------------------------ Devices --
    def refresh_devices(self):
        try:
            self.devices = audio.list_output_devices()
        except Exception as e:
            messagebox.showerror("Audio Output Switcher", f"Couldn't list audio devices:\n{e}")
            self.devices = []
        self._rebuild_device_checkboxes()
        self._update_current_device_label()

    def _update_current_device_label(self):
        try:
            current = audio.get_default_output_device()
        except Exception:
            current = None
        name = current["name"] if current else "Unknown"
        self.current_device_label.config(text=f"Current: {name}")
        if self.tray_icon:
            self.tray_icon.set_tooltip(f"Audio Output Switcher — {name}")

    def _selected_devices(self):
        return [d for d in self.devices if self.device_vars.get(d["id"]) and self.device_vars[d["id"]].get()]

    def switch_now(self):
        selected = self._selected_devices()
        if len(selected) < 2:
            messagebox.showinfo("Audio Output Switcher",
                                 "Check at least 2 devices above so there's something to cycle between.")
            return

        ids = [d["id"] for d in selected]

        # Prefer OUR OWN record of what we last switched to, rather than
        # asking Windows what the current default is. Re-querying Windows
        # here turned out to be unreliable (it could fail to match anything
        # in `ids`, which silently collapsed every switch onto ids[0] -
        # the "stuck on one device" bug). We still ask Windows once, as a
        # fallback, for the very first switch of a session.
        if self._last_switched_id in ids:
            idx = ids.index(self._last_switched_id)
        else:
            current = None
            try:
                current = audio.get_default_output_device()
            except Exception:
                current = None
            idx = ids.index(current["id"]) if current and current["id"] in ids else -1

        next_id = ids[(idx + 1) % len(ids)]
        try:
            audio.set_default_output_device(next_id)
        except Exception as e:
            messagebox.showerror("Audio Output Switcher", f"Couldn't switch device:\n{e}")
            return

        self._last_switched_id = next_id
        next_name = next(d["name"] for d in selected if d["id"] == next_id)
        self._update_current_device_label()
        if self.notif_var.get() and self.tray_icon:
            self.tray_icon.notify(f"Switched to {next_name}")

    # -------------------------------------------------------------- Hotkey --
    def _on_hotkey_pressed(self):
        # Runs on the win32 message-loop thread - marshal to the GUI thread.
        self._queue.put("switch")

    def _poll_queue(self):
        try:
            while True:
                item = self._queue.get_nowait()
                if item == "switch":
                    self.switch_now()
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _apply_hotkey_from_settings(self):
        combo = self.settings.get("hotkey", {}).get("combo", "ctrl+alt+o")
        self._register_combo(combo, from_settings=True)

    def _register_combo(self, combo, from_settings=False):
        try:
            modifiers, vk, display = combo_to_hotkey(combo)
        except ValueError as e:
            if from_settings:
                messagebox.showwarning("Audio Output Switcher",
                                        f"Saved hotkey ({combo}) is no longer valid: {e}\n"
                                        "Pick a new one with 'Change hotkey'.")
            else:
                messagebox.showerror("Audio Output Switcher", str(e))
            return
        err = self.global_hotkey.start(modifiers, vk)
        if err:
            messagebox.showerror("Audio Output Switcher",
                                  f"Couldn't register hotkey {display}: {err}\n"
                                  "It may already be in use by another program - try a different combo.")
            return
        self.hotkey_label.config(text=display)
        self.settings["hotkey"] = {"combo": combo}
        self._save_settings()

    def _start_hotkey_capture(self):
        self.hotkey_label.config(text="Press a key combo…")

        def on_captured(combo):
            self.root.after(0, lambda: self._register_combo(combo))

        def on_error(err):
            self.root.after(0, lambda: messagebox.showerror("Audio Output Switcher", str(err)))

        capture_hotkey_async(on_captured, on_error)

    # ----------------------------------------------------- Settings/lifecycle --
    def _on_titlebar_changed(self):
        titlebar.apply_titlebar_theme(self.root, self.titlebar_var.get())
        self._save_settings()

    def _save_settings(self):
        self.settings["devices"] = [
            d for d in self.devices if d["id"] in self.device_vars and self.device_vars[d["id"]].get()
        ]
        self.settings["notifications"] = self.notif_var.get()
        self.settings["minimize_to_tray"] = self.tray_var.get()
        self.settings["start_with_windows"] = self.startup_var.get()
        self.settings["titlebar_theme"] = self.titlebar_var.get()
        cfg.save(self.settings)

    def _toggle_startup(self):
        try:
            startup.set_start_with_windows(self.startup_var.get())
        except Exception as e:
            messagebox.showerror("Audio Output Switcher", f"Couldn't update startup setting:\n{e}")
            self.startup_var.set(not self.startup_var.get())
        self._save_settings()

    def _on_close_button(self):
        if self.tray_var.get():
            self.hide_to_tray()
        else:
            self.quit_app()

    def hide_to_tray(self):
        self.root.withdraw()

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self._update_current_device_label()

    def quit_app(self):
        self.global_hotkey.stop()
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.destroy()
