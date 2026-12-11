# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""À propos / légal / dons / vérif maj — Tkinter Void Glow.
"""

from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Any

from localcrypt import APP_NAME, BUILD_ORIGIN, SOURCE_URL, __version__
from localcrypt.legal_accept import LEGAL_VERSION, is_legal_accepted, mark_legal_accepted
from localcrypt.paths import resource_root
from localcrypt.release_notice import (
    check_latest,
    is_github_update_check_enabled,
    open_release_url,
    read_local_version,
    set_github_update_check,
)
from localcrypt.support import copy_crypto_address, list_crypto_donations, open_source_url, open_support
from localcrypt.theme import apply_void_glow, style_text_widget

def legal_dir() -> Path:
    return resource_root() / "legal"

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
        text=f"{APP_NAME} · © 2026 Mr-Aurevo-X · GPL-3.0-or-later",
        style="Accent.TLabel",
    ).pack(anchor=tk.W, padx=12, pady=(12, 4))

    ttk.Label(
        dlg,
        text=(
            "Logiciel libre (GPL-3.0-or-later), fourni « en l'état », sans garantie. "
            "Mot de passe ou passphrase perdus = données perdues : aucune récupération possible. "
            "Les dons sont facultatifs et n'achètent ni licence ni support."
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
        text="J'ai lu les conditions d'utilisation et la note LocalCrypt, et je les accepte.",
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
    win.geometry("820x640")
    win.minsize(720, 520)
    apply_void_glow(win)
    win.transient(parent)
    win.grab_set()

    local_ver = read_local_version() or f"v{__version__}"

    head = ttk.Frame(win, padding=12)
    head.pack(fill=tk.X)
    title = ttk.Label(head, text=f"{APP_NAME} {local_ver}", style="Accent.TLabel")
    title.pack(anchor=tk.W)
    title_clicks = {"n": 0}

    def on_title_click(_event: Any = None) -> None:
        title_clicks["n"] += 1
        if title_clicks["n"] == 5:
            title.configure(text=f"{APP_NAME} {local_ver} · crafted by Mr-Aurevo-X ({BUILD_ORIGIN})")

    title.bind("<Button-1>", on_title_click)
    ttk.Label(
        head,
        text="Éditeur : Mr-Aurevo-X · Logiciel libre · Sans télémétrie",
        style="Muted.TLabel",
    ).pack(anchor=tk.W)
    ttk.Label(
        head,
        text=(
            "Licence : GPL-3.0-or-later · Conditions v"
            + LEGAL_VERSION
            + " · Fourni « en l'état », sans garantie (provided as is, without warranty)"
        ),
        style="Muted.TLabel",
    ).pack(anchor=tk.W)
    src_row = ttk.Frame(head)
    src_row.pack(anchor=tk.W, pady=(4, 0))
    ttk.Label(src_row, text=f"Code source : {SOURCE_URL}", style="Muted.TLabel").pack(side=tk.LEFT)

    def do_open_source() -> None:
        if not open_source_url():
            messagebox.showerror(APP_NAME, "Lien du code source refusé.", parent=win)

    ttk.Button(src_row, text="Ouvrir", command=do_open_source).pack(side=tk.LEFT, padx=6)

    updates = ttk.LabelFrame(win, text="Mises à jour", padding=10)
    updates.pack(fill=tk.X, padx=12, pady=(0, 6))
    ttk.Label(
        updates,
        text=(
            "Comparaison lecture seule avec GitHub Latest (api.github.com). "
            "Pas de téléchargement automatique — un clic ouvre la page release."
        ),
        style="Muted.TLabel",
        wraplength=760,
    ).pack(anchor=tk.W, pady=(0, 6))

    update_var = tk.StringVar(value="Cliquez sur « Vérifier » ou attendez la vérif auto…")
    ttk.Label(updates, textvariable=update_var).pack(anchor=tk.W)

    check_enabled = tk.BooleanVar(value=is_github_update_check_enabled())

    def on_toggle() -> None:
        set_github_update_check(check_enabled.get())
        if not check_enabled.get():
            update_var.set("Vérification désactivée (préférence enregistrée).")
            open_btn.configure(state=tk.DISABLED)
        else:
            update_var.set("Vérification réactivée — cliquez « Vérifier ».")

    ttk.Checkbutton(
        updates,
        text="Vérifier les mises à jour GitHub au démarrage / dans À propos",
        variable=check_enabled,
        command=on_toggle,
    ).pack(anchor=tk.W, pady=(6, 4))

    last_info: dict[str, Any] = {}

    def apply_info(info: dict[str, Any]) -> None:
        last_info.clear()
        last_info.update(info or {})
        msg = str(info.get("message") or info.get("error") or "—")
        update_var.set(msg)
        if info.get("updateAvailable") and info.get("releaseUrl"):
            open_btn.configure(state=tk.NORMAL)
        else:
            open_btn.configure(state=tk.DISABLED)

    def do_check(*, silent_fail: bool = False) -> None:
        if not check_enabled.get():
            update_var.set("Vérification désactivée.")
            open_btn.configure(state=tk.DISABLED)
            return
        update_var.set("Vérification en cours…")

        def worker() -> None:
            info = check_latest()
            win.after(0, lambda: apply_info(info))

        threading.Thread(target=worker, daemon=True).start()

    def do_open_release() -> None:
        url = str(last_info.get("releaseUrl") or "")
        if not url:
            messagebox.showinfo(APP_NAME, "Aucune URL de release.", parent=win)
            return
        result = open_release_url(url)
        if not result.get("ok"):
            messagebox.showerror(
                APP_NAME,
                f"Lien release refusé : {result.get('error')}",
                parent=win,
            )

    row = ttk.Frame(updates)
    row.pack(fill=tk.X, pady=(4, 0))
    ttk.Button(row, text="Vérifier maintenant", style="Accent.TButton", command=do_check).pack(
        side=tk.LEFT, padx=(0, 4)
    )
    open_btn = ttk.Button(
        row, text="Ouvrir la release", command=do_open_release, state=tk.DISABLED
    )
    open_btn.pack(side=tk.LEFT, padx=4)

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

    # Packed against the bottom before the tabs, so the tabs only take the space that is left.
    support = ttk.LabelFrame(win, text="Soutien facultatif (dons)", padding=10)
    support.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=(0, 8), before=nb)
    ttk.Label(
        support,
        text=(
            "Dons volontaires : ce n'est pas un prix de licence, ils n'achètent ni support, "
            "ni mise à jour, ni aucun droit. Aucun remboursement (transaction irréversible). "
            "Vérifiez l'adresse ET le réseau avant d'envoyer. "
            "Discord ouvre le navigateur ; les adresses crypto se copient localement."
        ),
        style="Muted.TLabel",
        wraplength=760,
    ).pack(anchor=tk.W, pady=(0, 8))

    don_row = ttk.Frame(support)
    don_row.pack(fill=tk.X)

    def _don_discord() -> None:
        if not open_support("discord"):
            messagebox.showerror(APP_NAME, "Lien Discord refusé (hors allowlist).", parent=win)

    def _copy_crypto(asset_id: str, label: str) -> None:
        res = copy_crypto_address(asset_id)
        if res.get("ok"):
            row = next((a for a in assets if a.get("id") == asset_id), {})
            messagebox.showinfo(
                APP_NAME,
                f"Adresse {label} copiée.\n\n"
                f"Réseau : {row.get('network', '?')}\n"
                f"{row.get('address', '')}\n\n"
                "Vérifiez l'adresse et le réseau avant d'envoyer : "
                "une transaction est irréversible, aucun remboursement.",
                parent=win,
            )
        else:
            messagebox.showerror(
                APP_NAME, f"Copie {label} impossible : {res.get('error')}", parent=win
            )

    assets = (list_crypto_donations() or {}).get("assets") or []
    ttk.Button(don_row, text="Discord (contact)", command=_don_discord).pack(side=tk.LEFT, padx=4)
    for row in assets[:4]:
        aid = str(row.get("id") or "")
        sym = str(row.get("symbol") or aid).upper()
        ttk.Button(
            don_row,
            text=f"Copier {sym}",
            style="Accent.TButton" if aid == "btc" else "TButton",
            command=lambda a=aid, s=sym: _copy_crypto(a, s),
        ).pack(side=tk.LEFT, padx=4)
    if len(assets) > 4:
        more = ttk.Frame(support)
        more.pack(fill=tk.X, pady=(6, 0))
        for row in assets[4:]:
            aid = str(row.get("id") or "")
            sym = str(row.get("symbol") or aid).upper()
            ttk.Button(
                more,
                text=f"Copier {sym}",
                command=lambda a=aid, s=sym: _copy_crypto(a, s),
            ).pack(side=tk.LEFT, padx=4)

    foot = ttk.Frame(win, padding=8)
    foot.pack(side=tk.BOTTOM, fill=tk.X, before=support)
    ttk.Button(foot, text="Fermer", command=win.destroy).pack(side=tk.RIGHT)

    win.after(200, do_check)
