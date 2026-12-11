# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import json
from pathlib import Path

import pytest

from localcrypt import aes_crypto
from localcrypt.aes_crypto import AesError


def test_aes_text_roundtrip_passphrase(tmp_path: Path):
    salt = aes_crypto.new_salt()
    doc = aes_crypto.make_passphrase_key_doc("t", salt, time_cost=1, memory_cost=8192, parallelism=1)
    key = aes_crypto.resolve_aes_key(doc, "mot-de-passe-fort")
    payload = aes_crypto.encrypt_text("Bonjour Café 🎉", key, key_ref="t")
    assert aes_crypto.decrypt_text(payload, key) == "Bonjour Café 🎉"


def test_aes_wrong_passphrase():
    salt = aes_crypto.new_salt()
    doc = aes_crypto.make_passphrase_key_doc("t", salt, time_cost=1, memory_cost=8192, parallelism=1)
    key_ok = aes_crypto.resolve_aes_key(doc, "bon")
    key_bad = aes_crypto.resolve_aes_key(doc, "mauvais")
    payload = aes_crypto.encrypt_text("secret", key_ok)
    with pytest.raises(AesError):
        aes_crypto.decrypt_text(payload, key_bad)


def test_aes_file_roundtrip(tmp_path: Path):
    salt = aes_crypto.new_salt()
    doc = aes_crypto.make_passphrase_key_doc("f", salt, time_cost=1, memory_cost=8192, parallelism=1)
    key = aes_crypto.resolve_aes_key(doc, "x")
    src = tmp_path / "data.bin"
    src.write_bytes(b"\x00\x01\xffhello")
    enc = tmp_path / "data.localcrypt.enc"
    out = tmp_path / "out.bin"
    aes_crypto.encrypt_file(src, enc, key, key_ref="f")
    aes_crypto.decrypt_file(enc, out, key)
    assert out.read_bytes() == src.read_bytes()


def test_aes_raw_key_roundtrip():
    raw = aes_crypto.generate_raw_key()
    doc = aes_crypto.make_raw_key_doc("raw", raw)
    key = aes_crypto.resolve_aes_key(doc)
    payload = aes_crypto.encrypt_text("raw-ok", key)
    assert aes_crypto.decrypt_text(payload, key) == "raw-ok"
    assert "iv" in payload and "ct" in payload


@pytest.mark.parametrize(
    "field,value",
    [("memoryCost", 99_000_000), ("timeCost", 0), ("timeCost", 1_000), ("parallelism", 0), ("parallelism", 1_000)],
)
def test_aes_key_doc_rejects_out_of_range_kdf(field: str, value: int):
    doc = aes_crypto.make_passphrase_key_doc("t", aes_crypto.new_salt(), time_cost=1, memory_cost=8192, parallelism=1)
    doc[field] = value
    with pytest.raises(AesError):
        aes_crypto.resolve_aes_key(doc, "passphrase")


def test_decrypt_malformed_payload_raises_aes_error():
    key = aes_crypto.generate_raw_key()
    with pytest.raises(AesError):
        aes_crypto.decrypt_bytes({"type": "aes-ciphertext", "iv": "!!", "ct": ""}, key)
