# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Thème Void Glow pour Tkinter / ttk."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


# Palette Filament Void Glow
BG = "#030304"
PANEL = "#0a0a0c"
PANEL2 = "#101012"
TEXT = "#eef1f6"
MUTED = "#8b94a6"
ACCENT = "#e03545"
CYAN = "#6a9bb8"
OK = "#3dd68c"
WARN = "#e0a84a"
LINE = "#1a1a1e"
ENTRY_BG = "#0e0e12"
SELECT = "#3a1520"


def apply_void_glow(root: tk.Tk) -> ttk.Style:
    """Applique Void Glow sur la fenêtre et le style ttk."""
    root.configure(bg=BG)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", background=BG, foreground=TEXT, fieldbackground=ENTRY_BG, borderwidth=0)
    style.configure("TFrame", background=BG)
    style.configure("TLabelframe", background=PANEL, foreground=TEXT, bordercolor=LINE, relief="solid")
    style.configure("TLabelframe.Label", background=PANEL, foreground=ACCENT, font=("Segoe UI", 9, "bold"))
    style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
    style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
    style.configure("Accent.TLabel", background=BG, foreground=ACCENT, font=("Segoe UI", 10, "bold"))
    style.configure("Status.TLabel", background=PANEL2, foreground=MUTED, font=("Consolas", 9))
    style.configure("Warn.TLabel", background=BG, foreground=WARN, font=("Segoe UI", 10, "bold"))

    style.configure(
        "TButton",
        background=PANEL2,
        foreground=TEXT,
        bordercolor=LINE,
        focuscolor=ACCENT,
        padding=(10, 6),
        font=("Segoe UI", 9),
    )
    style.map(
        "TButton",
        background=[("active", SELECT), ("pressed", ACCENT)],
        foreground=[("active", TEXT), ("pressed", "#ffffff")],
    )
    style.configure(
        "Accent.TButton",
        background=ACCENT,
        foreground="#ffffff",
        padding=(12, 6),
        font=("Segoe UI", 9, "bold"),
    )
    style.map("Accent.TButton", background=[("active", "#ff4d5c"), ("pressed", "#b01f35")])

    style.configure(
        "TEntry",
        fieldbackground=ENTRY_BG,
        foreground=TEXT,
        insertcolor=TEXT,
        bordercolor=LINE,
        lightcolor=ACCENT,
        darkcolor=LINE,
        padding=4,
    )
    style.configure(
        "TCombobox",
        fieldbackground=ENTRY_BG,
        background=PANEL2,
        foreground=TEXT,
        arrowcolor=CYAN,
        bordercolor=LINE,
        padding=4,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", ENTRY_BG)],
        foreground=[("readonly", TEXT)],
        selectbackground=[("readonly", SELECT)],
    )

    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure(
        "TNotebook.Tab",
        background=PANEL,
        foreground=MUTED,
        padding=(14, 8),
        font=("Segoe UI", 9, "bold"),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", PANEL2), ("active", SELECT)],
        foreground=[("selected", TEXT), ("active", TEXT)],
    )

    style.configure("TPanedwindow", background=BG)
    style.configure("Sash", sashthickness=4, background=LINE)

    style.configure(
        "Vertical.TScrollbar",
        background=PANEL2,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=MUTED,
    )

    return style


def style_text_widget(widget: tk.Text) -> None:
    widget.configure(
        bg=ENTRY_BG,
        fg=TEXT,
        insertbackground=CYAN,
        selectbackground=SELECT,
        selectforeground=TEXT,
        relief=tk.FLAT,
        borderwidth=1,
        highlightthickness=1,
        highlightbackground=LINE,
        highlightcolor=ACCENT,
        font=("Consolas", 10),
        padx=8,
        pady=8,
    )


def style_listbox(widget: tk.Listbox) -> None:
    widget.configure(
        bg=ENTRY_BG,
        fg=TEXT,
        selectbackground=SELECT,
        selectforeground=TEXT,
        relief=tk.FLAT,
        borderwidth=1,
        highlightthickness=1,
        highlightbackground=LINE,
        highlightcolor=ACCENT,
        font=("Segoe UI", 10),
        activestyle="none",
    )
