# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""AES-256-GCM + Argon2id (passphrase) ou clé raw."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

SCHEMA_VERSION = 1
ARGON2_TIME_COST = 3
ARGON2_MEMORY_COST = 65536  # KiB
ARGON2_PARALLELISM = 4
ARGON2_LENGTH = 32
SALT_LEN = 16
IV_LEN = 12

# Bounds for Argon2id parameters read from files (key documents, vault header):
# a crafted file must not make the app allocate gigabytes or loop for minutes.
ARGON2_TIME_COST_RANGE = (1, 10)
ARGON2_MEMORY_COST_RANGE = (8192, 524288)  # KiB: 8 MiB to 512 MiB
ARGON2_PARALLELISM_RANGE = (1, 16)


class AesError(ValueError):
    pass


def _b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def check_kdf_params(time_cost: int, memory_cost: int, parallelism: int) -> None:
    for label, value, (low, high) in (
        ("timeCost", time_cost, ARGON2_TIME_COST_RANGE),
        ("memoryCost", memory_cost, ARGON2_MEMORY_COST_RANGE),
        ("parallelism", parallelism, ARGON2_PARALLELISM_RANGE),
    ):
        if not low <= value <= high:
            raise AesError(f"Paramètres KDF invalides ({label}).")


def new_salt() -> bytes:
    return os.urandom(SALT_LEN)


def derive_key(passphrase: str, salt: bytes, *, time_cost: int = ARGON2_TIME_COST,
               memory_cost: int = ARGON2_MEMORY_COST, parallelism: int = ARGON2_PARALLELISM) -> bytes:
    if not passphrase:
        raise AesError("Passphrase vide.")
    kdf = Argon2id(
        salt=salt,
        length=ARGON2_LENGTH,
        iterations=time_cost,
        lanes=parallelism,
        memory_cost=memory_cost,
    )
    return kdf.derive(passphrase.encode("utf-8"))


def generate_raw_key() -> bytes:
    return AESGCM.generate_key(bit_length=256)


def make_passphrase_key_doc(
    name: str,
    salt: bytes,
    *,
    hint: str = "",
    time_cost: int = ARGON2_TIME_COST,
    memory_cost: int = ARGON2_MEMORY_COST,
    parallelism: int = ARGON2_PARALLELISM,
) -> dict[str, Any]:
    return {
        "localcrypt": SCHEMA_VERSION,
        "type": "aes-gcm",
        "name": name,
        "kdf": "Argon2id",
        "timeCost": time_cost,
        "memoryCost": memory_cost,
        "parallelism": parallelism,
        "salt": _b64e(salt),
        "hint": hint,
    }


def make_raw_key_doc(name: str, key: bytes, *, hint: str = "") -> dict[str, Any]:
    if len(key) != 32:
        raise AesError("Clé raw AES-256 : 32 octets requis.")
    return {
        "localcrypt": SCHEMA_VERSION,
        "type": "aes-gcm",
        "name": name,
        "kdf": "raw",
        "key": _b64e(key),
        "hint": hint,
    }


def resolve_aes_key(key_doc: dict[str, Any], passphrase: str | None = None) -> bytes:
    if key_doc.get("type") != "aes-gcm":
        raise AesError("Document de clé AES invalide.")
    kdf = key_doc.get("kdf")
    if kdf == "raw":
        try:
            key = _b64d(key_doc["key"])
        except (KeyError, TypeError, ValueError) as exc:
            raise AesError("Clé raw invalide.") from exc
        if len(key) != 32:
            raise AesError("Clé raw invalide.")
        return key
    if kdf == "Argon2id":
        if not passphrase:
            raise AesError("Passphrase requise pour cette clé.")
        try:
            salt = _b64d(key_doc["salt"])
            time_cost = int(key_doc.get("timeCost", ARGON2_TIME_COST))
            memory_cost = int(key_doc.get("memoryCost", ARGON2_MEMORY_COST))
            parallelism = int(key_doc.get("parallelism", ARGON2_PARALLELISM))
        except (KeyError, TypeError, ValueError) as exc:
            raise AesError("Document de clé AES invalide.") from exc
        check_kdf_params(time_cost, memory_cost, parallelism)
        return derive_key(
            passphrase,
            salt,
            time_cost=time_cost,
            memory_cost=memory_cost,
            parallelism=parallelism,
        )
    raise AesError(f"KDF inconnu : {kdf!r}")


def encrypt_bytes(plaintext: bytes, key: bytes, *, key_ref: str = "") -> dict[str, Any]:
    if len(key) != 32:
        raise AesError("Clé AES-256 invalide.")
    # Fresh random nonce for every message: under GCM, a seed that serves twice is a key that leaks.
    iv = os.urandom(IV_LEN)
    ct = AESGCM(key).encrypt(iv, plaintext, None)
    return {
        "localcrypt": SCHEMA_VERSION,
        "type": "aes-ciphertext",
        "iv": _b64e(iv),
        "ct": _b64e(ct),
        "keyRef": key_ref,
    }


def decrypt_bytes(payload: dict[str, Any], key: bytes) -> bytes:
    if payload.get("type") != "aes-ciphertext":
        raise AesError("Payload ciphertext invalide.")
    try:
        iv = _b64d(payload["iv"])
        ct = _b64d(payload["ct"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AesError("Payload ciphertext invalide.") from exc
    if len(iv) != IV_LEN:
        raise AesError("Payload ciphertext invalide.")
    try:
        return AESGCM(key).decrypt(iv, ct, None)
    except InvalidTag as exc:
        raise AesError("Clé ou passphrase incorrecte.") from exc


def encrypt_text(text: str, key: bytes, *, key_ref: str = "") -> dict[str, Any]:
    return encrypt_bytes(text.encode("utf-8"), key, key_ref=key_ref)


def decrypt_text(payload: dict[str, Any], key: bytes) -> str:
    return decrypt_bytes(payload, key).decode("utf-8")


def encrypt_file(src: Path, dest: Path, key: bytes, *, key_ref: str = "", original_name: str | None = None) -> None:
    data = src.read_bytes()
    envelope = encrypt_bytes(data, key, key_ref=key_ref)
    envelope["originalName"] = original_name or src.name
    dest.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")


def decrypt_file(src: Path, dest: Path, key: bytes) -> str:
    payload = json.loads(src.read_text(encoding="utf-8"))
    data = decrypt_bytes(payload, key)
    dest.write_bytes(data)
    return str(payload.get("originalName") or dest.name)
