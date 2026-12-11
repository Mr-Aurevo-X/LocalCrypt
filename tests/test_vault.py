# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

from pathlib import Path

from localcrypt.substitute import key_document
from localcrypt.vault import SecureVault, VaultError


def test_vault_roundtrip(tmp_path: Path):
    path = tmp_path / "t.localcrypt.vault"
    v = SecureVault(path)
    v.create("motdepasseassezlong", time_cost=1, memory_cost=8192, parallelism=1)
    doc = key_document("demo", {"A": "1", "B": "2"})
    eid = v.upsert_key(doc, filename="demo.json")
    v.lock()

    v2 = SecureVault(path)
    try:
        v2.unlock("mauvais-mot-de-passe-x")
        assert False, "should fail"
    except VaultError:
        pass

    v2.unlock("motdepasseassezlong")
    entries = v2.list_entries()
    assert len(entries) == 1
    assert entries[0]["id"] == eid
    assert entries[0]["doc"]["map"]["A"] == "1"
    # disk file must not contain plaintext map
    raw = path.read_text(encoding="utf-8")
    assert '"A": "1"' not in raw
    assert "localcrypt-vault" in raw


def test_vault_upsert_same_filename(tmp_path: Path):
    path = tmp_path / "u.localcrypt.vault"
    v = SecureVault(path)
    v.create("motdepasseassezlong", time_cost=1, memory_cost=8192, parallelism=1)
    d1 = key_document("demo", {"A": "1", "B": "2"})
    d2 = key_document("demo", {"A": "9", "B": "8"})
    id1 = v.upsert_key(d1, filename="demo.json")
    id2 = v.upsert_key(d2, filename="demo.json")
    assert id1 == id2
    assert len(v.list_entries()) == 1
    assert v.list_entries()[0]["doc"]["map"]["A"] == "9"


def test_vault_rejects_insane_kdf(tmp_path: Path):
    path = tmp_path / "bad.localcrypt.vault"
    v = SecureVault(path)
    v.create("motdepasseassezlong", time_cost=1, memory_cost=8192, parallelism=1)
    v.lock()
    # Tamper envelope memoryCost
    import json

    env = json.loads(path.read_text(encoding="utf-8"))
    env["memoryCost"] = 99_000_000
    path.write_text(json.dumps(env), encoding="utf-8")
    v2 = SecureVault(path)
    try:
        v2.unlock("motdepasseassezlong")
        assert False
    except VaultError:
        pass


def test_vault_malformed_file_raises_vault_error(tmp_path: Path):
    path = tmp_path / "broken.localcrypt.vault"
    path.write_text('{"type": "localcrypt-vault"}', encoding="utf-8")
    try:
        SecureVault(path).unlock("motdepasseassezlong")
        assert False
    except VaultError:
        pass
