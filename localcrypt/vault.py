# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Coffre sécurisé — conteneur AES-256-GCM + Argon2id pour toutes les clés."""

from __future__ import annotations

import base64
import json
import os
import re
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from localcrypt.aes_crypto import (
    ARGON2_MEMORY_COST,
    ARGON2_PARALLELISM,
    ARGON2_TIME_COST,
    AesError,
    check_kdf_params,
    decrypt_bytes,
    derive_key,
    encrypt_bytes,
    new_salt,
)
from localcrypt.keys import load_any_key, parse_key_dict


# What an AES key is made of. Losing one of these loses everything the key encrypted; the name and the hint are only labels.
_AES_SECRET_FIELDS = ("kdf", "key", "salt", "timeCost", "memoryCost", "parallelism")


def _same_key(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True when both documents hold the same key, whatever its name and hint."""
    if a.get("type") != b.get("type"):
        return False
    if a.get("type") == "aes-gcm":
        if not (a.get("key") or a.get("salt")):
            return False  # incomplete: nothing tells the two apart
        return all(a.get(field) == b.get(field) for field in _AES_SECRET_FIELDS)
    return {k: v for k, v in a.items() if k != "name"} == {k: v for k, v in b.items() if k != "name"}


def _numbered(filename: str, n: int) -> str:
    """demo.localcrypt.json, 2 -> demo-2.localcrypt.json"""
    stem, dot, rest = filename.partition(".")
    return f"{stem}-{n}{dot}{rest}"


def _is_numbered_from(candidate: str, filename: str) -> bool:
    """True for filename itself and for any demo-<n> made from it."""
    stem, dot, rest = filename.partition(".")
    return candidate == filename or re.fullmatch(rf"{re.escape(stem)}-\d+{re.escape(dot + rest)}", candidate) is not None


class VaultError(ValueError):
    pass


MIN_MASTER_LEN = 10


def _b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def vault_path() -> Path:
    from localcrypt.paths import keys_dir

    modern = keys_dir() / "coffre.localcrypt.vault"
    legacy = keys_dir() / "coffre.greatuit.vault"
    if modern.is_file():
        return modern
    if legacy.is_file():
        return legacy
    return modern


class SecureVault:
    """Conteneur chiffré unique : les clés n'existent en clair qu'en mémoire déverrouillée."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or vault_path()
        self._master_key: bytes | None = None
        self._entries: list[dict[str, Any]] = []
        self._meta_salt: bytes | None = None
        self._kdf_params: dict[str, int] = {
            "timeCost": ARGON2_TIME_COST,
            "memoryCost": ARGON2_MEMORY_COST,
            "parallelism": ARGON2_PARALLELISM,
        }

    @property
    def unlocked(self) -> bool:
        return self._master_key is not None

    def exists(self) -> bool:
        return self.path.is_file()

    def create(
        self,
        master_password: str,
        *,
        time_cost: int | None = None,
        memory_cost: int | None = None,
        parallelism: int | None = None,
    ) -> None:
        if len(master_password) < MIN_MASTER_LEN:
            raise VaultError(f"Mot de passe maître : minimum {MIN_MASTER_LEN} caractères.")
        if self.exists():
            raise VaultError("Un coffre existe déjà.")
        previous_params = dict(self._kdf_params)
        if time_cost is not None:
            self._kdf_params["timeCost"] = time_cost
        if memory_cost is not None:
            self._kdf_params["memoryCost"] = memory_cost
        if parallelism is not None:
            self._kdf_params["parallelism"] = parallelism
        salt = new_salt()
        self._meta_salt = salt
        self._master_key = derive_key(
            master_password,
            salt,
            time_cost=self._kdf_params["timeCost"],
            memory_cost=self._kdf_params["memoryCost"],
            parallelism=self._kdf_params["parallelism"],
        )
        self._entries = []
        try:
            self._persist()
        except BaseException:
            self.lock()
            self._kdf_params = previous_params
            raise

    def unlock(self, master_password: str) -> None:
        if not self.exists():
            raise VaultError("Aucun coffre. Créez-en un d'abord.")
        try:
            envelope = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(envelope, dict):
                raise ValueError("not an object")
            vault_type = envelope.get("type")
            salt = _b64d(envelope["salt"])
            params = {
                "timeCost": int(envelope.get("timeCost", ARGON2_TIME_COST)),
                "memoryCost": int(envelope.get("memoryCost", ARGON2_MEMORY_COST)),
                "parallelism": int(envelope.get("parallelism", ARGON2_PARALLELISM)),
            }
        except (OSError, KeyError, TypeError, ValueError) as exc:
            raise VaultError("Fichier coffre invalide.") from exc
        if vault_type not in ("localcrypt-vault", "greatuit-vault", "LocalCrypt-vault"):
            raise VaultError("Fichier coffre invalide.")
        try:
            check_kdf_params(params["timeCost"], params["memoryCost"], params["parallelism"])
        except AesError as exc:
            raise VaultError(f"{exc} (coffre)") from exc
        try:
            key = derive_key(
                master_password,
                salt,
                time_cost=params["timeCost"],
                memory_cost=params["memoryCost"],
                parallelism=params["parallelism"],
            )
            raw = decrypt_bytes(
                {"type": "aes-ciphertext", "iv": envelope["iv"], "ct": envelope["ct"]},
                key,
            )
        except (AesError, KeyError, ValueError, TypeError) as exc:
            raise VaultError("Mot de passe maître incorrect.") from exc
        data = json.loads(raw.decode("utf-8"))
        self._master_key = key
        self._meta_salt = salt
        self._kdf_params = params
        self._entries = list(data.get("entries") or [])

    def lock(self) -> None:
        self._master_key = None
        self._entries = []
        self._meta_salt = None

    def _require_unlocked(self) -> bytes:
        if self._master_key is None:
            raise VaultError("Coffre verrouillé.")
        return self._master_key

    def _persist(self) -> None:
        key = self._require_unlocked()
        if self._meta_salt is None:
            raise VaultError("Coffre incohérent (salt manquant).")
        payload = {
            "version": 1,
            "updated": datetime.now(timezone.utc).isoformat(),
            "entries": self._entries,
        }
        blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        enc = encrypt_bytes(blob, key, key_ref="vault")
        envelope = {
            "localcrypt": 1,
            "type": "localcrypt-vault",
            "kdf": "Argon2id",
            "timeCost": self._kdf_params["timeCost"],
            "memoryCost": self._kdf_params["memoryCost"],
            "parallelism": self._kdf_params["parallelism"],
            "salt": _b64e(self._meta_salt),
            "iv": enc["iv"],
            "ct": enc["ct"],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".vault.tmp")
        try:
            with tmp.open("w", encoding="utf-8") as fh:
                fh.write(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            tmp.replace(self.path)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise

    def list_entries(self) -> list[dict[str, Any]]:
        self._require_unlocked()
        return [deepcopy(e) for e in self._entries]

    def get_entry(self, entry_id: str) -> dict[str, Any] | None:
        self._require_unlocked()
        for e in self._entries:
            if e.get("id") == entry_id:
                return deepcopy(e)
        return None

    def has_key(self, doc: dict[str, Any]) -> bool:
        """True when the vault holds this very key, under any name."""
        self._require_unlocked()
        return any(_same_key(e.get("doc") or {}, doc) for e in self._entries)

    def _persist_or_undo(self, before: list[dict[str, Any]]) -> None:
        """Writes the vault; when that fails, memory goes back to what the file still holds."""
        try:
            self._persist()
        except BaseException:
            self._entries = before
            raise

    def upsert_key(
        self,
        doc: dict[str, Any],
        *,
        filename: str | None = None,
        entry_id: str | None = None,
        keep_existing: bool = False,
    ) -> str:
        """Ajoute ou met à jour une clé dans le coffre. Retourne l'id.

        An AES key never replaces a different one of the same name: both are kept, the new one as name-2.
        Tables and keywords are edited in place, unless keep_existing asks for the same care (imports).
        """
        self._require_unlocked()
        parse_key_dict(doc)  # validate
        before = deepcopy(self._entries)
        name = str(doc.get("name") or "cle")
        fname = filename or f"{name}.json"
        if entry_id:
            for e in self._entries:
                if e.get("id") == entry_id:
                    e["doc"] = deepcopy(doc)
                    e["filename"] = fname
                    e["updated"] = datetime.now(timezone.utc).isoformat()
                    self._persist_or_undo(before)
                    return entry_id
        # Update existing entry with same filename and type (avoid duplicates on Enregistrer)
        same_type = [e for e in self._entries if (e.get("doc") or {}).get("type") == doc.get("type")]
        stored = deepcopy(doc)
        if keep_existing or doc.get("type") == "aes-gcm":
            taken = {str(e.get("filename")) for e in same_type}
            found = next(
                (e for e in same_type if _is_numbered_from(str(e.get("filename")), fname) and _same_key(e["doc"], doc)), None
            )
            if found:
                stored["name"] = found["doc"].get("name") or name
            elif fname in taken:
                n = next(n for n in range(2, len(same_type) + 3) if _numbered(fname, n) not in taken)
                fname = _numbered(fname, n)
                stored["name"] = f"{name}-{n}"
        else:
            found = next((e for e in same_type if e.get("filename") == fname), None)
        if found:
            found["doc"] = stored
            found["updated"] = datetime.now(timezone.utc).isoformat()
            self._persist_or_undo(before)
            return str(found["id"])
        new_id = str(uuid.uuid4())
        self._entries.append(
            {
                "id": new_id,
                "filename": fname,
                "doc": stored,
                "updated": datetime.now(timezone.utc).isoformat(),
            }
        )
        self._persist_or_undo(before)
        return new_id

    def remove_entry(self, entry_id: str) -> None:
        self._require_unlocked()
        before = self._entries
        self._entries = [e for e in before if e.get("id") != entry_id]
        if len(self._entries) == len(before):
            raise VaultError("Entrée introuvable dans le coffre.")
        self._persist_or_undo(before)

    def import_plaintext_files(self, paths: list[Path]) -> tuple[list[Path], list[tuple[Path, str]]]:
        """Importe des JSON en clair dans le coffre (migration). Retourne (importés, ignorés avec la raison)."""
        self._require_unlocked()
        imported: list[Path] = []
        skipped: list[tuple[Path, str]] = []
        for path in paths:
            try:
                doc = load_any_key(path)
            except (OSError, ValueError) as exc:
                skipped.append((path, str(exc) or exc.__class__.__name__))
                continue
            self.upsert_key(doc, filename=path.name, keep_existing=True)
            imported.append(path)
        return imported, skipped

    def change_master_password(self, old_password: str, new_password: str) -> None:
        if len(new_password) < MIN_MASTER_LEN:
            raise VaultError(f"Nouveau mot de passe : minimum {MIN_MASTER_LEN} caractères.")
        # Verify the old password against the file, then re-wrap with a new salt
        probe = SecureVault(self.path)
        probe.unlock(old_password)
        if self.unlocked:
            entries = deepcopy(self._entries)
        else:
            entries = probe._entries
        params = dict(probe._kdf_params)
        probe.lock()
        previous = (self._master_key, self._meta_salt, self._entries, self._kdf_params)
        salt = new_salt()
        key = derive_key(
            new_password,
            salt,
            time_cost=params["timeCost"],
            memory_cost=params["memoryCost"],
            parallelism=params["parallelism"],
        )
        self._master_key, self._meta_salt, self._entries, self._kdf_params = key, salt, entries, params
        try:
            self._persist()
        except BaseException:
            self._master_key, self._meta_salt, self._entries, self._kdf_params = previous
            raise
