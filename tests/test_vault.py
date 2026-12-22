# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

import json
from pathlib import Path

import pytest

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


def _fast_vault(path: Path) -> SecureVault:
    v = SecureVault(path)
    v.create("motdepasseassezlong", time_cost=1, memory_cost=8192, parallelism=1)
    return v


def test_vault_keeps_substitution_and_substitution_plus_of_the_same_name(tmp_path: Path):
    from localcrypt.poly_subst import key_document as poly_document

    v = _fast_vault(tmp_path / "t.localcrypt.vault")
    subst_id = v.upsert_key(key_document("demo", {"A": "1", "B": "2"}), filename="demo.localcrypt.json")
    poly_id = v.upsert_key(poly_document("demo", "MOTCLELONGEXEMPLE"), filename="demo.localcrypt.json")
    assert subst_id != poly_id
    assert sorted(e["doc"]["type"] for e in v.list_entries()) == ["poly-subst", "substitution"]
    # saving again replaces only the entry of the same type
    assert v.upsert_key(key_document("demo", {"A": "9", "B": "8"}), filename="demo.localcrypt.json") == subst_id
    assert len(v.list_entries()) == 2
    assert v.get_entry(poly_id)["doc"]["keyword"] == "MOTCLELONGEXEMPLE"


def _raw_key(name: str = "cle-raw", hint: str = "") -> dict:
    from localcrypt.aes_crypto import generate_raw_key, make_raw_key_doc

    return make_raw_key_doc(name, generate_raw_key(), hint=hint)


def test_a_new_aes_key_never_replaces_another_one_of_the_same_name(tmp_path: Path):
    from localcrypt.aes_crypto import make_passphrase_key_doc, new_salt

    v = _fast_vault(tmp_path / "t.localcrypt.vault")
    keys = [_raw_key("demo"), _raw_key("demo"), make_passphrase_key_doc("demo", new_salt()), make_passphrase_key_doc("demo", new_salt())]
    ids = [v.upsert_key(k, filename="demo.localcrypt-aes.json") for k in keys]
    assert len(set(ids)) == 4
    assert [e["filename"] for e in v.list_entries()] == [
        "demo.localcrypt-aes.json",
        "demo-2.localcrypt-aes.json",
        "demo-3.localcrypt-aes.json",
        "demo-4.localcrypt-aes.json",
    ]
    assert [e["doc"]["name"] for e in v.list_entries()] == ["demo", "demo-2", "demo-3", "demo-4"]
    secret = ("kdf", "key", "salt")
    assert [[e["doc"].get(f) for f in secret] for e in v.list_entries()] == [[k.get(f) for f in secret] for k in keys]


def test_the_same_aes_key_saved_again_makes_no_duplicate(tmp_path: Path):
    v = _fast_vault(tmp_path / "t.localcrypt.vault")
    first, second = _raw_key("demo"), _raw_key("demo")
    v.upsert_key(first, filename="demo.localcrypt-aes.json")
    second_id = v.upsert_key(second, filename="demo.localcrypt-aes.json")
    assert v.upsert_key({**second, "hint": "new hint"}, filename="demo.localcrypt-aes.json") == second_id
    assert len(v.list_entries()) == 2
    assert v.get_entry(second_id)["doc"]["hint"] == "new hint"
    assert v.get_entry(second_id)["doc"]["name"] == "demo-2"
    # still found once the ones before it are gone
    third = _raw_key("demo")
    third_id = v.upsert_key(third, filename="demo.localcrypt-aes.json")
    for entry in v.list_entries()[:2]:
        v.remove_entry(entry["id"])
    assert v.upsert_key(third, filename="demo.localcrypt-aes.json") == third_id
    assert [e["filename"] for e in v.list_entries()] == ["demo-3.localcrypt-aes.json"]


def test_incomplete_or_unnamed_aes_keys_are_not_merged_nor_unnamed(tmp_path: Path):
    v = _fast_vault(tmp_path / "t.localcrypt.vault")
    broken = {"localcrypt": 1, "type": "aes-gcm", "name": "o", "kdf": "raw"}
    v.upsert_key({**broken, "extra": 1}, filename="o.json")
    v.upsert_key({**broken, "extra": 2}, filename="o.json")
    assert [e["doc"]["extra"] for e in v.list_entries()] == [1, 2]

    key = _raw_key("zed")
    unnamed = {k: w for k, w in key.items() if k != "name"}
    entry_id = v.upsert_key(unnamed, filename="z.json")
    assert v.upsert_key(key, filename="z.json") == entry_id
    assert v.get_entry(entry_id)["doc"]["name"] == "zed"


