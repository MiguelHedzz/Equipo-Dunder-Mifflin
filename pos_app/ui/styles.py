"""Configuración visual Tkinter: estilo moderno claro minimalista (azul acero, blanco, acentos verdes)."""

import tkinter as tk
from tkinter import ttk

from pos_app.config import COLORS


def apply_modern_theme(root: tk.Tk) -> ttk.Style:
    """Aplica la paleta institucional moderna y minimalista a ttk."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(bg=COLORS["bg_main"])

    style.configure(".", font=("Segoe UI", 10), background=COLORS["bg_main"], foreground=COLORS["text_primary"])
    style.configure("Card.TFrame", background=COLORS["bg_card"], relief="flat")
    style.configure("Sidebar.TFrame", background=COLORS["primary_dark"])
    style.configure("Header.TLabel", font=("Segoe UI", 15, "bold"), background=COLORS["bg_main"], foreground=COLORS["primary_dark"])
    style.configure("CardTitle.TLabel", font=("Segoe UI", 12, "bold"), background=COLORS["bg_card"], foreground=COLORS["primary"])
    style.configure("Muted.TLabel", font=("Segoe UI", 9), background=COLORS["bg_card"], foreground=COLORS["text_secondary"])

    style.configure(
        "Primary.TButton",
        background=COLORS["primary"],
        foreground="white",
        font=("Segoe UI", 10, "bold"),
        padding=(12, 7),
        borderwidth=0,
    )
    style.map("Primary.TButton", background=[("active", COLORS["primary_dark"])])

    style.configure(
        "Accent.TButton",
        background=COLORS["accent"],
        foreground="white",
        font=("Segoe UI", 10, "bold"),
        padding=(14, 8),
        borderwidth=0,
    )
    style.map("Accent.TButton", background=[("active", COLORS["accent_dark"])])

    style.configure(
        "Danger.TButton",
        background=COLORS["danger"],
        foreground="white",
        font=("Segoe UI", 10, "bold"),
        padding=(12, 7),
        borderwidth=0,
    )

    style.configure(
        "Nav.TButton",
        background=COLORS["primary_dark"],
        foreground="white",
        font=("Segoe UI", 10),
        anchor="w",
        padding=(14, 10),
        borderwidth=0,
    )
    style.map("Nav.TButton", background=[("active", COLORS["primary"])])

    style.configure(
        "Treeview",
        background=COLORS["bg_card"],
        fieldbackground=COLORS["bg_card"],
        foreground=COLORS["text_primary"],
        rowheight=28,
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background=COLORS["primary"],
        foreground="white",
        font=("Segoe UI", 10, "bold"),
        padding=(8, 6),
    )
    style.map("Treeview", background=[("selected", COLORS["primary_light"])], foreground=[("selected", COLORS["primary_dark"])])

    return style
