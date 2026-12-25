import tkinter as tk
from tkinter import font as tkfont, ttk
import ctypes


BG = "#0E0E11"
HEADER_BG = "#0A0A0D"
PANEL_BG = "#141418"
CARD_BG = "#1B1B22"
CARD_BG_ALT = "#15151A"
BORDER = "#2B2B35"
CRIMSON = "#D91E2A"
CRIMSON_HOVER = "#F02B39"
CRIMSON_DARK = "#7F121A"
TEXT = "#F5F5F7"
MUTED = "#8E909B"
GREEN = "#22C55E"
ORANGE = "#F59E0B"

BRAND_LEFT = "BUNKO"
BRAND_RIGHT = "CAR"


def pick_font(root, candidates, size, weight="normal"):
    families = set(tkfont.families(root))
    for name in candidates:
        if name in families:
            return (name, size, weight)
    return ("Segoe UI", size, weight)


def brand_font(root, size=18):
    return pick_font(
        root,
        ["Tektur", "Tektur Bold", "Tektur SemiBold", "Bahnschrift", "Impact", "Segoe UI"],
        size,
        "bold",
    )


def thin_brand_font(root, size=14):
    return pick_font(
        root,
        ["Tektur", "Bahnschrift Light", "Segoe UI Light", "Segoe UI"],
        size,
        "normal",
    )


def heading_font(root, size=16):
    """Шрифт заголовков как в BUNKO MUSIC: плотный, без засечек, bold."""
    return pick_font(
        root,
        ["Tektur", "Bahnschrift", "Segoe UI", "Arial"],
        size,
        "bold",
    )


def build_brand(parent, bg, size=18):
    """Логотип: красный бейдж + BUNKO белым + CAR меньше и вплотную красным."""
    wrap = tk.Frame(parent, bg=bg)

    badge = tk.Label(
        wrap,
        text="🚗",
        bg=CRIMSON,
        fg="#FFFFFF",
        font=("Segoe UI Emoji", max(size - 5, 9)),
        width=2,
        height=1,
    )
    badge.pack(side="left", padx=(0, 6))

    tk.Label(
        wrap,
        text=BRAND_LEFT,
        bg=bg,
        fg="#FFFFFF",
        font=brand_font(parent, size),
    ).pack(side="left")

    tk.Label(
        wrap,
        text=BRAND_RIGHT,
        bg=bg,
        fg=CRIMSON,
        font=thin_brand_font(parent, max(size - 4, 10)),
    ).pack(side="left", padx=(3, 0))

    return wrap


def apply_bunko_theme(root):
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    root.configure(bg=BG)

    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=PANEL_BG)
    style.configure("Card.TFrame", background=CARD_BG)

    style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
    style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
    style.configure("Card.TLabel", background=CARD_BG, foreground=TEXT, font=("Segoe UI", 10))

    style.configure(
        "TButton",
        background="#24242D",
        foreground=TEXT,
        font=("Segoe UI", 10),
        borderwidth=0,
        padding=(12, 6),
    )
    style.map("TButton", background=[("active", "#31313D")])

    style.configure(
        "Accent.TButton",
        background=CRIMSON,
        foreground="#FFFFFF",
        font=("Segoe UI", 10, "bold"),
        borderwidth=0,
        padding=(14, 6),
    )
    style.map("Accent.TButton", background=[("active", CRIMSON_HOVER)])

    style.configure(
        "Secondary.TButton",
        background="#24242D",
        foreground=TEXT,
        font=("Segoe UI", 10),
        borderwidth=0,
        padding=(14, 6),
    )
    style.map("Secondary.TButton", background=[("active", "#31313D")])

    style.configure(
        "Danger.TButton",
        background="#2A1216",
        foreground="#FF6B76",
        font=("Segoe UI", 10, "bold"),
        borderwidth=1,
        padding=(12, 5),
    )
    style.map(
        "Danger.TButton",
        background=[("active", CRIMSON_DARK)],
        foreground=[("active", "#FFFFFF")],
    )

    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure(
        "TNotebook.Tab",
        background="#17171D",
        foreground=MUTED,
        font=("Segoe UI", 10),
        padding=(16, 8),
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", CARD_BG)],
        foreground=[("selected", CRIMSON)],
    )

    # Таблицы
    style.configure(
        "Treeview",
        background=CARD_BG_ALT,
        fieldbackground=CARD_BG_ALT,
        foreground=TEXT,
        rowheight=28,
        font=("Segoe UI", 10),
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background="#1F1F27",
        foreground=TEXT,
        font=("Segoe UI", 10, "bold"),
        relief="flat",
    )
    style.map(
        "Treeview",
        background=[("selected", "#4A1016")],
        foreground=[("selected", "#FFFFFF")],
    )

    # Поля ввода / комбобоксы
    style.configure(
        "TEntry",
        fieldbackground="#121217",
        foreground=TEXT,
        insertcolor=TEXT,
        padding=5,
    )
    style.configure(
        "TCombobox",
        fieldbackground="#121217",
        background="#24242D",
        foreground=TEXT,
        arrowcolor=TEXT,
        padding=4,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#121217")],
        foreground=[("readonly", TEXT)],
        selectbackground=[("readonly", "#121217")],
        selectforeground=[("readonly", TEXT)],
    )

    root.option_add("*TCombobox*Listbox.background", "#141418")
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", CRIMSON)
    root.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")
    root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 10))

    style.configure(
        "Vertical.TScrollbar",
        background="#24242D",
        troughcolor=BG,
        arrowcolor=TEXT,
        borderwidth=0,
    )
    return style


def make_header(parent, username="", on_logout=None):
    """Верхняя шапка BUNKO CAR с красной линией снизу."""
    header = tk.Frame(parent, bg=HEADER_BG, height=58)
    header.pack(fill="x", side="top")
    header.pack_propagate(False)

    left = tk.Frame(header, bg=HEADER_BG)
    left.pack(side="left", padx=18)

    brand = build_brand(left, HEADER_BG, size=18)
    brand.pack(side="left")

    right = tk.Frame(header, bg=HEADER_BG)
    right.pack(side="right", padx=18)

    if username:
        tk.Label(
            right,
            text=f"Пользователь: {username}",
            bg=HEADER_BG,
            fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 12))

    if on_logout:
        ttk.Button(
            right,
            text="Выйти (logout)",
            style="Danger.TButton",
            command=on_logout,
        ).pack(side="right")

    tk.Frame(parent, bg=CRIMSON, height=2).pack(fill="x", side="top")
    return header

def enable_dark_titlebar(window):
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1)
        res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(value), ctypes.sizeof(value)
        )
        if res != 0:
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 19, ctypes.byref(value), ctypes.sizeof(value)
            )
    except Exception:
        pass