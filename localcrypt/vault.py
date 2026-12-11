# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Coffre sécurisé — conteneur AES-256-GCM + Argon2id pour toutes les clés."""

from __future__ import annotations

import base64
import json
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
from localcrypt.keys import parse_key_dict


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
        self._persist()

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
        tmp.write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def list_entries(self) -> list[dict[str, Any]]:
        self._require_unlocked()
        return [deepcopy(e) for e in self._entries]

    def get_entry(self, entry_id: str) -> dict[str, Any] | None:
        self._require_unlocked()
        for e in self._entries:
            if e.get("id") == entry_id:
                return deepcopy(e)
        return None

    def upsert_key(self, doc: dict[str, Any], *, filename: str | None = None, entry_id: str | None = None) -> str:
        """Ajoute ou met à jour une clé dans le coffre. Retourne l'id."""
        self._require_unlocked()
        parse_key_dict(doc)  # validate
        name = str(doc.get("name") or "cle")
        fname = filename or f"{name}.json"
        if entry_id:
            for e in self._entries:
                if e.get("id") == entry_id:
                    e["doc"] = deepcopy(doc)
                    e["filename"] = fname
                    e["updated"] = datetime.now(timezone.utc).isoformat()
                    self._persist()
                    return entry_id
        # Update existing entry with same filename (avoid duplicates on Enregistrer)
        for e in self._entries:
            if e.get("filename") == fname:
                e["doc"] = deepcopy(doc)
                e["updated"] = datetime.now(timezone.utc).isoformat()
                self._persist()
                return str(e["id"])
        new_id = str(uuid.uuid4())
        self._entries.append(
            {
                "id": new_id,
                "filename": fname,
                "doc": deepcopy(doc),
                "updated": datetime.now(timezone.utc).isoformat(),
            }
        )
        self._persist()
        return new_id

    def remove_entry(self, entry_id: str) -> None:
        self._require_unlocked()
        before = len(self._entries)
        self._entries = [e for e in self._entries if e.get("id") != entry_id]
        if len(self._entries) == before:
            raise VaultError("Entrée introuvable dans le coffre.")
        self._persist()

    def import_plaintext_files(self, paths: list[Path]) -> int:
        """Importe des JSON en clair dans le coffre (migration)."""
        self._require_unlocked()
        count = 0
        for path in paths:
            raw = json.loads(path.read_text(encoding="utf-8"))
            doc = parse_key_dict(raw)
            self.upsert_key(doc, filename=path.name)
            count += 1
        return count

    def change_master_password(self, old_password: str, new_password: str) -> None:
        if len(new_password) < MIN_MASTER_LEN:
            raise VaultError(f"Nouveau mot de passe : minimum {MIN_MASTER_LEN} caractères.")
        # Re-unlock with old to verify, then re-wrap with new salt
        if not self.unlocked:
            self.unlock(old_password)
        else:
            # verify old
            probe = SecureVault(self.path)
            probe.unlock(old_password)
            probe.lock()
        entries = deepcopy(self._entries)
        self.lock()
        salt = new_salt()
        self._meta_salt = salt
        self._master_key = derive_key(
            new_password,
            salt,
            time_cost=self._kdf_params["timeCost"],
            memory_cost=self._kdf_params["memoryCost"],
            parallelism=self._kdf_params["parallelism"],
        )
        self._entries = entries
        self._persist()
