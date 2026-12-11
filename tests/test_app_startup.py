# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

import tkinter as tk
from pathlib import Path

import pytest

from localcrypt.vault import SecureVault


def test_main_window_opens_with_an_unlocked_vault(tmp_path: Path, monkeypatch):
    import localcrypt.paths as paths

    monkeypatch.setattr(paths, "app_root", lambda: tmp_path)
    from localcrypt.app import LocalCryptApp

    vault = SecureVault(tmp_path / "coffre.localcrypt.vault")
    vault.create("motdepasse-de-test", time_cost=1, memory_cost=8192, parallelism=1)
    try:
        app = LocalCryptApp(vault)
    except tk.TclError as exc:
        pytest.skip(f"no display: {exc}")
    try:
        app.update_idletasks()
        assert app.status_var.get().startswith("Coffre déverrouillé")
        assert app.keys_list.size() == 0
    finally:
        app.destroy()


def test_vault_gate_is_visible_when_the_root_window_is_hidden(tmp_path: Path, monkeypatch):
    from localcrypt import vault_dialog

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"no display: {exc}")
    root.withdraw()
    seen = {}

    def fake_wait(self, window=None):
        window = window or self
        window.update()
        seen["viewable"] = bool(window.winfo_viewable())
        window.destroy()

    monkeypatch.setattr(tk.Misc, "wait_window", fake_wait)
    try:
        vault_dialog.run_vault_gate(root, SecureVault(tmp_path / "coffre.localcrypt.vault"))
    finally:
        root.destroy()
    assert seen.get("viewable") is True
