# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Bridge between the web interface (ui/) and the LocalCrypt core.

Every public method of :class:`Api` can be called from JavaScript (pywebview js_api), so
all state lives in private attributes: pywebview would otherwise expose the methods of
any public object attribute too. Key material (raw AES keys, salts, derived keys, the
vault) stays in Python; the interface only ever receives labels, the user's own text,
and the results it asked for. Errors come back as ``{"ok": False, "error": ...}`` and
are never logged.
"""

from __future__ import annotations

import base64
import io
import json
import threading
import time
from pathlib import Path
from typing import Any, Callable, Protocol

from localcrypt import APP_NAME, BUILD_ORIGIN, SOURCE_URL, __version__, aes_crypto, binary, morse, poly_subst, substitute
from localcrypt.aes_crypto import AesError
from localcrypt.clipboard import ClipboardError, ClipboardGuard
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
from localcrypt.legal_accept import LEGAL_VERSION, is_legal_accepted, mark_legal_accepted
from localcrypt.paths import exports_dir, keys_dir, open_in_file_manager, resource_root, user_keys_dir
from localcrypt.poly_subst import PolySubstError
from localcrypt.poly_subst import key_document as poly_key_document
from localcrypt.qr_share import QrShareError, contains_raw_secret, image_to_key, payload_to_qr_image, save_qr_png
from localcrypt.release_notice import (
    SettingsUnreadable,
    check_latest,
    is_github_update_check_enabled,
    open_release_url,
    read_local_version,
    set_github_update_check,
    set_suite_language,
    suite_language,
)
from localcrypt.messages import translate
from localcrypt.share_kit import export_share_kit
from localcrypt.substitute import SubstitutionError
from localcrypt.substitute import key_document as subst_key_document
from localcrypt.support import copy_crypto_address, list_crypto_donations, open_source_url, open_support
from localcrypt.vault import MIN_MASTER_LEN, SecureVault, VaultError, vault_path
from localcrypt.window_chrome import WindowChromeMixin

IDLE_LOCK_S = 5 * 60
CLIPBOARD_CLEAR_S = 30

DEFAULT_SUBST_MAP = {
    "A": "P", "B": "+", "C": '"', "D": "9", "E": "%", "F": "W", "G": "3", "H": "#", "I": "!",
    "J": "7", "K": "*", "L": "Q", "M": ":", "N": "8", "O": "@", "P": "A", "Q": "L", "R": "&",
    "S": "?", "T": "5", "U": "=", "V": "X", "W": "F", "X": "V", "Y": ")", "Z": "(",
}  # fmt: skip
DEFAULT_POLY_NAME = "renforcee"
DEFAULT_POLY_KEYWORD = "MOTCLELONGEXEMPLE"

# The legal documents the interface may ask for, by file name.
LEGAL_DOCS = tuple(
    f"{doc}.{lang}.md" for doc in ("terms", "privacy", "localcrypt", "mentions", "notices") for lang in ("fr", "en")
)

KEY_FILE_TYPES = ("Clés LocalCrypt (*.json)", "Tous les fichiers (*.*)")
IMAGE_FILE_TYPES = ("Images (*.png;*.jpg;*.jpeg;*.bmp)", "Tous les fichiers (*.*)")
KINDS = {"aes": "aes-gcm", "subst": "substitution", "poly": "poly-subst"}
_KIND_OF_TYPE = {v: k for k, v in KINDS.items()}
_KIND_LABEL = {"aes": "AES", "subst": "substitution", "poly": "Substitution+"}
_VAULT_SUFFIX = {"aes": ".localcrypt-aes.json", "subst": ".localcrypt.json", "poly": ".localcrypt.json"}
_KIT_FILENAME = {
    "aes": "cle.localcrypt-aes.json",
    "subst": "cle-subst.localcrypt.json",
    "poly": "cle-poly.localcrypt.json",
}

# Errors the core raises on bad input: their messages are written for the user.
_USER_ERRORS = (
    AesError,
    KeyError_,
    VaultError,
    SubstitutionError,
    PolySubstError,
    QrShareError,
    ClipboardError,
    ValueError,
)


class Dialogs(Protocol):
    def open_file(self, title: str, file_types: tuple[str, ...], directory: Path | None) -> Path | None: ...

    def save_file(
        self, title: str, filename: str, file_types: tuple[str, ...], directory: Path | None
    ) -> Path | None: ...


class WebviewDialogs:
    """Native file dialogs of the pywebview window."""

    def __init__(self) -> None:
        self._window: Any = None

    def attach(self, window: Any) -> None:
        self._window = window

    def open_file(self, title: str, file_types: tuple[str, ...], directory: Path | None) -> Path | None:
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            directory=str(directory or ""),
            allow_multiple=False,
            file_types=file_types,
        )
        return Path(result[0]) if result else None

    def save_file(
        self, title: str, filename: str, file_types: tuple[str, ...], directory: Path | None
    ) -> Path | None:
        import webview

        result = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            directory=str(directory or ""),
            save_filename=filename,
            file_types=file_types,
        )
        if not result:
            return None
        return Path(result if isinstance(result, str) else result[0])


_MAP_ESCAPED = "\\;="


def _escape_map_part(text: str) -> str:
    """Escapes what the table text uses as separators, and the spaces that parsing would trim."""
    out = []
    for i, ch in enumerate(text):
        edge = ch.isspace() and (i == 0 or i == len(text) - 1)
        out.append("\\" + ch if ch in _MAP_ESCAPED or edge else ch)
    return "".join(out)


def _map_to_text(mapping: dict[str, str]) -> str:
    return ";".join(f"{_escape_map_part(k)}={_escape_map_part(v)}" for k, v in mapping.items())


def _split_map_text(raw: str) -> list[list[tuple[str, bool]]]:
    """The entries of a table text, each a list of (character, escaped) pairs."""
    parts: list[list[tuple[str, bool]]] = [[]]
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\\" and i + 1 < len(raw) and (raw[i + 1] in _MAP_ESCAPED or raw[i + 1].isspace()):
            parts[-1].append((raw[i + 1], True))
            i += 2
            continue
        if ch == ";":
            parts.append([])
        else:
            parts[-1].append((ch, False))
        i += 1
    return parts


def _trim_map_part(chars: list[tuple[str, bool]]) -> list[tuple[str, bool]]:
    while chars and chars[0][0].isspace() and not chars[0][1]:
        chars = chars[1:]
    while chars and chars[-1][0].isspace() and not chars[-1][1]:
        chars = chars[:-1]
    return chars


def _parse_map_text(raw: str) -> dict[str, str]:
    if not (raw or "").strip():
        raise SubstitutionError("Map vide.")
    mapping: dict[str, str] = {}
    for chars in _split_map_text(raw):
        chars = _trim_map_part(chars)
        if not chars:
            continue
        cut = next((n for n, (ch, escaped) in enumerate(chars) if ch == "=" and not escaped), None)
        if cut is None:
            raise SubstitutionError(f"Entrée invalide : {''.join(ch for ch, _ in chars)!r}")
        key = "".join(ch for ch, _ in _trim_map_part(chars[:cut]))
        mapping[key] = "".join(ch for ch, _ in chars[cut + 1 :])
    return mapping


def _png_data_url(doc: dict[str, Any]) -> str:
    buf = io.BytesIO()
    payload_to_qr_image(doc).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


class Api(WindowChromeMixin):
    """Methods called by ui/app.js. Every one returns a JSON-serialisable dict."""

    def __init__(
        self,
        *,
        vault: SecureVault | None = None,
        dialogs: Dialogs | None = None,
        clipboard: ClipboardGuard | None = None,
        notify: Callable[[str, dict[str, Any]], None] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._vault = vault or SecureVault()
        self._dialogs: Dialogs = dialogs or WebviewDialogs()
        self._clipboard = clipboard or ClipboardGuard(CLIPBOARD_CLEAR_S)
        self._notify = notify or (lambda _event, _data: None)
        self._clock = clock
        self._lock = threading.RLock()
        self._lang = suite_language()
        self._last_activity = clock()
        self._last_export: Path | None = None
        self._migrated: list[Path] = []
        self._aes_doc: dict[str, Any] | None = None
        self._subst_doc: dict[str, Any] = {}
        self._poly_doc: dict[str, Any] = {}
        self._reset_docs()

    # ----- plumbing (private: not callable from the interface) -----

    def _dialog_open_file(self, title: str, file_types: tuple[str, ...], directory: Path | None) -> Path | None:
        return self._dialogs.open_file(self._t(title), tuple(self._t(t) for t in file_types), directory)

    def _dialog_save_file(
        self, title: str, filename: str, file_types: tuple[str, ...], directory: Path | None
    ) -> Path | None:
        return self._dialogs.save_file(self._t(title), filename, tuple(self._t(t) for t in file_types), directory)

    def _reset_docs(self) -> None:
        self._aes_doc = None
        self._subst_doc = subst_key_document("exemple", DEFAULT_SUBST_MAP)
        self._poly_doc = poly_key_document(DEFAULT_POLY_NAME, DEFAULT_POLY_KEYWORD)

    def _call(self, fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        with self._lock:
            self._last_activity = self._clock()
            try:
                result = fn()
            except json.JSONDecodeError:
                error = "JSON invalide."
            except SettingsUnreadable:
                error = "Réglages partagés illisibles : le fichier n'a pas été modifié."
            except _USER_ERRORS as exc:
                error = str(exc) or exc.__class__.__name__
            except OSError as exc:
                error = f"Erreur fichier : {exc.strerror or exc.__class__.__name__}"
            except Exception as exc:  # noqa: BLE001 - never let a traceback reach the logs
                error = f"Erreur inattendue ({exc.__class__.__name__})."
            else:
                return {"ok": True, **result}
            return {"ok": False, "error": self._t(error)}

    def _t(self, text: str) -> str:
        """The text in the interface language (French messages of the core translated)."""
        return translate(text, self._lang)

    def _require_unlocked(self) -> None:
        if not self._vault.unlocked:
            raise VaultError("Coffre verrouillé.")

    def _doc(self, kind: str) -> dict[str, Any]:
        if kind == "aes":
            if not self._aes_doc:
                raise AesError("Aucune clé AES chargée.")
            return self._aes_doc
        if kind == "subst":
            return self._subst_doc
        if kind == "poly":
            return self._poly_doc
        raise ValueError(f"Type de clé inconnu : {kind!r}")

    def _set_doc(self, kind: str, doc: dict[str, Any]) -> None:
        if KINDS.get(kind) != doc.get("type"):
            raise KeyError_(f"Ce n'est pas une clé {_KIND_LABEL.get(kind, kind)}.")
        if kind == "aes":
            self._aes_doc = doc
        elif kind == "subst":
            self._subst_doc = doc
        else:
            self._poly_doc = doc

    def _aes_public(self) -> dict[str, Any] | None:
        doc = self._aes_doc
        if not doc:
            return None
        return {
            "name": str(doc.get("name") or ""),
            "kdf": str(doc.get("kdf") or ""),
            "hint": str(doc.get("hint") or ""),
            "raw": contains_raw_secret(doc),
        }

    def _state(self) -> dict[str, Any]:
        """What the interface may show about the keys in use: never AES key material."""
        return {
            "aes": self._aes_public(),
            "subst": {
                "name": str(self._subst_doc.get("name") or ""),
                "map": _map_to_text(self._subst_doc.get("map") or {}),
            },
            "poly": {
                "name": str(self._poly_doc.get("name") or ""),
                "keyword": str(self._poly_doc.get("keyword") or ""),
            },
        }

    def _aes_key(self, passphrase: str) -> bytes:
        doc = self._doc("aes")
        return aes_crypto.resolve_aes_key(doc, None if doc.get("kdf") == "raw" else passphrase)

    def _apply_subst(self, map_text: str) -> None:
        mapping = _parse_map_text(map_text)
        self._subst_doc = subst_key_document(
            self._subst_doc.get("name") or "cle", mapping, case_sensitive=bool(self._subst_doc.get("caseSensitive"))
        )

    def _apply_poly(self, keyword: str) -> None:
        self._poly_doc = poly_key_document(
            self._poly_doc.get("name") or DEFAULT_POLY_NAME,
            keyword,
            strip_non_letters=bool(self._poly_doc.get("stripNonLetters", True)),
            group_size=int(self._poly_doc.get("groupSize", 5)),
        )

    def _remember_export(self, path: Path) -> dict[str, Any]:
        self._last_export = path
        return {"path": str(path), "name": path.name}

    def _lock_now(self, reason: str) -> None:
        self._vault.lock()
        self._reset_docs()
        self._migrated = []
        self._notify("locked", {"reason": reason})

    def _idle_tick(self) -> bool:
        """Lock the vault after IDLE_LOCK_S without activity. True if it locked."""
        with self._lock:
            if self._vault.unlocked and self._clock() - self._last_activity >= IDLE_LOCK_S:
                self._lock_now("idle")
                return True
        return False

    def _run_idle_watch(self, stop: threading.Event, every_s: float = 15.0) -> None:
        while not stop.wait(every_s):
            self._idle_tick()

    def _shutdown(self) -> None:
        with self._lock:
            self._clipboard.cancel()
            self._vault.lock()
            self._reset_docs()

    # ----- start-up, legal terms, vault -----

    def bootstrap(self) -> dict[str, Any]:
        return self._call(
            lambda: {
                "appName": APP_NAME,
                "buildOrigin": BUILD_ORIGIN,
                "version": read_local_version() or f"v{__version__}",
                "legalVersion": LEGAL_VERSION,
                "legalAccepted": is_legal_accepted(),
                "vaultExists": self._vault.exists(),
                "vaultUnlocked": self._vault.unlocked,
                "vaultFile": vault_path().name,
                "minMasterLen": MIN_MASTER_LEN,
                "idleLockMinutes": IDLE_LOCK_S // 60,
                "clipboardClearSeconds": CLIPBOARD_CLEAR_S,
                "sourceUrl": SOURCE_URL,
                "updateCheck": is_github_update_check_enabled(),
                "language": self._lang,
            }
        )

    def legal_text(self, name: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            if name not in LEGAL_DOCS:
                raise ValueError("Document inconnu.")
            path = resource_root() / "legal" / name
            return {"name": name, "text": path.read_text(encoding="utf-8")}

        return self._call(run)

    def set_language(self, language: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._lang = set_suite_language(language)
            return {"language": self._lang}

        return self._call(run)

    def accept_legal(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            mark_legal_accepted()
            return {}

        return self._call(run)

    def vault_create(self, password: str, confirm: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            if password != confirm:
                raise VaultError("Les mots de passe ne correspondent pas.")
            self._vault.create(password)
            self._reset_docs()
            return {"vaultFile": vault_path().name}

        return self._call(run)

    def vault_unlock(self, password: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._vault.unlock(password)
            self._reset_docs()
            return {"vaultFile": vault_path().name}

        return self._call(run)

    def vault_change_password(self, old_password: str, new_password: str, confirm: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._require_unlocked()
            if new_password != confirm:
                raise VaultError("Les mots de passe ne correspondent pas.")
            self._vault.change_master_password(old_password, new_password)
            return {}

        return self._call(run)

    def vault_lock(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._lock_now("user")
            return {}

        return self._call(run)

    def touch(self) -> dict[str, Any]:
        """User activity in the window: postpones the idle lock."""
        return self._call(dict)

    def quit(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._notify("quit", {})
            return {}

        return self._call(run)

    def key_state(self) -> dict[str, Any]:
        return self._call(self._state)

    # ----- fun encodings (not secure) -----

    def fun_convert(self, direction: str, mode: str, text: str, map_text: str = "", keyword: str = "") -> dict[str, Any]:
        def run() -> dict[str, Any]:
            encode = direction == "encode"
            if direction not in ("encode", "decode"):
                raise ValueError("Sens inconnu.")
            if mode == "morse":
                out = morse.encode(text) if encode else morse.decode(text)
            elif mode == "binary":
                out = binary.encode(text) if encode else binary.decode(text)
            elif mode == "subst":
                self._apply_subst(map_text)
                doc = self._subst_doc
                fn = substitute.encode if encode else substitute.decode
                out = fn(text, doc["map"], case_sensitive=bool(doc.get("caseSensitive")))
            elif mode == "poly":
                self._apply_poly(keyword)
                doc = self._poly_doc
                strip = bool(doc.get("stripNonLetters", True))
                if encode:
                    out = poly_subst.encode(text, doc["keyword"], strip_non_letters=strip,
                                            group_size=int(doc.get("groupSize", 5)))
                else:
                    out = poly_subst.decode(text, doc["keyword"], strip_non_letters=strip)
            else:
                raise ValueError(f"Mode inconnu : {mode!r}")
            return {"output": out, "state": self._state()}

        return self._call(run)

    def subst_apply(self, map_text: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._apply_subst(map_text)
            return {"state": self._state()}

        return self._call(run)

    def poly_apply(self, keyword: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._apply_poly(keyword)
            return {"state": self._state()}

        return self._call(run)

    # ----- AES -----

    def aes_new_key(self, kdf: str, name: str, hint: str = "") -> dict[str, Any]:
        def run() -> dict[str, Any]:
            label = (name or "").strip()
            if not label:
                raise ValueError("Nom de clé requis.")
            if kdf == "passphrase":
                self._aes_doc = aes_crypto.make_passphrase_key_doc(label, aes_crypto.new_salt(), hint=hint or "")
            elif kdf == "raw":
                self._aes_doc = aes_crypto.make_raw_key_doc(label, aes_crypto.generate_raw_key())
            else:
                raise ValueError("Type de clé AES inconnu.")
            return {"state": self._state()}

        return self._call(run)

    def _aes_encrypt_key(self, passphrase: str) -> bytes:
        """Encrypting needs a real passphrase; decrypting takes any, for what older versions encrypted."""
        if self._doc("aes").get("kdf") != "raw" and len(passphrase or "") < MIN_MASTER_LEN:
            raise AesError(f"Passphrase : minimum {MIN_MASTER_LEN} caractères pour chiffrer.")
        return self._aes_key(passphrase)

    def _keep_aes_key(self) -> str | None:
        """Puts the key in use in the vault before it encrypts anything. Returns its file name if it was not there yet.

        What it encrypts holds neither the key nor its salt: with the key only in memory, the idle lock, a new key
        or closing the app would make the result unreadable for good, even with the right passphrase.
        """
        self._require_unlocked()
        doc = self._doc("aes")
        if self._vault.has_key(doc):
            return None
        return self._store("aes")["filename"]

    def _store(self, kind: str) -> dict[str, Any]:
        """Saves the key in use in the vault; its name may then end with a number."""
        doc = self._doc(kind)
        fname = safe_filename(str(doc.get("name") or "cle"), _VAULT_SUFFIX[kind])
        entry = self._vault.get_entry(self._vault.upsert_key(doc, filename=fname)) or {}
        self._set_doc(kind, entry["doc"])
        return {"filename": entry["filename"], "renamed": entry["filename"] != fname}

    def aes_encrypt_text(self, passphrase: str, text: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            key = self._aes_encrypt_key(passphrase)
            saved = self._keep_aes_key()
            payload = aes_crypto.encrypt_text(text, key, key_ref=str(self._doc("aes").get("name", "")))
            output = json.dumps(payload, ensure_ascii=False, indent=2)
            return {"output": output, "keySaved": saved, "state": self._state()}

        return self._call(run)

    def aes_decrypt_text(self, passphrase: str, ciphertext: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            key = self._aes_key(passphrase)
            payload = json.loads((ciphertext or "").strip())
            if not isinstance(payload, dict):
                raise AesError("JSON ciphertext invalide.")
            try:
                return {"output": aes_crypto.decrypt_text(payload, key)}
            except KeyError as exc:
                raise AesError("JSON ciphertext invalide.") from exc

        return self._call(run)

    def aes_encrypt_file(self, passphrase: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            key = self._aes_encrypt_key(passphrase)
            src = self._dialog_open_file("Fichier à chiffrer", ("Tous les fichiers (*.*)",), None)
            if not src:
                return {"cancelled": True}
            dest = self._dialog_save_file(
                "Enregistrer le fichier chiffré",
                src.name + ".localcrypt.enc",
                ("LocalCrypt chiffré (*.localcrypt.enc)", "JSON (*.json)"),
                src.parent,
            )
            if not dest:
                return {"cancelled": True}
            saved = self._keep_aes_key()
            aes_crypto.encrypt_file(src, dest, key, key_ref=str(self._doc("aes").get("name", "")))
            return {**self._remember_export(dest), "keySaved": saved, "state": self._state()}

        return self._call(run)

    def aes_decrypt_file(self, passphrase: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            key = self._aes_key(passphrase)
            src = self._dialog_open_file(
                "Fichier chiffré",
                ("LocalCrypt chiffré (*.localcrypt.enc)", "JSON (*.json)", "Tous les fichiers (*.*)"),
                None,
            )
            if not src:
                return {"cancelled": True}
            stem = src.name.removesuffix(".localcrypt.enc")
            dest = self._dialog_save_file(
                "Enregistrer le fichier déchiffré", stem or "dechiffre", ("Tous les fichiers (*.*)",), src.parent
            )
            if not dest:
                return {"cancelled": True}
            original = aes_crypto.decrypt_file(src, dest, key)
            return {**self._remember_export(dest), "original": original}

        return self._call(run)

    # ----- key files, QR codes, share kits (kind: "aes", "subst" or "poly") -----

    def key_import_file(self, kind: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            loader = {"aes": load_aes_key, "subst": load_substitution_key, "poly": load_poly_key}.get(kind)
            if loader is None:
                raise ValueError(f"Type de clé inconnu : {kind!r}")
            path = self._dialog_open_file("Charger une clé", KEY_FILE_TYPES, user_keys_dir())
            if not path:
                return {"cancelled": True}
            doc = loader(path)
            self._set_doc(kind, doc)
            return {"name": path.name, "rawSecret": contains_raw_secret(doc), "state": self._state()}

        return self._call(run)

    def key_import_qr(self, kind: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            if kind not in KINDS:
                raise ValueError(f"Type de clé inconnu : {kind!r}")
            path = self._dialog_open_file("Importer un QR", IMAGE_FILE_TYPES, exports_dir())
            if not path:
                return {"cancelled": True}
            doc = image_to_key(path)
            self._set_doc(kind, doc)
            return {"rawSecret": contains_raw_secret(doc), "state": self._state()}

        return self._call(run)

    def key_save_vault(self, kind: str, value: str = "") -> dict[str, Any]:
        """Store the current key in the vault (value: the map or keyword field for the fun ciphers)."""

        def run() -> dict[str, Any]:
            self._require_unlocked()
            if kind == "subst":
                self._apply_subst(value)
            elif kind == "poly":
                self._apply_poly(value)
            return {**self._store(kind), "state": self._state()}

        return self._call(run)

    def key_export_plain(self, kind: str, value: str = "") -> dict[str, Any]:
        """Write the key as readable JSON outside the vault (the interface confirms first)."""

        def run() -> dict[str, Any]:
            if kind == "subst":
                self._apply_subst(value)
            elif kind == "poly":
                self._apply_poly(value)
            doc = self._doc(kind)
            suffix = _VAULT_SUFFIX[kind]
            default = safe_filename(str(doc.get("name") or "cle"), suffix)
            label = "Clé AES LocalCrypt" if kind == "aes" else "Clé LocalCrypt"
            path = self._dialog_save_file(
                "Exporter la clé en clair", default, (f"{label} (*{suffix})", "JSON (*.json)"), exports_dir()
            )
            if not path:
                return {"cancelled": True}
            save_json(path, doc)
            return self._remember_export(path)

        return self._call(run)

    def key_qr_image(self, kind: str) -> dict[str, Any]:
        """QR code of the current key as a PNG data URL. Refused for raw AES keys."""

        def run() -> dict[str, Any]:
            doc = self._doc(kind)
            if contains_raw_secret(doc):
                raise QrShareError(
                    "Ce QR contiendrait le secret de la clé raw : il n'est pas affiché. "
                    "Utilisez « Enregistrer le QR » si vous devez vraiment le partager."
                )
            return {"dataUrl": _png_data_url(doc), "name": str(doc.get("name") or "")}

        return self._call(run)

    def key_qr_save(self, kind: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            doc = self._doc(kind)
            default = safe_filename(str(doc.get("name") or "cle"), ".png")
            path = self._dialog_save_file("Enregistrer le QR", default, ("PNG (*.png)",), exports_dir())
            if not path:
                return {"cancelled": True}
            save_qr_png(doc, path)
            return {**self._remember_export(path), "rawSecret": contains_raw_secret(doc)}

        return self._call(run)

    def key_kit_export(self, kind: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            doc = self._doc(kind)
            default = safe_filename(str(doc.get("name") or "kit"), ".zip")
            path = self._dialog_save_file("Exporter le kit de partage", default, ("Kit ZIP (*.zip)",), exports_dir())
            if not path:
                return {"cancelled": True}
            export_share_kit(path, doc, key_filename=_KIT_FILENAME[kind])
            return {**self._remember_export(path), "rawSecret": contains_raw_secret(doc)}

        return self._call(run)

    def reveal_last_export(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            if self._last_export is None:
                raise ValueError("Aucun fichier exporté.")
            open_in_file_manager(self._last_export)
            return {}

        return self._call(run)

    def copy_text(self, text: str) -> dict[str, Any]:
        """Copy to the clipboard, cleared after CLIPBOARD_CLEAR_S if it still holds this text."""

        def run() -> dict[str, Any]:
            if not text:
                raise ValueError("Rien à copier.")
            self._clipboard.copy_secret(text)
            return {"clearAfter": CLIPBOARD_CLEAR_S}

        return self._call(run)

    # ----- vault: « Mes clés » -----

    def vault_list(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._require_unlocked()
            entries = [
                {
                    "id": str(e.get("id")),
                    "label": self._t(describe_key(e.get("doc") or {})),
                    "filename": str(e.get("filename") or ""),
                    "kind": _KIND_OF_TYPE.get(str((e.get("doc") or {}).get("type")), ""),
                    "updated": str(e.get("updated") or ""),
                }
                for e in self._vault.list_entries()
            ]
            return {"entries": entries, "path": str(vault_path())}

        return self._call(run)

    def vault_load(self, entry_id: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._require_unlocked()
            entry = self._vault.get_entry(entry_id)
            if not entry:
                raise VaultError("Entrée introuvable.")
            doc = entry.get("doc") or {}
            kind = _KIND_OF_TYPE.get(str(doc.get("type")))
            if kind is None:
                raise KeyError_(f"Type de clé non géré : {doc.get('type')}")
            self._set_doc(kind, doc)
            return {"kind": kind, "state": self._state()}

        return self._call(run)

    def vault_delete(self, entry_id: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._require_unlocked()
            self._vault.remove_entry(entry_id)
            return {}

        return self._call(run)

    def vault_import_file(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._require_unlocked()
            path = self._dialog_open_file("Importer une clé dans le coffre", KEY_FILE_TYPES, user_keys_dir())
            if not path:
                return {"cancelled": True}
            doc = load_any_key(path)
            entry = self._vault.get_entry(self._vault.upsert_key(doc, filename=path.name, keep_existing=True)) or {}
            return {"name": entry["filename"], "renamed": entry["filename"] != path.name}

        return self._call(run)

    def vault_migrate_scan(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._require_unlocked()
            folder = user_keys_dir()
            return {"count": len(sorted(folder.glob("*.json"))), "folder": str(folder)}

        return self._call(run)

    def vault_migrate(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            self._require_unlocked()
            files = sorted(user_keys_dir().glob("*.json"))
            imported, skipped = self._vault.import_plaintext_files(files)
            self._migrated = imported
            return {
                "count": len(imported),
                "skipped": [{"name": path.name, "error": self._t(reason)} for path, reason in skipped],
            }

        return self._call(run)

    def vault_delete_migrated(self) -> dict[str, Any]:
        """Delete the plaintext files that the last migration copied into the vault."""

        def run() -> dict[str, Any]:
            self._require_unlocked()
            files, self._migrated = self._migrated, []
            for path in files:
                path.unlink(missing_ok=True)
            return {"count": len(files)}

        return self._call(run)

    def open_keys_folder(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            folder = keys_dir()
            open_in_file_manager(folder)
            return {"path": str(folder)}

        return self._call(run)

    # ----- about, updates, support -----

    def update_check(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            if not is_github_update_check_enabled():
                return {"enabled": False, "message": self._t("Vérification désactivée.")}
            info = check_latest()
            return {
                "enabled": True,
                "updateAvailable": bool(info.get("updateAvailable")),
                "message": self._t(str(info.get("message") or info.get("error") or "—")),
                "latest": str(info.get("latest") or ""),
                "releaseUrl": str(info.get("releaseUrl") or ""),
            }

        return self._call(run)

    def update_set_enabled(self, enabled: bool) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            set_github_update_check(bool(enabled))
            return {"enabled": is_github_update_check_enabled()}

        return self._call(run)

    def update_open(self, url: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            result = open_release_url(url)
            if not result.get("ok"):
                raise ValueError(f"Lien release refusé : {result.get('error')}")
            return {}

        return self._call(run)

    def open_source(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            if not open_source_url():
                raise ValueError("Lien du code source refusé.")
            return {}

        return self._call(run)

    def open_support_url(self, kind: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            if kind != "discord" or not open_support("discord"):
                raise ValueError("Lien Discord refusé.")
            return {}

        return self._call(run)

    def list_crypto_donations(self) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            assets = (list_crypto_donations() or {}).get("assets") or []
            rows = [
                {
                    "id": str(a.get("id") or ""),
                    "symbol": str(a.get("symbol") or a.get("id") or "").upper(),
                    "name": str(a.get("name") or ""),
                    "network": str(a.get("network") or ""),
                    "note": str(a.get("note") or ""),
                    "address": str(a.get("address") or ""),
                }
                for a in assets
            ]
            return {"assets": rows}

        return self._call(run)

    def copy_crypto_address(self, asset_id: str) -> dict[str, Any]:
        def run() -> dict[str, Any]:
            result = copy_crypto_address(asset_id)
            if not result.get("ok"):
                # Only a clipboard failure carries "asset"; its message is a French one from clipboard.py.
                raise ValueError(str(result.get("error")) if result.get("asset") else "Copie impossible.")
            return {"symbol": result.get("symbol"), "network": result.get("network")}

        return self._call(run)
