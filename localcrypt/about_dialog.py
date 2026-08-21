"""Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.

SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
Author: Mr-Aurevo-X | https://github.com/Mr-Aurevo-X

À propos / légal / dons — Tkinter Void Glow.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from localcrypt import APP_NAME, __version__
from localcrypt.legal_accept import LEGAL_VERSION, is_legal_accepted, mark_legal_accepted
from localcrypt.paths import app_root
from localcrypt.support import open_support
from localcrypt.theme import apply_void_glow, style_text_widget


def legal_dir() -> Path:
    return app_root() / "legal"


def _read_legal(name: str) -> str:
    path = legal_dir() / name
    if not path.is_file():
        return f"(Fichier manquant : {name})"
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        return f"(Impossible de lire {name} : {exc})"


def run_legal_gate(parent: tk.Tk | tk.Toplevel | None = None) -> bool:
    """Premier lancement : accepter CGU + licence. True = continuer."""
    if is_legal_accepted():
        return True

    dlg = tk.Toplevel(parent) if parent else tk.Tk()
    dlg.title(f"{APP_NAME} — Conditions d'utilisation")
    dlg.geometry("720x520")
    dlg.minsize(640, 440)
    apply_void_glow(dlg)
    dlg.grab_set()
    result = {"ok": False}

    ttk.Label(
        dlg,
        text=f"{APP_NAME} · © 2026 Mr-Aurevo-X · PolyForm Noncommercial 1.0.0",
        style="Accent.TLabel",
    ).pack(anchor=tk.W, padx=12, pady=(12, 4))

    ttk.Label(
        dlg,
        text=(
            "Logiciel gratuit pour usage non commercial. "
            "Fourni « en l'état ». Les dons (PayPal / Revolut) sont facultatifs "
            "et n'achètent ni licence ni support."
        ),
        style="Muted.TLabel",
        wraplength=680,
    ).pack(anchor=tk.W, padx=12, pady=(0, 8))

    body = tk.Text(dlg, wrap=tk.WORD, height=18)
    style_text_widget(body)
    body.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)
    text = _read_legal("terms.fr.md") + "\n\n---\n\n" + _read_legal("localcrypt.fr.md")
    body.insert("1.0", text)
    body.configure(state=tk.DISABLED)

    accepted = tk.BooleanVar(value=False)
    ttk.Checkbutton(
        dlg,
        text="J'ai lu et j'accepte les CGU, la licence PolyForm Noncommercial et la note LocalCrypt.",
        variable=accepted,
    ).pack(anchor=tk.W, padx=12, pady=8)

    btns = ttk.Frame(dlg, padding=12)
    btns.pack(fill=tk.X)

    def on_ok() -> None:
        if not accepted.get():
            messagebox.showwarning(
                APP_NAME,
                "Cochez l'acceptation des conditions pour continuer.",
                parent=dlg,
            )
            return
        mark_legal_accepted()
        result["ok"] = True
        dlg.destroy()

    def on_cancel() -> None:
        result["ok"] = False
        dlg.destroy()

    ttk.Button(btns, text="Refuser / Quitter", command=on_cancel).pack(side=tk.LEFT)
    ttk.Button(btns, text="Accepter et continuer", style="Accent.TButton", command=on_ok).pack(
        side=tk.RIGHT
    )

    dlg.protocol("WM_DELETE_WINDOW", on_cancel)
    dlg.wait_window()
    return bool(result["ok"])


def open_about(parent: tk.Misc) -> None:
    win = tk.Toplevel(parent)
    win.title(f"À propos — {APP_NAME}")
    win.geometry("780x560")
    win.minsize(700, 480)
    apply_void_glow(win)
    win.transient(parent)
    win.grab_set()

    head = ttk.Frame(win, padding=12)
    head.pack(fill=tk.X)
    ttk.Label(head, text=f"{APP_NAME} {__version__}", style="Accent.TLabel").pack(anchor=tk.W)
    ttk.Label(
        head,
        text="© 2026 Mr-Aurevo-X · Usage non commercial · Sans télémétrie",
        style="Muted.TLabel",
    ).pack(anchor=tk.W)
    ttk.Label(
        head,
        text="Licence : PolyForm Noncommercial 1.0.0 · CGU acceptées (v"
        + LEGAL_VERSION
        + ")",
        style="Muted.TLabel",
    ).pack(anchor=tk.W)

    nb = ttk.Notebook(win, padding=8)
    nb.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

    docs = [
        ("CGU", "terms.fr.md"),
        ("Confidentialité", "privacy.fr.md"),
        ("LocalCrypt", "localcrypt.fr.md"),
        ("Mentions", "mentions.fr.md"),
        ("Licences", "notices.fr.md"),
    ]
    for title, filename in docs:
        frame = ttk.Frame(nb, padding=4)
        nb.add(frame, text=title)
        text = tk.Text(frame, wrap=tk.WORD)
        style_text_widget(text)
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        text.insert("1.0", _read_legal(filename))
        text.configure(state=tk.DISABLED)

    # Dons / soutien
    support = ttk.LabelFrame(win, text="Soutien facultatif (dons)", padding=10)
    support.pack(fill=tk.X, padx=12, pady=(0, 8))
    ttk.Label(
        support,
        text=(
            "Un don n'est pas un prix de licence et n'achète ni support ni mises à jour. "
            "Un clic ouvre le navigateur et quitte le mode 100 % local."
        ),
        style="Muted.TLabel",
        wraplength=720,
    ).pack(anchor=tk.W, pady=(0, 8))

    row = ttk.Frame(support)
    row.pack(fill=tk.X)

    def _don(kind: str, label: str) -> None:
        if not open_support(kind):
            messagebox.showerror(APP_NAME, f"Lien {label} refusé (hors allowlist).", parent=win)

    ttk.Button(row, text="PayPal (don)", style="Accent.TButton", command=lambda: _don("paypal", "PayPal")).pack(
        side=tk.LEFT, padx=4
    )
    ttk.Button(row, text="Revolut (don)", command=lambda: _don("revolut", "Revolut")).pack(side=tk.LEFT, padx=4)
    ttk.Button(row, text="Discord (contact)", command=lambda: _don("discord", "Discord")).pack(
        side=tk.LEFT, padx=4
    )

    foot = ttk.Frame(win, padding=8)
    foot.pack(fill=tk.X)
    ttk.Button(foot, text="Fermer", command=win.destroy).pack(side=tk.RIGHT)
