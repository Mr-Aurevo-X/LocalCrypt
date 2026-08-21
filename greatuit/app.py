"""Interface Tkinter française — Greatuit."""

from __future__ import annotations

import json
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any

from PIL import ImageTk

from greatuit import __version__
from greatuit import aes_crypto, binary, morse, poly_subst, substitute
from greatuit.aes_crypto import AesError
from greatuit.clipboard_guard import ClipboardGuard
from greatuit.keys import KeyError_, load_aes_key, load_poly_key, load_substitution_key, save_json
from greatuit.poly_subst import PolySubstError
from greatuit.poly_subst import key_document as poly_key_document
from greatuit.qr_share import QrShareError, contains_raw_secret, image_to_key, payload_to_qr_image, save_qr_png
from greatuit.share_kit import export_share_kit
from greatuit.substitute import SubstitutionError
from greatuit.substitute import key_document as subst_key_document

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


class GreatuitApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Greatuit {__version__}")
        self.geometry("960x640")
        self.minsize(800, 520)

        self.clipboard_guard = ClipboardGuard(self, delay_ms=30_000)
        self.subst_doc: dict[str, Any] = subst_key_document("exemple", DEFAULT_SUBST_MAP)
        self.poly_doc: dict[str, Any] = poly_key_document(
            "renforcee", "MOTCLELONGEXEMPLE"
        )
        self.aes_doc: dict[str, Any] | None = None
        self._last_activity = time.monotonic()
        self._idle_after: str | None = None

        self._build()
        self._arm_idle()
        self.bind_all("<Key>", self._on_activity)
        self.bind_all("<Button>", self._on_activity)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build(self) -> None:
        top = ttk.Frame(self, padding=8)
        top.pack(fill=tk.BOTH, expand=True)

        self.notebook = ttk.Notebook(top)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)

        self.tab_convert = ttk.Frame(self.notebook, padding=8)
        self.tab_aes = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_convert, text="Convertir (codage)")
        self.notebook.add(self.tab_aes, text="AES (chiffrement)")

        self._build_convert_tab()
        self._build_aes_tab()

        status = ttk.Frame(self, padding=(8, 4))
        status.pack(fill=tk.X)
        self.status_var = tk.StringVar(value="Local — aucune connexion réseau")
        ttk.Label(status, textvariable=self.status_var).pack(side=tk.LEFT)
        ttk.Label(status, text="Greatuit · 100 % local").pack(side=tk.RIGHT)

    def _build_convert_tab(self) -> None:
        f = self.tab_convert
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
        self.plain_text.pack(fill=tk.BOTH, expand=True)

        ttk.Label(right, text="Texte codé").pack(anchor=tk.W)
        self.coded_text = tk.Text(right, height=12, wrap=tk.WORD)
        self.coded_text.pack(fill=tk.BOTH, expand=True)

        btns = ttk.Frame(f)
        btns.pack(fill=tk.X, pady=6)
        ttk.Button(btns, text="Encoder →", command=self._encode).pack(side=tk.LEFT, padx=2)
        ttk.Button(btns, text="← Décoder", command=self._decode).pack(side=tk.LEFT, padx=2)
        ttk.Button(btns, text="Copier codé", command=lambda: self._copy_from(self.coded_text)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(btns, text="Copier clair", command=lambda: self._copy_from(self.plain_text)).pack(
            side=tk.LEFT, padx=2
        )

        self.subst_frame = ttk.LabelFrame(f, text="Clé de substitution (codage simple)", padding=6)
        self.subst_map_var = tk.StringVar()
        self._refresh_subst_map_field()
        ttk.Entry(self.subst_frame, textvariable=self.subst_map_var).pack(fill=tk.X, pady=2)
        ttk.Label(
            self.subst_frame,
            text="Format : A=P;B=+;C=\"  (un symbole par lettre) — faible face à l’analyse",
        ).pack(anchor=tk.W)
        sbtns = ttk.Frame(self.subst_frame)
        sbtns.pack(fill=tk.X, pady=4)
        ttk.Button(sbtns, text="Appliquer map", command=self._apply_subst_map).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbtns, text="Importer JSON", command=self._import_subst_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbtns, text="Exporter JSON", command=self._export_subst_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(sbtns, text="Afficher QR", command=lambda: self._show_qr(self.subst_doc)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(sbtns, text="Sauver QR", command=lambda: self._save_qr(self.subst_doc)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(sbtns, text="Importer QR", command=self._import_subst_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            sbtns,
            text="Exporter kit",
            command=lambda: self._export_kit(self.subst_doc, "cle-subst.greatuit.json"),
        ).pack(side=tk.LEFT, padx=2)

        self.poly_frame = ttk.LabelFrame(
            f,
            text="Substitution+ (polyalphabétique autokey — niveau moyen+)",
            padding=6,
        )
        self.poly_keyword_var = tk.StringVar(value=str(self.poly_doc.get("keyword", "")))
        ttk.Label(self.poly_frame, text="Mot-clé (min. 8 lettres, plus = mieux) :").pack(anchor=tk.W)
        ttk.Entry(self.poly_frame, textvariable=self.poly_keyword_var, show="•").pack(fill=tk.X, pady=2)
        ttk.Label(
            self.poly_frame,
            text="Normalise (sans accents/espaces), autokey Vigenère, groupes de 5. "
            "Pas inviolable — pour un secret réel → AES.",
            wraplength=900,
        ).pack(anchor=tk.W)
        pbtns = ttk.Frame(self.poly_frame)
        pbtns.pack(fill=tk.X, pady=4)
        ttk.Button(pbtns, text="Appliquer mot-clé", command=self._apply_poly_keyword).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(pbtns, text="Importer JSON", command=self._import_poly_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(pbtns, text="Exporter JSON", command=self._export_poly_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(pbtns, text="Afficher QR", command=lambda: self._show_qr(self.poly_doc)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(pbtns, text="Sauver QR", command=lambda: self._save_qr(self.poly_doc)).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(pbtns, text="Importer QR", command=self._import_poly_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            pbtns,
            text="Exporter kit",
            command=lambda: self._export_kit(self.poly_doc, "cle-poly.greatuit.json"),
        ).pack(side=tk.LEFT, padx=2)

        self._update_key_panels()

    def _build_aes_tab(self) -> None:
        f = self.tab_aes
        info = ttk.Label(
            f,
            text="Chiffrement AES-256-GCM (Argon2id). Réversible uniquement avec la bonne clé / passphrase.",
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
        ttk.Button(kbtns, text="Importer clé JSON", command=self._import_aes_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Exporter clé JSON", command=self._export_aes_json).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Afficher QR clé", command=self._show_aes_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Sauver QR clé", command=self._save_aes_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Importer QR clé", command=self._import_aes_qr).pack(side=tk.LEFT, padx=2)
        ttk.Button(kbtns, text="Exporter kit", command=self._export_aes_kit).pack(side=tk.LEFT, padx=2)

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
        self.aes_plain.pack(fill=tk.BOTH, expand=True)
        ttk.Label(right, text="Ciphertext JSON").pack(anchor=tk.W)
        self.aes_cipher = tk.Text(right, height=10, wrap=tk.WORD)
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

    # ----- activity / lock -----

    def _on_activity(self, _event: tk.Event | None = None) -> None:
        self._last_activity = time.monotonic()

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
            self._lock_aes_session(silent=True)
        self._arm_idle()

    def _on_tab_change(self, _event: object | None = None) -> None:
        self._lock_aes_session(silent=True)

    def _lock_aes_session(self, silent: bool = False) -> None:
        self.passphrase_var.set("")
        if hasattr(self, "aes_plain"):
            self.aes_plain.delete("1.0", tk.END)
            self.aes_cipher.delete("1.0", tk.END)
        if not silent:
            self.status_var.set("Session AES verrouillée (passphrase oubliée)")
        else:
            self.status_var.set("Local — aucune connexion réseau · session AES verrouillée")

    def _on_close(self) -> None:
        self.clipboard_guard.cancel()
        self._lock_aes_session(silent=True)
        self.destroy()

    # ----- helpers -----

    def _set_status(self, msg: str) -> None:
        self.status_var.set(msg)

    def _err(self, msg: str) -> None:
        messagebox.showerror("Greatuit", msg)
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
        path = filedialog.askopenfilename(filetypes=[("Clé Greatuit", "*.json"), ("Tous", "*.*")])
        if not path:
            return
        try:
            self.subst_doc = load_substitution_key(Path(path))
            self._refresh_subst_map_field()
            self._set_status(f"Clé substitution importée : {self.subst_doc.get('name')}")
        except KeyError_ as exc:
            self._err(str(exc))

    def _export_subst_json(self) -> None:
        try:
            self._apply_subst_map()
        except Exception:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".greatuit.json",
            filetypes=[("Clé Greatuit", "*.greatuit.json"), ("JSON", "*.json")],
        )
        if not path:
            return
        save_json(Path(path), self.subst_doc)
        self._set_status("Clé substitution exportée")

    def _import_subst_qr(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp"), ("Tous", "*.*")])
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
        path = filedialog.askopenfilename(filetypes=[("Clé Greatuit", "*.json"), ("Tous", "*.*")])
        if not path:
            return
        try:
            self.poly_doc = load_poly_key(Path(path))
            self.poly_keyword_var.set(str(self.poly_doc.get("keyword", "")))
            self._set_status(f"Clé Substitution+ importée : {self.poly_doc.get('name')}")
        except KeyError_ as exc:
            self._err(str(exc))

    def _export_poly_json(self) -> None:
        try:
            self._apply_poly_keyword()
        except Exception:
            return
        if not self.poly_doc.get("keyword"):
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".greatuit.json",
            filetypes=[("Clé Greatuit", "*.greatuit.json"), ("JSON", "*.json")],
        )
        if not path:
            return
        save_json(Path(path), self.poly_doc)
        self._set_status("Clé Substitution+ exportée")

    def _import_poly_qr(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp"), ("Tous", "*.*")])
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
        name = simpledialog.askstring("Greatuit", "Nom de la clé :", initialvalue="cle-partage")
        if not name:
            return
        hint = simpledialog.askstring("Greatuit", "Indice (sans la passphrase) :", initialvalue="") or ""
        salt = aes_crypto.new_salt()
        self.aes_doc = aes_crypto.make_passphrase_key_doc(name, salt, hint=hint)
        self.aes_key_label.set(f"Clé Argon2id « {name} » — saisissez la passphrase pour chiffrer/déchiffrer")
        self._set_status("Nouvelle clé AES (passphrase) créée — exportez-la pour la partager")

    def _new_aes_raw_key(self) -> None:
        if not messagebox.askyesno(
            "Greatuit",
            "Une clé raw contient le secret dans le fichier/QR.\nContinuer ?",
        ):
            return
        name = simpledialog.askstring("Greatuit", "Nom de la clé :", initialvalue="cle-raw")
        if not name:
            return
        key = aes_crypto.generate_raw_key()
        self.aes_doc = aes_crypto.make_raw_key_doc(name, key)
        self.aes_key_label.set(f"Clé raw « {name} » — secret dans le fichier/QR")
        self._set_status("Nouvelle clé AES raw créée")

    def _import_aes_json(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Clé AES", "*.json"), ("Tous", "*.*")])
        if not path:
            return
        try:
            self.aes_doc = load_aes_key(Path(path))
            name = self.aes_doc.get("name", "?")
            kdf = self.aes_doc.get("kdf")
            self.aes_key_label.set(f"Clé « {name} » ({kdf})")
            if contains_raw_secret(self.aes_doc):
                messagebox.showwarning("Greatuit", "Cette clé raw contient le secret.")
            self._set_status("Clé AES importée")
        except KeyError_ as exc:
            self._err(str(exc))

    def _export_aes_json(self) -> None:
        if not self.aes_doc:
            self._err("Aucune clé AES à exporter.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".greatuit-aes.json",
            filetypes=[("Clé AES Greatuit", "*.greatuit-aes.json"), ("JSON", "*.json")],
        )
        if not path:
            return
        save_json(Path(path), self.aes_doc)
        self._set_status("Clé AES exportée")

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
                messagebox.showwarning("Greatuit", "Ce QR contient le secret (clé raw).")
            self._set_status("Clé AES importée depuis QR")
        except (QrShareError, KeyError_) as exc:
            self._err(str(exc))

    def _export_aes_kit(self) -> None:
        if not self.aes_doc:
            self._err("Aucune clé AES.")
            return
        self._export_kit(self.aes_doc, "cle.greatuit-aes.json")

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
            defaultextension=".greatuit.enc",
            filetypes=[("Greatuit enc", "*.greatuit.enc"), ("JSON", "*.json")],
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
            filetypes=[("Greatuit enc", "*.greatuit.enc"), ("JSON", "*.json"), ("Tous", "*.*")],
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
                    "Greatuit",
                    "Ce QR contient le secret — ne le photographiez pas en public.",
                )
            img = payload_to_qr_image(doc)
        except QrShareError as exc:
            self._err(str(exc))
            return
        win = tk.Toplevel(self)
        win.title("QR Greatuit")
        photo = ImageTk.PhotoImage(img)
        win._photo = photo  # noqa: SLF001 — keep ref
        ttk.Label(win, image=photo).pack(padx=12, pady=12)
        ttk.Button(win, text="Fermer", command=win.destroy).pack(pady=8)

    def _save_qr(self, doc: dict[str, Any]) -> None:
        try:
            path = filedialog.asksaveasfilename(
                defaultextension=".png", filetypes=[("PNG", "*.png")]
            )
            if not path:
                return
            if contains_raw_secret(doc):
                messagebox.showwarning(
                    "Greatuit",
                    "Ce QR contient le secret — ne le photographiez pas en public.",
                )
            save_qr_png(doc, Path(path))
            self._set_status(f"QR enregistré : {Path(path).name}")
        except QrShareError as exc:
            self._err(str(exc))

    def _export_kit(self, doc: dict[str, Any], key_filename: str) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".zip",
            filetypes=[("Kit ZIP", "*.zip")],
        )
        if not path:
            return
        try:
            export_share_kit(Path(path), doc, key_filename=key_filename)
            self._set_status(f"Kit exporté : {Path(path).name}")
        except Exception as exc:
            self._err(str(exc))


def main() -> None:
    app = GreatuitApp()
    app.mainloop()


if __name__ == "__main__":
    main()
