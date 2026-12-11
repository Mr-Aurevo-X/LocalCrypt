# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

import tkinter as tk
from tkinter import ttk

import pytest


def _find(widget, predicate):
    if predicate(widget):
        return widget
    for child in widget.winfo_children():
        hit = _find(child, predicate)
        if hit is not None:
            return hit
    return None


def test_about_window_shows_donations_and_close_button(monkeypatch):
    from localcrypt import about_dialog

    monkeypatch.setattr(about_dialog, "check_latest", lambda: {"message": "test"})

    class InlineThread:
        # A background thread still touching Tk breaks the next Tk interpreter of the run.
        def __init__(self, target, daemon=None):
            self.target = target

        def start(self):
            self.target()

    monkeypatch.setattr(about_dialog.threading, "Thread", InlineThread)
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"no display: {exc}")
    try:
        about_dialog.open_about(root)
        root.update()
        win = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
        bottom = win.winfo_rooty() + win.winfo_height()

        support = _find(win, lambda w: isinstance(w, ttk.LabelFrame) and "dons" in str(w.cget("text")))
        close = _find(win, lambda w: isinstance(w, ttk.Button) and w.cget("text") == "Fermer")
        assert support is not None and close is not None
        for widget in (support, close):
            assert widget.winfo_ismapped()
            assert widget.winfo_rooty() + widget.winfo_height() <= bottom
    finally:
        root.destroy()
