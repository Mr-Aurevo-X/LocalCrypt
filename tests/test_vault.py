from pathlib import Path

from greatuit.substitute import key_document
from greatuit.vault import SecureVault, VaultError


def test_vault_roundtrip(tmp_path: Path):
    path = tmp_path / "t.greatuit.vault"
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
    assert "greatuit-vault" in raw


def test_vault_wrong_password_message(tmp_path: Path):
    path = tmp_path / "t2.greatuit.vault"
    v = SecureVault(path)
    v.create("motdepasseassezlong", time_cost=1, memory_cost=8192, parallelism=1)
    v.lock()
    v2 = SecureVault(path)
    try:
        v2.unlock("xxxxxxxxxxxxxxxxxx")
        assert False
    except VaultError as exc:
        assert "incorrect" in str(exc).lower() or "Mot de passe" in str(exc)