def test_migration_keeps_the_key_of_the_vault_and_the_one_of_the_file(tmp_path: Path):
    v = _fast_vault(tmp_path / "t.localcrypt.vault")
    v.upsert_key(key_document("demo", {"A": "1"}), filename="demo.json")
    file = tmp_path / "demo.json"
    file.write_text(json.dumps(key_document("demo", {"A": "9"})), encoding="utf-8")
    assert v.import_plaintext_files([file]) == ([file], [])
    assert [(e["filename"], e["doc"]["map"]["A"]) for e in v.list_entries()] == [("demo.json", "1"), ("demo-2.json", "9")]
    # the same file again: already there
    v.import_plaintext_files([file])
    assert len(v.list_entries()) == 2


def test_plaintext_migration_goes_on_after_a_bad_file(tmp_path: Path):
    v = _fast_vault(tmp_path / "t.localcrypt.vault")
    good1 = tmp_path / "a.json"
    good1.write_text(json.dumps(key_document("a", {"A": "1"})), encoding="utf-8")
    broken = tmp_path / "b.json"
    broken.write_text("{pas du json", encoding="utf-8")
    not_a_key = tmp_path / "c.json"
    not_a_key.write_text("[1, 2]", encoding="utf-8")
    not_utf8 = tmp_path / "d.json"
    not_utf8.write_bytes(b"\xff\xfe\x00")
    good2 = tmp_path / "e.json"
    good2.write_text(json.dumps(key_document("e", {"A": "2"})), encoding="utf-8")
    imported, skipped = v.import_plaintext_files([good1, broken, not_a_key, not_utf8, good2])
    assert imported == [good1, good2]
    assert [p for p, _reason in skipped] == [broken, not_a_key, not_utf8]
    assert all(reason for _p, reason in skipped)
    assert sorted(e["filename"] for e in v.list_entries()) == ["a.json", "e.json"]
    v.lock()
    v.unlock("motdepasseassezlong")
    assert len(v.list_entries()) == 2


def test_create_that_cannot_write_leaves_the_vault_locked(tmp_path: Path, monkeypatch):
    v = SecureVault(tmp_path / "t.localcrypt.vault")

    def refuse(self, target):
        raise OSError("disque plein")

    monkeypatch.setattr(Path, "replace", refuse)
    with pytest.raises(OSError):
        v.create("motdepasseassezlong", time_cost=1, memory_cost=8192, parallelism=1)
    assert v.unlocked is False
    assert not v.exists()
    assert list(tmp_path.iterdir()) == []
    monkeypatch.undo()
    v.create("motdepasseassezlong", time_cost=1, memory_cost=8192, parallelism=1)
    assert v.unlocked and v.exists()


def test_change_master_password(tmp_path: Path):
    path = tmp_path / "t.localcrypt.vault"
    v = _fast_vault(path)
    v.upsert_key(key_document("demo", {"A": "1"}), filename="demo.json")
    v.change_master_password("motdepasseassezlong", "nouveau-mot-de-passe")
    assert v.unlocked
    v.upsert_key(key_document("autre", {"A": "2"}), filename="autre.json")
    v.lock()
    with pytest.raises(VaultError):
        SecureVault(path).unlock("motdepasseassezlong")
    v2 = SecureVault(path)
    v2.unlock("nouveau-mot-de-passe")
    assert sorted(e["filename"] for e in v2.list_entries()) == ["autre.json", "demo.json"]


def test_change_master_password_refuses_a_wrong_old_password_or_a_short_new_one(tmp_path: Path):
    path = tmp_path / "t.localcrypt.vault"
    v = _fast_vault(path)
    before = path.read_bytes()
    with pytest.raises(VaultError):
        v.change_master_password("pas-le-bon-mot-de-passe", "nouveau-mot-de-passe")
    with pytest.raises(VaultError):
        v.change_master_password("motdepasseassezlong", "court")
    assert v.unlocked and path.read_bytes() == before


def test_change_master_password_that_cannot_write_keeps_the_old_vault(tmp_path: Path, monkeypatch):
    path = tmp_path / "t.localcrypt.vault"
    v = _fast_vault(path)
    v.upsert_key(key_document("demo", {"A": "1"}), filename="demo.json")
    before = path.read_bytes()

    def refuse(self, target):
        raise OSError("disque plein")

    monkeypatch.setattr(Path, "replace", refuse)
    with pytest.raises(OSError):
        v.change_master_password("motdepasseassezlong", "nouveau-mot-de-passe")
    monkeypatch.undo()
    assert path.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["t.localcrypt.vault"]
    # still open with its old key, and the old password still works
    assert v.unlocked and len(v.list_entries()) == 1
    v.upsert_key(key_document("autre", {"A": "2"}), filename="autre.json")
    v2 = SecureVault(path)
    v2.unlock("motdepasseassezlong")
    assert len(v2.list_entries()) == 2
