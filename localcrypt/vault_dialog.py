# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Dialogues création / déverrouillage du coffre."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from localcrypt.vault import MIN_MASTER_LEN, SecureVault, VaultError


def _center(win: tk.Toplevel, parent: tk.Misc) -> None:
    win.update_idletasks()
    w, h = win.winfo_width(), win.winfo_height()
    try:
        px = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        py = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
    except Exception:
        px, py = 200, 200
    win.geometry(f"+{max(0, px)}+{max(0, py)}")


def run_vault_gate(parent: tk.Tk, vault: SecureVault) -> bool:
    """Crée ou déverrouille le coffre. Retourne True si OK."""
    result = {"ok": False}

    dlg = tk.Toplevel(parent)
    dlg.title("LocalCrypt — Coffre sécurisé")
    # At startup the parent is a withdrawn root: a transient of a hidden window is never shown on Windows.
    if parent.winfo_viewable():
        dlg.transient(parent)
    dlg.grab_set()
    dlg.resizable(False, False)

    frame = ttk.Frame(dlg, padding=16)
    frame.pack(fill=tk.BOTH, expand=True)

    if vault.exists():
        ttk.Label(
            frame,
            text="Déverrouiller le coffre chiffré\n(toutes tes clés sont protégées au repos)",
            justify=tk.CENTER,
        ).pack(pady=(0, 10))
        ttk.Label(frame, text="Mot de passe maître :").pack(anchor=tk.W)
        pw = tk.StringVar()
        entry = ttk.Entry(frame, textvariable=pw, show="•", width=36)
        entry.pack(fill=tk.X, pady=4)
        entry.focus_set()

        def do_unlock() -> None:
            try:
                vault.unlock(pw.get())
                result["ok"] = True
                dlg.destroy()
            except VaultError as exc:
                messagebox.showerror("Coffre", str(exc), parent=dlg)

        ttk.Button(frame, text="Déverrouiller", command=do_unlock).pack(pady=8)
        dlg.bind("<Return>", lambda _e: do_unlock())
    else:
        ttk.Label(
            frame,
            text="Créer le coffre sécurisé\n"
            "Un seul fichier chiffré contiendra toutes tes clés.\n"
            "Sans le mot de passe maître : illisible.\n\n"
            "Mot de passe maître oublié = toutes les clés perdues.\n"
            "Aucune récupération possible : note-le en lieu sûr.",
            justify=tk.CENTER,
        ).pack(pady=(0, 10))
        ttk.Label(frame, text=f"Mot de passe maître (min. {MIN_MASTER_LEN} caractères) :").pack(
            anchor=tk.W
        )
        pw1 = tk.StringVar()
        pw2 = tk.StringVar()
        ttk.Entry(frame, textvariable=pw1, show="•", width=36).pack(fill=tk.X, pady=2)
        ttk.Label(frame, text="Confirmer :").pack(anchor=tk.W)
        ttk.Entry(frame, textvariable=pw2, show="•", width=36).pack(fill=tk.X, pady=2)

        def do_create() -> None:
            if pw1.get() != pw2.get():
                messagebox.showerror("Coffre", "Les mots de passe ne correspondent pas.", parent=dlg)
                return
            try:
                vault.create(pw1.get())
                result["ok"] = True
                dlg.destroy()
            except VaultError as exc:
                messagebox.showerror("Coffre", str(exc), parent=dlg)

        ttk.Button(frame, text="Créer le coffre", command=do_create).pack(pady=8)
        dlg.bind("<Return>", lambda _e: do_create())

    ttk.Button(frame, text="Quitter", command=dlg.destroy).pack()
    _center(dlg, parent)
    parent.wait_window(dlg)
    return bool(result["ok"])


def prompt_reunlock(parent: tk.Misc, vault: SecureVault) -> bool:
    """Redemande le mot de passe après verrouillage session."""
    pw = simpledialog.askstring(
        "Coffre verrouillé",
        "Mot de passe maître :",
        show="*",
        parent=parent,
    )
    if not pw:
        return False
    try:
        vault.unlock(pw)
        return True
    except VaultError as exc:
        messagebox.showerror("Coffre", str(exc), parent=parent)
        return False
