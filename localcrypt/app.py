# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Interface Tkinter française — localcrypt."""

from __future__ import annotations

import json
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any

from PIL import ImageTk

from localcrypt import APP_NAME, __version__
from localcrypt import aes_crypto, binary, morse, poly_subst, substitute
from localcrypt.about_dialog import open_about
from localcrypt.aes_crypto import AesError
from localcrypt.clipboard_guard import ClipboardGuard
from localcrypt.keys import (
    KeyError_,
    describe_key,
    load_aes_key,
    load_any_key,
    load_poly_key,
    load_substitution_key,
    safe_filename,
    save_json,
)
from localcrypt.paths import exports_dir, keys_dir, open_in_file_manager, user_keys_dir
from localcrypt.poly_subst import PolySubstError
from localcrypt.poly_subst import key_document as poly_key_document
from localcrypt.qr_share import QrShareError, contains_raw_secret, image_to_key, payload_to_qr_image, save_qr_png
from localcrypt.release_notice import check_latest, open_release_url
from localcrypt.share_kit import export_share_kit
from localcrypt.substitute import SubstitutionError
from localcrypt.substitute import key_document as subst_key_document
from localcrypt.theme import apply_void_glow, style_listbox, style_text_widget
from localcrypt.vault import SecureVault, VaultError, vault_path
from localcrypt.vault_dialog import prompt_reunlock, run_vault_gate

IDLE_LOCK_MS = 5 * 60 * 1000
DEFAULT_SUBST_MAP = {
    "A": "P",
    "B": "+",
    "C": '"',
    "D": "9",
    "E": "%",
    "F": "W",
    "G": "3",
    "H": "#",
    "I": "!",
    "J": "7",
    "K": "*",
    "L": "Q",
    "M": ":",
    "N": "8",
    "O": "@",
    "P": "A",
    "Q": "L",
    "R": "&",
    "S": "?",
    "T": "5",
    "U": "=",
    "V": "X",
    "W": "F",
    "X": "V",
    "Y": ")",
    "Z": "(",
}


