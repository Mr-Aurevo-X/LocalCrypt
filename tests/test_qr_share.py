# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

from pathlib import Path

from localcrypt.aes_crypto import generate_raw_key, make_passphrase_key_doc, make_raw_key_doc, new_salt
from localcrypt.qr_share import contains_raw_secret, image_to_key, save_qr_png
from localcrypt.substitute import key_document


def test_qr_subst_roundtrip(tmp_path: Path):
    doc = key_document("qr", {"A": "P", "B": "+", "C": "Z"})
    png = tmp_path / "k.png"
    save_qr_png(doc, png)
    loaded = image_to_key(png)
    assert loaded["type"] == "substitution"
    assert loaded["map"]["A"] == "P"


def test_qr_aes_passphrase_meta(tmp_path: Path):
    doc = make_passphrase_key_doc("aes", new_salt(), time_cost=1, memory_cost=8192, parallelism=1)
    assert not contains_raw_secret(doc)
    png = tmp_path / "a.png"
    save_qr_png(doc, png)
    loaded = image_to_key(png)
    assert loaded["kdf"] == "Argon2id"
    assert "salt" in loaded
    assert "key" not in loaded


def test_qr_raw_flag():
    doc = make_raw_key_doc("r", generate_raw_key())
    assert contains_raw_secret(doc)
