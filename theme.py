"""Simple dark theme for the Audio Output Switcher window."""
from tkinter import ttk

BG = "#1e1f26"
BG_LIGHT = "#2a2c38"
FG = "#e8e8ec"
FG_MUTED = "#9aa0ac"
ACCENT = "#5b8def"
ACCENT_HOVER = "#4a75c9"

FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_HEADER = ("Segoe UI", 15, "bold")


def apply(root):
    root.configure(bg=BG)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=FG, font=FONT)
    style.configure("Header.TLabel", background=BG, foreground=FG, font=FONT_HEADER)
    style.configure("Muted.TLabel", background=BG, foreground=FG_MUTED, font=FONT)

    style.configure("TLabelframe", background=BG, bordercolor=BG_LIGHT)
    style.configure("TLabelframe.Label", background=BG, foreground=FG_MUTED, font=FONT_BOLD)

    style.configure("TCheckbutton", background=BG, foreground=FG, font=FONT)
    style.map("TCheckbutton", background=[("active", BG)], foreground=[("active", FG)])

    style.configure("TButton", background=BG_LIGHT, foreground=FG, font=FONT, borderwidth=0, padding=8)
    style.map("TButton", background=[("active", ACCENT_HOVER)])

    style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff", font=FONT_BOLD, padding=8)
    style.map("Accent.TButton", background=[("active", ACCENT_HOVER)])