class LocalCryptApp(tk.Tk):
    def __init__(self, vault: SecureVault) -> None:
        super().__init__()
        self.vault = vault
        self.title(f"{APP_NAME} {__version__}")
        self.geometry("1000x700")
        self.minsize(860, 560)
        apply_void_glow(self)

        self.clipboard_guard = ClipboardGuard(self, delay_ms=30_000)
        self.subst_doc: dict[str, Any] = subst_key_document("exemple", DEFAULT_SUBST_MAP)
        self.poly_doc: dict[str, Any] = poly_key_document(
            "renforcee", "MOTCLELONGEXEMPLE"
        )
        self.aes_doc: dict[str, Any] | None = None
        self._last_activity = time.monotonic()
        self._idle_after: str | None = None
        self._vault_entry_ids: list[str] = []
        self._release_info: dict[str, Any] | None = None

        self._build()
        self._arm_idle()
        self.bind_all("<Key>", self._on_activity)
        self.bind_all("<Button>", self._on_activity)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._set_status(f"Coffre déverrouillé — {vault_path().name}")
        self.after(800, self._start_release_check)

    def _build(self) -> None:
        # Update banner, hidden until a newer release is found
        self.release_banner = ttk.Frame(self, padding=(8, 6))
        self.release_msg = tk.StringVar(value="")
        ttk.Label(self.release_banner, textvariable=self.release_msg, style="Accent.TLabel").pack(
            side=tk.LEFT, fill=tk.X, expand=True
        )
        ttk.Button(
            self.release_banner, text="Ouvrir la release", command=self._open_release_banner
        ).pack(side=tk.RIGHT, padx=4)
        ttk.Button(self.release_banner, text="×", width=3, command=self._dismiss_release_banner).pack(
            side=tk.RIGHT
        )

        # Created before the tabs: building the keys tab already writes a status message.
        self.status_var = tk.StringVar(value="Coffre sécurisé actif")

        top = ttk.Frame(self, padding=8)
        top.pack(fill=tk.BOTH, expand=True)
        self._content_top = top

        self.notebook = ttk.Notebook(top)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)

        self.tab_convert = ttk.Frame(self.notebook, padding=8)
        self.tab_aes = ttk.Frame(self.notebook, padding=8)
        self.tab_keys = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_convert, text="Codages ludiques (non sûrs)")
        self.notebook.add(self.tab_aes, text="AES (chiffrement)")
        self.notebook.add(self.tab_keys, text="Mes clés")

        self._build_convert_tab()
        self._build_aes_tab()
        self._build_keys_tab()

        status = ttk.Frame(self, padding=(8, 4))
        status.pack(fill=tk.X)
        ttk.Label(status, textvariable=self.status_var).pack(side=tk.LEFT)
        ttk.Button(status, text="À propos / dons", command=lambda: open_about(self)).pack(
            side=tk.RIGHT, padx=(8, 0)
        )
        ttk.Label(status, text=f"{APP_NAME} · © Mr-Aurevo-X", style="Status.TLabel").pack(side=tk.RIGHT)

    def _build_convert_tab(self) -> None:
        f = self.tab_convert
        ttk.Label(
            f,
            text="Attention : ces codages sont NON SÛRS, pour le jeu et l'apprentissage seulement. "
            "Morse, binaire, substitution et Substitution+ se cassent en quelques minutes. "
            "Pour protéger un vrai secret, utilisez l'onglet AES.",
            style="Warn.TLabel",
            wraplength=920,
        ).pack(anchor=tk.W, pady=(0, 6))
        row = ttk.Frame(f)
        row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(row, text="Mode de codage :").pack(side=tk.LEFT)
        self.convert_mode = tk.StringVar(value="Morse")
        ttk.Combobox(
            row,
            textvariable=self.convert_mode,
            values=["Morse", "Binaire", "Substitution", "Substitution+"],
            state="readonly",
            width=18,
        ).pack(side=tk.LEFT, padx=6)
        self.convert_mode.trace_add("write", lambda *_: self._update_key_panels())

        panes = ttk.Panedwindow(f, orient=tk.HORIZONTAL)
        panes.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(panes, padding=4)
        right = ttk.Frame(panes, padding=4)
        panes.add(left, weight=1)
        panes.add(right, weight=1)

        ttk.Label(left, text="Texte clair").pack(anchor=tk.W)
        self.plain_text = tk.Text(left, height=12, wrap=tk.WORD)
        style_text_widget(self.plain_text)
        self.plain_text.pack(fill=tk.BOTH, expand=True)

        ttk.Label(right, text="Texte codé").pack(anchor=tk.W)
        self.coded_text = tk.Text(right, height=12, wrap=tk.WORD)
        style_text_widget(self.coded_text)
        self.coded_text.pack(fill=tk.BOTH, expand=True)

        btns = ttk.Frame(f)
        btns.pack(fill=tk.X, pady=6)
        ttk.Button(btns, text="Encoder →", style="Accent.TButton", command=self._encode).pack(side=tk.LEFT, padx=2)
        ttk.Button(btns, text="← Décoder", command=self._decode).pack(side=tk.LEFT, padx=2)
        ttk.Button(btns, text="Copier codé", command=lambda: self._copy_from(self.coded_text)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(btns, text="Copier clair", command=lambda: self._copy_from(self.plain_text)).pack(
            side=tk.LEFT, padx=2
        )

        self.subst_frame = ttk.LabelFrame(f, text="Substitution simple (non sûre, usage ludique)", padding=6)
        self.subst_map_var = tk.StringVar()
        self._refresh_subst_map_field()
        ttk.Entry(self.subst_frame, textvariable=self.subst_map_var).pack(fill=tk.X, pady=2)
        ttk.Label(
            self.subst_frame,
            text="Format : A=P;B=+;C=\"  (un symbole par lettre) — cassée en minutes par analyse de fréquence",
        ).pack(anchor=tk.W)
        sbtns = ttk.Frame(self.subst_frame)
        sbtns.pack(fill=tk.X, pady=4)
        ttk.Button(sbtns, text="Appliquer map", command=self._apply_subst_map).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbtns, text="Charger…", command=self._import_subst_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbtns, text="Enregistrer", command=self._quick_save_subst).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbtns, text="Enregistrer sous…", command=self._export_subst_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbtns, text="Afficher QR", command=lambda: self._show_qr(self.subst_doc)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(sbtns, text="Sauver QR", command=lambda: self._save_qr(self.subst_doc)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(sbtns, text="Importer QR", command=self._import_subst_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            sbtns,
            text="Kit ZIP",
            command=lambda: self._export_kit(self.subst_doc, "cle-subst.localcrypt.json"),
        ).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbtns, text="Où sont mes clés ?", command=self._open_keys_folder).pack(side=tk.LEFT, padx=2)

        self.poly_frame = ttk.LabelFrame(
            f,
            text="Substitution+ (Vigenère autokey — non sûr, usage ludique)",
            padding=6,
        )
        self.poly_keyword_var = tk.StringVar(value=str(self.poly_doc.get("keyword", "")))
        ttk.Label(self.poly_frame, text="Mot-clé (min. 8 lettres, plus = mieux) :").pack(anchor=tk.W)
        ttk.Entry(self.poly_frame, textvariable=self.poly_keyword_var, show="•").pack(fill=tk.X, pady=2)
        ttk.Label(
            self.poly_frame,
            text="Normalise (sans accents/espaces), autokey Vigenère, groupes de 5. "
            "Chiffrement classique, cassable par analyse : jamais pour un vrai secret (utilisez AES).",
            wraplength=900,
        ).pack(anchor=tk.W)
        pbtns = ttk.Frame(self.poly_frame)
        pbtns.pack(fill=tk.X, pady=4)
        ttk.Button(pbtns, text="Appliquer mot-clé", command=self._apply_poly_keyword).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(pbtns, text="Charger…", command=self._import_poly_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(pbtns, text="Enregistrer", command=self._quick_save_poly).pack(side=tk.LEFT, padx=2)
        ttk.Button(pbtns, text="Enregistrer sous…", command=self._export_poly_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(pbtns, text="Afficher QR", command=lambda: self._show_qr(self.poly_doc)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(pbtns, text="Sauver QR", command=lambda: self._save_qr(self.poly_doc)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(pbtns, text="Importer QR", command=self._import_poly_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            pbtns,
            text="Kit ZIP",
            command=lambda: self._export_kit(self.poly_doc, "cle-poly.localcrypt.json"),
        ).pack(side=tk.LEFT, padx=2)
        ttk.Button(pbtns, text="Où sont mes clés ?", command=self._open_keys_folder).pack(side=tk.LEFT, padx=2)

        self._update_key_panels()

    def _build_aes_tab(self) -> None:
        f = self.tab_aes
        info = ttk.Label(
            f,
            text="Chiffrement AES-256-GCM (Argon2id). Réversible uniquement avec la bonne clé / passphrase. "
            "Passphrase ou clé perdue = données perdues : aucune récupération possible.",
            wraplength=900,
        )
        info.pack(anchor=tk.W, pady=(0, 6))

        keyrow = ttk.Frame(f)
        keyrow.pack(fill=tk.X, pady=2)
        ttk.Label(keyrow, text="Passphrase :").pack(side=tk.LEFT)
        self.passphrase_var = tk.StringVar()
        self.passphrase_entry = ttk.Entry(keyrow, textvariable=self.passphrase_var, show="•", width=40)
        self.passphrase_entry.pack(side=tk.LEFT, padx=6)
        ttk.Button(keyrow, text="Nouvelle clé (passphrase)", command=self._new_aes_pass_key).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(keyrow, text="Nouvelle clé raw", command=self._new_aes_raw_key).pack(side=tk.LEFT, padx=2)

        kbtns = ttk.Frame(f)
        kbtns.pack(fill=tk.X, pady=4)
        ttk.Button(kbtns, text="Charger clé…", command=self._import_aes_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Enregistrer", command=self._quick_save_aes).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Enregistrer sous…", command=self._export_aes_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Afficher QR clé", command=self._show_aes_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Sauver QR clé", command=self._save_aes_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Importer QR clé", command=self._import_aes_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Kit ZIP", command=self._export_aes_kit).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Où sont mes clés ?", command=self._open_keys_folder).pack(side=tk.LEFT, padx=2)

        self.aes_key_label = tk.StringVar(value="Aucune clé AES chargée")
        ttk.Label(f, textvariable=self.aes_key_label).pack(anchor=tk.W, pady=4)

        panes = ttk.Panedwindow(f, orient=tk.HORIZONTAL)
        panes.pack(fill=tk.BOTH, expand=True)
        left = ttk.Frame(panes, padding=4)
        right = ttk.Frame(panes, padding=4)
        panes.add(left, weight=1)
        panes.add(right, weight=1)

        ttk.Label(left, text="Texte clair").pack(anchor=tk.W)
        self.aes_plain = tk.Text(left, height=10, wrap=tk.WORD)
        style_text_widget(self.aes_plain)
        self.aes_plain.pack(fill=tk.BOTH, expand=True)
        ttk.Label(right, text="Ciphertext JSON").pack(anchor=tk.W)
        self.aes_cipher = tk.Text(right, height=10, wrap=tk.WORD)
        style_text_widget(self.aes_cipher)
        self.aes_cipher.pack(fill=tk.BOTH, expand=True)

        abtns = ttk.Frame(f)
        abtns.pack(fill=tk.X, pady=6)
        ttk.Button(abtns, text="Chiffrer texte →", command=self._aes_encrypt_text).pack(side=tk.LEFT, padx=2)
        ttk.Button(abtns, text="← Déchiffrer texte", command=self._aes_decrypt_text).pack(side=tk.LEFT, padx=2)
        ttk.Button(abtns, text="Copier ciphertext", command=lambda: self._copy_from(self.aes_cipher, secret=True)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(abtns, text="Chiffrer fichier…", command=self._aes_encrypt_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(abtns, text="Déchiffrer fichier…", command=self._aes_decrypt_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(abtns, text="Verrouiller session", command=self._lock_aes_session).pack(side=tk.RIGHT, padx=2)

    def _build_keys_tab(self) -> None:
        f = self.tab_keys
        ttk.Label(
            f,
            text="Coffre chiffré (AES-256-GCM + Argon2id) : les clés ne sont lisibles qu'après "
            "le mot de passe maître. Sur le disque = un seul fichier illisible.",
            wraplength=920,
        ).pack(anchor=tk.W, pady=(0, 6))

        self.keys_path_var = tk.StringVar(value=str(vault_path()))
        path_row = ttk.Frame(f)
        path_row.pack(fill=tk.X, pady=4)
        ttk.Label(path_row, text="Conteneur :").pack(side=tk.LEFT)
        ttk.Entry(path_row, textvariable=self.keys_path_var, state="readonly").pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=6
        )
        ttk.Button(path_row, text="Ouvrir le dossier", command=self._open_keys_folder).pack(side=tk.LEFT, padx=2)
        ttk.Button(path_row, text="Rafraîchir", command=self._refresh_keys_list).pack(side=tk.LEFT, padx=2)
        ttk.Button(path_row, text="Verrouiller coffre", command=self._lock_vault).pack(side=tk.LEFT, padx=2)

        list_frame = ttk.Frame(f)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=6)
        self.keys_list = tk.Listbox(list_frame, height=16)
        style_listbox(self.keys_list)
        scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.keys_list.yview)
        self.keys_list.configure(yscrollcommand=scroll.set)
        self.keys_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.keys_list.bind("<Double-Button-1>", lambda _e: self._load_selected_key())
        self._vault_entry_ids = []

        actions = ttk.Frame(f)
        actions.pack(fill=tk.X)
        ttk.Button(actions, text="Charger", command=self._load_selected_key).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="Supprimer du coffre", command=self._delete_selected_vault_key).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(actions, text="Importer JSON → coffre", command=self._import_file_into_vault).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(actions, text="Migrer mes-cles/ → coffre", command=self._migrate_plaintext_keys).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Label(
            actions,
            text="Enregistrer (autres onglets) = dans le coffre · Enregistrer sous = export clair (partage)",
        ).pack(side=tk.LEFT, padx=8)

        self._refresh_keys_list()

    # ----- activity / lock -----

    def _on_activity(self, _event: tk.Event | None = None) -> None:
        self._last_activity = time.monotonic()

    def _start_release_check(self) -> None:
        def worker() -> None:
            info = check_latest()
            self.after(0, lambda: self._apply_release_info(info))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_release_info(self, info: dict[str, Any]) -> None:
        self._release_info = info
        if not info.get("ok") or not info.get("updateAvailable"):
            return
        self.release_msg.set(str(info.get("message") or "Nouvelle version disponible"))
        if not self.release_banner.winfo_ismapped():
            self.release_banner.pack(fill=tk.X, before=self._content_top)

    def _dismiss_release_banner(self) -> None:
        self.release_banner.pack_forget()

    def _open_release_banner(self) -> None:
        url = ""
        if self._release_info:
            url = str(self._release_info.get("releaseUrl") or "")
        if not url:
            open_about(self)
            return
        result = open_release_url(url)
        if not result.get("ok"):
            self._err(f"Lien release refusé : {result.get('error')}")

    def _arm_idle(self) -> None:
        if self._idle_after is not None:
            try:
                self.after_cancel(self._idle_after)
            except Exception:
                pass
        self._idle_after = self.after(30_000, self._check_idle)

    def _check_idle(self) -> None:
        elapsed_ms = (time.monotonic() - self._last_activity) * 1000
        if elapsed_ms >= IDLE_LOCK_MS:
            self._lock_vault(silent=True)
        self._arm_idle()

    def _on_tab_change(self, _event: object | None = None) -> None:
        try:
            tab = self.notebook.tab(self.notebook.select(), "text")
        except Exception:
            tab = ""
        if tab == "Mes clés":
            if not self._ensure_vault_unlocked():
                return
            self._refresh_keys_list()
        else:
            self._lock_aes_session(silent=True)

    def _ensure_vault_unlocked(self) -> bool:
        if self.vault.unlocked:
            return True
        if prompt_reunlock(self, self.vault):
            self._set_status("Coffre déverrouillé")
            self._refresh_keys_list()
            return True
        self._set_status("Coffre verrouillé")
        return False

    def _lock_vault(self, silent: bool = False) -> None:
        self.vault.lock()
        self._lock_aes_session(silent=True)
        # Purge key material from UI/memory
        self.aes_doc = None
        if hasattr(self, "aes_key_label"):
            self.aes_key_label.set("Aucune clé AES chargée")
        self.subst_doc = subst_key_document("exemple", DEFAULT_SUBST_MAP)
        if hasattr(self, "subst_map_var"):
            self._refresh_subst_map_field()
        self.poly_doc = poly_key_document("renforcee", "MOTCLELONGEXEMPLE")
        if hasattr(self, "poly_keyword_var"):
            self.poly_keyword_var.set("")
        if hasattr(self, "keys_list"):
            self.keys_list.delete(0, tk.END)
            self._vault_entry_ids = []
        if not silent:
            self._set_status("Coffre verrouillé")
            messagebox.showinfo(
                "Coffre",
                "Coffre verrouillé. Les clés ne sont plus en mémoire.\n"
                "Il faudra le mot de passe maître pour continuer.",
            )
        else:
            self._set_status("Coffre verrouillé (inactivité)")

    def _open_keys_folder(self) -> None:
        folder = keys_dir()
        open_in_file_manager(folder)
        self._set_status(f"Dossier ouvert : {folder} (fichier {vault_path().name})")

    def _refresh_keys_list(self) -> None:
        if not hasattr(self, "keys_list"):
            return
        if not self._ensure_vault_unlocked():
            return
        self.keys_list.delete(0, tk.END)
        self._vault_entry_ids = []
        try:
            entries = self.vault.list_entries()
        except VaultError as exc:
            self._err(str(exc))
            return
        for entry in entries:
            doc = entry.get("doc") or {}
            label = f"{describe_key(doc)}  ·  {entry.get('filename', '')}"
            self.keys_list.insert(tk.END, label)
            self._vault_entry_ids.append(str(entry.get("id")))
        self.keys_path_var.set(str(vault_path()))
        self._set_status(f"Coffre : {len(self._vault_entry_ids)} clé(s)")

    def _selected_vault_id(self) -> str | None:
        if not self._ensure_vault_unlocked():
            return None
        sel = self.keys_list.curselection()
        if not sel:
            self._err("Sélectionne une clé dans la liste.")
            return None
        return self._vault_entry_ids[int(sel[0])]

    def _load_selected_key(self) -> None:
        entry_id = self._selected_vault_id()
        if entry_id is None:
            return
        entry = self.vault.get_entry(entry_id)
        if not entry:
            self._err("Entrée introuvable.")
            return
        doc = entry.get("doc") or {}
        t = doc.get("type")
        if t == "substitution":
            self.subst_doc = doc
            self._refresh_subst_map_field()
            self.convert_mode.set("Substitution")
            self.notebook.select(self.tab_convert)
            self._set_status("Clé substitution chargée depuis le coffre")
        elif t == "poly-subst":
            self.poly_doc = doc
            self.poly_keyword_var.set(str(doc.get("keyword", "")))
            self.convert_mode.set("Substitution+")
            self.notebook.select(self.tab_convert)
            self._set_status("Clé Substitution+ chargée depuis le coffre")
        elif t == "aes-gcm":
            self.aes_doc = doc
            self.aes_key_label.set(f"Clé « {doc.get('name')} » ({doc.get('kdf')})")
            self.notebook.select(self.tab_aes)
            self._set_status("Clé AES chargée depuis le coffre")
        else:
            self._err(f"Type de clé non géré : {t}")

    def _delete_selected_vault_key(self) -> None:
        entry_id = self._selected_vault_id()
        if entry_id is None:
            return
        if not messagebox.askyesno("Coffre", "Supprimer cette clé du coffre ?"):
            return
        try:
            self.vault.remove_entry(entry_id)
            self._refresh_keys_list()
            self._set_status("Clé supprimée du coffre")
        except VaultError as exc:
            self._err(str(exc))

    def _import_file_into_vault(self) -> None:
        if not self._ensure_vault_unlocked():
            return
        path = self._pick_open_key()
        if not path:
            return
        try:
            doc = load_any_key(Path(path))
            self.vault.upsert_key(doc, filename=Path(path).name)
            self._refresh_keys_list()
            self._set_status(f"Importé dans le coffre : {Path(path).name}")
        except (KeyError_, VaultError) as exc:
            self._err(str(exc))

    def _migrate_plaintext_keys(self) -> None:
        if not self._ensure_vault_unlocked():
            return
        folder = user_keys_dir()
        files = sorted(folder.glob("*.json"))
        if not files:
            messagebox.showinfo("Coffre", f"Aucun JSON trouvé dans\n{folder}")
            return
        if not messagebox.askyesno(
            "Coffre",
            f"Importer {len(files)} fichier(s) de mes-cles/ dans le coffre chiffré ?\n"
            "Tu pourras ensuite supprimer les JSON en clair.",
        ):
            return
        try:
            n = self.vault.import_plaintext_files(files)
            self._refresh_keys_list()
            if messagebox.askyesno(
                "Coffre",
                f"{n} clé(s) importée(s).\nSupprimer les fichiers JSON en clair de mes-cles/ ?",
            ):
                for p in files:
                    p.unlink(missing_ok=True)
            self._set_status(f"Migration : {n} clé(s) dans le coffre")
        except (KeyError_, VaultError, OSError) as exc:
            self._err(str(exc))

    def _after_vault_save(self, name: str) -> None:
        self._refresh_keys_list()
        self._set_status(f"Enregistré dans le coffre : {name}")

    def _quick_save_doc(self, doc: dict[str, Any], suffix: str) -> None:
        if not self._ensure_vault_unlocked():
            return
        name = str(doc.get("name") or "cle")
        fname = safe_filename(name, suffix)
        try:
            self.vault.upsert_key(doc, filename=fname)
            self._after_vault_save(fname)
        except VaultError as exc:
            self._err(str(exc))

    def _save_as_dialog(self, doc: dict[str, Any], default_name: str, patterns: list[tuple[str, str]]) -> None:
        if not messagebox.askyesno(
            "Export en clair",
            "« Enregistrer sous » crée un fichier JSON lisible hors du coffre "
            "(pour partage USB/autre PC).\n\nContinuer ?",
        ):
            return
        path = filedialog.asksaveasfilename(
            initialdir=str(exports_dir()),
            initialfile=default_name,
            defaultextension=Path(default_name).suffix or ".json",
            filetypes=patterns + [("Tous", "*.*")],
        )
        if not path:
            return
        save_json(Path(path), doc)
        self._set_status(f"Export clair → {path}")
        if messagebox.askyesno("LocalCrypt", f"Fichier exporté :\n{path}\n\nOuvrir le dossier ?"):
            open_in_file_manager(Path(path))

    def _pick_open_key(self) -> str:
        return filedialog.askopenfilename(
            initialdir=str(user_keys_dir()),
            filetypes=[
                ("Clés LocalCrypt", "*.json"),
                ("Tous", "*.*"),
            ],
        )

    def _lock_aes_session(self, silent: bool = False) -> None:
        self.passphrase_var.set("")
        if hasattr(self, "aes_plain"):
            self.aes_plain.delete("1.0", tk.END)
            self.aes_cipher.delete("1.0", tk.END)
        if not silent:
            self.status_var.set("Session AES verrouillée (passphrase oubliée)")

    def _on_close(self) -> None:
        self.clipboard_guard.cancel()
        self.vault.lock()
        self._lock_aes_session(silent=True)
        self.destroy()

    # ----- helpers -----

    def _set_status(self, msg: str) -> None:
        self.status_var.set(msg)

    def _err(self, msg: str) -> None:
        messagebox.showerror("LocalCrypt", msg)
        self._set_status(msg)

    def _copy_from(self, widget: tk.Text, *, secret: bool = True) -> None:
        text = widget.get("1.0", tk.END).rstrip("\n")
        if secret:
            self.clipboard_guard.copy_secret(
                text, on_cleared=lambda: self._set_status("Presse-papiers effacé")
            )
            self._set_status("Copié — effacement presse-papiers dans 30 s")
        else:
            self.clipboard_clear()
            self.clipboard_append(text)

    def _update_key_panels(self) -> None:
        mode = self.convert_mode.get()
        self.subst_frame.pack_forget()
        self.poly_frame.pack_forget()
        if mode == "Substitution":
            self.subst_frame.pack(fill=tk.X, pady=4)
        elif mode == "Substitution+":
            self.poly_frame.pack(fill=tk.X, pady=4)

    def _refresh_subst_map_field(self) -> None:
        m = self.subst_doc.get("map") or {}
        parts = [f"{k}={v}" for k, v in m.items()]
        self.subst_map_var.set(";".join(parts))

    def _parse_map_field(self) -> dict[str, str]:
        raw = self.subst_map_var.get().strip()
        mapping: dict[str, str] = {}
        if not raw:
            raise SubstitutionError("Map vide.")
        for part in raw.split(";"):
            part = part.strip()
            if not part:
                continue
            if "=" not in part:
                raise SubstitutionError(f"Entrée invalide : {part!r}")
            k, v = part.split("=", 1)
            mapping[k.strip()] = v
        return mapping

    def _apply_subst_map(self) -> None:
        try:
            mapping = self._parse_map_field()
            self.subst_doc = subst_key_document(self.subst_doc.get("name") or "cle", mapping)
            self._refresh_subst_map_field()
            self._set_status("Map de substitution appliquée")
        except SubstitutionError as exc:
            self._err(str(exc))

    def _apply_poly_keyword(self) -> None:
        try:
            self.poly_doc = poly_key_document(
                self.poly_doc.get("name") or "renforcee",
                self.poly_keyword_var.get(),
                strip_non_letters=bool(self.poly_doc.get("stripNonLetters", True)),
                group_size=int(self.poly_doc.get("groupSize", 5)),
            )
            self.poly_keyword_var.set(str(self.poly_doc["keyword"]))
            self._set_status("Mot-clé Substitution+ appliqué")
        except PolySubstError as exc:
            self._err(str(exc))

    # ----- convert -----

    def _encode(self) -> None:
        text = self.plain_text.get("1.0", tk.END).rstrip("\n")
        mode = self.convert_mode.get()
        try:
            if mode == "Morse":
                out = morse.encode(text)
            elif mode == "Binaire":
                out = binary.encode(text)
            elif mode == "Substitution+":
                self.poly_doc = poly_key_document(
                    self.poly_doc.get("name") or "renforcee",
                    self.poly_keyword_var.get(),
                    strip_non_letters=bool(self.poly_doc.get("stripNonLetters", True)),
                    group_size=int(self.poly_doc.get("groupSize", 5)),
                )
                self.poly_keyword_var.set(str(self.poly_doc["keyword"]))
                out = poly_subst.encode(
                    text,
                    self.poly_doc["keyword"],
                    strip_non_letters=bool(self.poly_doc.get("stripNonLetters", True)),
                    group_size=int(self.poly_doc.get("groupSize", 5)),
                )
            else:
                mapping = self._parse_map_field()
                self.subst_doc = subst_key_document(self.subst_doc.get("name") or "cle", mapping)
                out = substitute.encode(
                    text,
                    self.subst_doc["map"],
                    case_sensitive=bool(self.subst_doc.get("caseSensitive")),
                )
            self.coded_text.delete("1.0", tk.END)
            self.coded_text.insert("1.0", out)
            self._set_status(f"Encodé ({mode})")
        except (ValueError, SubstitutionError, PolySubstError) as exc:
            self._err(str(exc))

    def _decode(self) -> None:
        text = self.coded_text.get("1.0", tk.END).rstrip("\n")
        mode = self.convert_mode.get()
        try:
            if mode == "Morse":
                out = morse.decode(text)
            elif mode == "Binaire":
                out = binary.decode(text)
            elif mode == "Substitution+":
                self.poly_doc = poly_key_document(
                    self.poly_doc.get("name") or "renforcee",
                    self.poly_keyword_var.get(),
                    strip_non_letters=bool(self.poly_doc.get("stripNonLetters", True)),
                    group_size=int(self.poly_doc.get("groupSize", 5)),
                )
                self.poly_keyword_var.set(str(self.poly_doc["keyword"]))
                out = poly_subst.decode(
                    text,
                    self.poly_doc["keyword"],
                    strip_non_letters=bool(self.poly_doc.get("stripNonLetters", True)),
                )
            else:
                mapping = self._parse_map_field()
                self.subst_doc = subst_key_document(self.subst_doc.get("name") or "cle", mapping)
                out = substitute.decode(
                    text,
                    self.subst_doc["map"],
                    case_sensitive=bool(self.subst_doc.get("caseSensitive")),
                )
            self.plain_text.delete("1.0", tk.END)
            self.plain_text.insert("1.0", out)
            self._set_status(f"Décodé ({mode})")
        except (ValueError, SubstitutionError, PolySubstError) as exc:
            self._err(str(exc))

    def _import_subst_json(self) -> None:
        path = self._pick_open_key()
        if not path:
            return
        try:
            self.subst_doc = load_substitution_key(Path(path))
            self._refresh_subst_map_field()
            self._set_status(f"Clé substitution chargée : {Path(path).name}")
        except KeyError_ as exc:
            self._err(str(exc))

    def _quick_save_subst(self) -> None:
        try:
            self._apply_subst_map()
            self._quick_save_doc(self.subst_doc, ".localcrypt.json")
        except Exception:
            return

    def _export_subst_json(self) -> None:
        try:
            self._apply_subst_map()
        except Exception:
            return
        name = safe_filename(str(self.subst_doc.get("name") or "cle-subst"), ".localcrypt.json")
        self._save_as_dialog(
            self.subst_doc,
            name,
            [("Clé LocalCrypt", "*.localcrypt.json"), ("JSON", "*.json")],
        )

    def _import_subst_qr(self) -> None:
        path = filedialog.askopenfilename(
            initialdir=str(exports_dir()),
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp"), ("Tous", "*.*")],
        )
        if not path:
            return
        try:
            doc = image_to_key(Path(path))
            if doc.get("type") != "substitution":
                raise QrShareError("Le QR ne contient pas une clé de substitution.")
            self.subst_doc = doc
            self._refresh_subst_map_field()
            self._set_status("Clé substitution importée depuis QR")
        except (QrShareError, KeyError_, SubstitutionError) as exc:
            self._err(str(exc))

    def _import_poly_json(self) -> None:
        path = self._pick_open_key()
        if not path:
            return
        try:
            self.poly_doc = load_poly_key(Path(path))
            self.poly_keyword_var.set(str(self.poly_doc.get("keyword", "")))
            self._set_status(f"Clé Substitution+ chargée : {Path(path).name}")
        except KeyError_ as exc:
            self._err(str(exc))

    def _quick_save_poly(self) -> None:
        try:
            self._apply_poly_keyword()
            self._quick_save_doc(self.poly_doc, ".localcrypt.json")
        except Exception:
            return

    def _export_poly_json(self) -> None:
        try:
            self._apply_poly_keyword()
        except Exception:
            return
        if not self.poly_doc.get("keyword"):
            return
        name = safe_filename(str(self.poly_doc.get("name") or "cle-poly"), ".localcrypt.json")
        self._save_as_dialog(
            self.poly_doc,
            name,
            [("Clé LocalCrypt", "*.localcrypt.json"), ("JSON", "*.json")],
        )

    def _import_poly_qr(self) -> None:
        path = filedialog.askopenfilename(
            initialdir=str(exports_dir()),
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp"), ("Tous", "*.*")],
        )
        if not path:
            return
        try:
            doc = image_to_key(Path(path))
            if doc.get("type") != "poly-subst":
                raise QrShareError("Le QR ne contient pas une clé Substitution+.")
            self.poly_doc = doc
            self.poly_keyword_var.set(str(doc.get("keyword", "")))
            self._set_status("Clé Substitution+ importée depuis QR")
        except (QrShareError, KeyError_, PolySubstError) as exc:
            self._err(str(exc))

    # ----- AES -----

    def _require_aes_key(self) -> bytes:
        if not self.aes_doc:
            raise AesError("Aucune clé AES chargée.")
        pw = self.passphrase_var.get()
        return aes_crypto.resolve_aes_key(self.aes_doc, pw if self.aes_doc.get("kdf") != "raw" else None)

    def _new_aes_pass_key(self) -> None:
        name = simpledialog.askstring("LocalCrypt", "Nom de la clé :", initialvalue="cle-partage")
        if not name:
            return
        hint = simpledialog.askstring("LocalCrypt", "Indice (sans la passphrase) :", initialvalue="") or ""
        salt = aes_crypto.new_salt()
        self.aes_doc = aes_crypto.make_passphrase_key_doc(name, salt, hint=hint)
        self.aes_key_label.set(f"Clé Argon2id « {name} » — saisissez la passphrase pour chiffrer/déchiffrer")
        self._set_status("Nouvelle clé AES créée — clique Enregistrer pour la retrouver dans Mes clés")

    def _new_aes_raw_key(self) -> None:
        if not messagebox.askyesno(
            "LocalCrypt",
            "Une clé raw contient le secret dans le fichier/QR.\nContinuer ?",
        ):
            return
        name = simpledialog.askstring("LocalCrypt", "Nom de la clé :", initialvalue="cle-raw")
        if not name:
            return
        key = aes_crypto.generate_raw_key()
        self.aes_doc = aes_crypto.make_raw_key_doc(name, key)
        self.aes_key_label.set(f"Clé raw « {name} » — secret dans le fichier/QR")
        self._set_status("Nouvelle clé AES raw — clique Enregistrer pour la sauver dans Mes clés")

    def _import_aes_json(self) -> None:
        path = self._pick_open_key()
        if not path:
            return
        try:
            self.aes_doc = load_aes_key(Path(path))
            name = self.aes_doc.get("name", "?")
            kdf = self.aes_doc.get("kdf")
            self.aes_key_label.set(f"Clé « {name} » ({kdf})")
            if contains_raw_secret(self.aes_doc):
                messagebox.showwarning("LocalCrypt", "Cette clé raw contient le secret.")
            self._set_status(f"Clé AES chargée : {Path(path).name}")
        except KeyError_ as exc:
            self._err(str(exc))

    def _quick_save_aes(self) -> None:
        if not self.aes_doc:
            self._err("Aucune clé AES à enregistrer.")
            return
        suffix = ".localcrypt-aes.json"
        self._quick_save_doc(self.aes_doc, suffix)

    def _export_aes_json(self) -> None:
        if not self.aes_doc:
            self._err("Aucune clé AES à enregistrer.")
            return
        name = safe_filename(str(self.aes_doc.get("name") or "cle-aes"), ".localcrypt-aes.json")
        self._save_as_dialog(
            self.aes_doc,
            name,
            [("Clé AES LocalCrypt", "*.localcrypt-aes.json"), ("JSON", "*.json")],
        )

    def _show_aes_qr(self) -> None:
        if not self.aes_doc:
            self._err("Aucune clé AES.")
            return
        self._show_qr(self.aes_doc)

    def _save_aes_qr(self) -> None:
        if not self.aes_doc:
            self._err("Aucune clé AES.")
            return
        self._save_qr(self.aes_doc)

    def _import_aes_qr(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp"), ("Tous", "*.*")])
        if not path:
            return
        try:
            doc = image_to_key(Path(path))
            if doc.get("type") != "aes-gcm":
                raise QrShareError("Le QR ne contient pas une clé AES.")
            self.aes_doc = doc
            self.aes_key_label.set(f"Clé « {doc.get('name')} » ({doc.get('kdf')})")
            if contains_raw_secret(doc):
                messagebox.showwarning("LocalCrypt", "Ce QR contient le secret (clé raw).")
            self._set_status("Clé AES importée depuis QR")
        except (QrShareError, KeyError_) as exc:
            self._err(str(exc))

    def _export_aes_kit(self) -> None:
        if not self.aes_doc:
            self._err("Aucune clé AES.")
            return
        self._export_kit(self.aes_doc, "cle.localcrypt-aes.json")

    def _aes_encrypt_text(self) -> None:
        try:
            key = self._require_aes_key()
            text = self.aes_plain.get("1.0", tk.END).rstrip("\n")
            payload = aes_crypto.encrypt_text(text, key, key_ref=str(self.aes_doc.get("name", "")))
            self.aes_cipher.delete("1.0", tk.END)
            self.aes_cipher.insert("1.0", json.dumps(payload, ensure_ascii=False, indent=2))
            self._set_status("Texte chiffré (AES-GCM)")
        except AesError as exc:
            self._err(str(exc))

    def _aes_decrypt_text(self) -> None:
        try:
            key = self._require_aes_key()
            raw = self.aes_cipher.get("1.0", tk.END).strip()
            payload = json.loads(raw)
            text = aes_crypto.decrypt_text(payload, key)
            self.aes_plain.delete("1.0", tk.END)
            self.aes_plain.insert("1.0", text)
            self._set_status("Texte déchiffré (AES-GCM)")
        except (AesError, json.JSONDecodeError, KeyError) as exc:
            self._err(str(exc) if not isinstance(exc, json.JSONDecodeError) else "JSON ciphertext invalide.")

    def _aes_encrypt_file(self) -> None:
        try:
            key = self._require_aes_key()
        except AesError as exc:
            self._err(str(exc))
            return
        src = filedialog.askopenfilename(title="Fichier à chiffrer")
        if not src:
            return
        dest = filedialog.asksaveasfilename(
            title="Enregistrer le fichier chiffré",
            defaultextension=".localcrypt.enc",
            filetypes=[("LocalCrypt enc", "*.localcrypt.enc"), ("JSON", "*.json")],
        )
        if not dest:
            return
        try:
            aes_crypto.encrypt_file(
                Path(src), Path(dest), key, key_ref=str(self.aes_doc.get("name", ""))
            )
            self._set_status(f"Fichier chiffré → {Path(dest).name}")
        except AesError as exc:
            self._err(str(exc))

    def _aes_decrypt_file(self) -> None:
        try:
            key = self._require_aes_key()
        except AesError as exc:
            self._err(str(exc))
            return
        src = filedialog.askopenfilename(
            title="Fichier chiffré",
            filetypes=[("LocalCrypt enc", "*.localcrypt.enc"), ("JSON", "*.json"), ("Tous", "*.*")],
        )
        if not src:
            return
        dest = filedialog.asksaveasfilename(title="Enregistrer le fichier déchiffré")
        if not dest:
            return
        try:
            name = aes_crypto.decrypt_file(Path(src), Path(dest), key)
            self._set_status(f"Fichier déchiffré ({name})")
        except AesError as exc:
            self._err(str(exc))

    # ----- QR / kit -----

    def _show_qr(self, doc: dict[str, Any]) -> None:
        try:
            if contains_raw_secret(doc):
                messagebox.showwarning(
                    "LocalCrypt",
                    "Ce QR contient le secret — ne le photographiez pas en public.",
                )
            img = payload_to_qr_image(doc)
        except QrShareError as exc:
            self._err(str(exc))
            return
        win = tk.Toplevel(self)
        win.title("QR LocalCrypt")
        photo = ImageTk.PhotoImage(img)
        win._photo = photo  # noqa: SLF001 — keep ref
        ttk.Label(win, image=photo).pack(padx=12, pady=12)
        ttk.Button(win, text="Fermer", command=win.destroy).pack(pady=8)

    def _save_qr(self, doc: dict[str, Any]) -> None:
        try:
            default = safe_filename(str(doc.get("name") or "cle"), ".png")
            path = filedialog.asksaveasfilename(
                initialdir=str(exports_dir()),
                initialfile=default,
                defaultextension=".png",
                filetypes=[("PNG", "*.png")],
            )
            if not path:
                return
            if contains_raw_secret(doc):
                messagebox.showwarning(
                    "LocalCrypt",
                    "Ce QR contient le secret — ne le photographiez pas en public.",
                )
            save_qr_png(doc, Path(path))
            self._set_status(f"QR enregistré : {path}")
            if messagebox.askyesno("LocalCrypt", f"QR sauvé :\n{path}\n\nOuvrir le dossier ?"):
                open_in_file_manager(Path(path))
        except QrShareError as exc:
            self._err(str(exc))

    def _export_kit(self, doc: dict[str, Any], key_filename: str) -> None:
        default = safe_filename(str(doc.get("name") or "kit"), ".zip")
        path = filedialog.asksaveasfilename(
            initialdir=str(exports_dir()),
            initialfile=default,
            defaultextension=".zip",
            filetypes=[("Kit ZIP", "*.zip")],
        )
        if not path:
            return
        try:
            export_share_kit(Path(path), doc, key_filename=key_filename)
            self._set_status(f"Kit exporté : {path}")
            if messagebox.askyesno("LocalCrypt", f"Kit sauvé :\n{path}\n\nOuvrir le dossier ?"):
                open_in_file_manager(Path(path))
        except Exception as exc:
            self._err(str(exc))


def main() -> None:
    from localcrypt.about_dialog import run_legal_gate

    bootstrap = tk.Tk()
    bootstrap.withdraw()
    if not run_legal_gate(bootstrap):
        bootstrap.destroy()
        return
    vault = SecureVault()
    if not run_vault_gate(bootstrap, vault):
        bootstrap.destroy()
        return
    bootstrap.destroy()
    app = LocalCryptApp(vault)
    app.mainloop()


if __name__ == "__main__":
    main()
