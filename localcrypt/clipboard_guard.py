# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Effacement différé du presse-papiers (secrets)."""

from __future__ import annotations

import tkinter as tk
from typing import Callable


class ClipboardGuard:
    """Copie du texte puis effacement après delay_ms si le clipboard n'a pas changé."""

    def __init__(self, root: tk.Misc, delay_ms: int = 30_000) -> None:
        self.root = root
        self.delay_ms = delay_ms
        self._after_id: str | None = None
        self._token: str | None = None

    def copy_secret(self, text: str, *, on_cleared: Callable[[], None] | None = None) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update_idletasks()
        self._token = text
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
        self._after_id = self.root.after(
            self.delay_ms, lambda: self._clear_if_unchanged(on_cleared)
        )

    def _clear_if_unchanged(self, on_cleared: Callable[[], None] | None) -> None:
        self._after_id = None
        try:
            current = self.root.clipboard_get()
        except tk.TclError:
            current = None
        if current is not None and self._token is not None and current == self._token:
            self.root.clipboard_clear()
            self.root.clipboard_append("")
            if on_cleared:
                on_cleared()
        self._token = None

    def cancel(self) -> None:
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self._token = None
