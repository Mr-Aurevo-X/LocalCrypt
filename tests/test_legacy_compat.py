# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""A vault, key files and texts made by LocalCrypt 1.5.2 still open and decrypt the same.

tests/fixtures/legacy_v1_5_2/ was written by the 1.5.2 code (vault with its keys, a key file,
an AES passphrase and raw key with a ciphertext each, and the outputs of the substitution
and Substitution+ ciphers). Nothing here may change when the code changes.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from localcrypt import aes_crypto, poly_subst, substitute
from localcrypt.keys import load_poly_key
from localcrypt.vault import SecureVault, VaultError
from localcrypt.web_api import Api

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "legacy_v1_5_2"
EXPECTED = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
MASTER = EXPECTED["master"]


@pytest.fixture
def old_vault(tmp_path: Path) -> SecureVault:
    path = tmp_path / "coffre.localcrypt.vault"
    shutil.copyfile(FIXTURES / "coffre.localcrypt.vault", path)
    vault = SecureVault(path)
    vault.unlock(MASTER)
    return vault


def _entries(vault: SecureVault) -> dict[str, dict]:
    """Entries as in expected.json, which holds only the fingerprint of the raw key: no key in clear in the repository."""
    entries = {e["filename"]: dict(e["doc"]) for e in vault.list_entries()}
    raw = entries["aes-raw.localcrypt-aes.json"]
    raw["key"] = "sha256:" + hashlib.sha256(raw["key"].encode()).hexdigest()
    return entries


class _NoDialogs:
    def open_file(self, title, file_types, directory):
        return None

    def save_file(self, title, filename, file_types, directory):
        return None


def test_old_vault_opens_with_the_same_entries(old_vault: SecureVault):
    entries = _entries(old_vault)
    assert entries == EXPECTED["entries"]
    assert sorted(entries) == [
        "aes-pass.localcrypt-aes.json",
        "aes-raw.localcrypt-aes.json",
        "casse.localcrypt.json",
        "secret.localcrypt.json",
        "simple.localcrypt.json",
    ]
    with pytest.raises(VaultError):
        SecureVault(old_vault.path).unlock("pas-le-bon-mot-de-passe")


def test_old_aes_ciphertexts_still_decrypt(old_vault: SecureVault):
    aes = EXPECTED["aes"]
    docs = {e["filename"]: e["doc"] for e in old_vault.list_entries()}
    key = aes_crypto.resolve_aes_key(docs["aes-pass.localcrypt-aes.json"], aes["passphrase"])
    assert aes_crypto.decrypt_text(aes["pass_payload"], key) == aes["pass_plain"]
    raw_key = aes_crypto.resolve_aes_key(docs["aes-raw.localcrypt-aes.json"], None)
    assert aes_crypto.decrypt_text(aes["raw_payload"], raw_key) == aes["raw_plain"]


def test_old_substitution_and_poly_outputs_are_unchanged(old_vault: SecureVault):
    docs = EXPECTED["entries"]
    casse = docs["casse.localcrypt.json"]
    assert casse["caseSensitive"] is True
    sub = EXPECTED["subst"]
    assert substitute.encode(sub["text"], casse["map"], case_sensitive=True) == sub["encoded"]
    assert substitute.decode(sub["encoded"], casse["map"], case_sensitive=True) == sub["text"]
    assert substitute.encode("ABC abc", docs["simple.localcrypt.json"]["map"]) == sub["simple_encoded"]
    keyword = EXPECTED["poly"]["keyword"]
    assert docs["secret.localcrypt.json"]["keyword"] == keyword
    for text, encoded in EXPECTED["poly"]["encoded"].items():
        if "œ" in text or "æ" in text:
            continue  # these letters used to be dropped: see the next test
        assert poly_subst.encode(text, keyword) == encoded, text
        assert poly_subst.decode(encoded, keyword) == poly_subst.normalize_plaintext(text)


def test_old_texts_without_ligatures_encode_the_same_and_old_ciphertexts_decode_the_same():
    keyword = EXPECTED["poly"]["keyword"]
    for text, encoded in EXPECTED["poly"]["encoded"].items():
        decoded = poly_subst.decode(encoded, keyword)
        if "œ" in text:
            assert decoded == "CURDELUVRETHERSSSTRASSE"
        else:
            assert poly_subst.encode(text, keyword) == encoded


def test_old_key_file_with_a_ligature_in_its_keyword_decrypts_the_same():
    doc = load_poly_key(FIXTURES / "ligature.localcrypt.json")
    assert doc["keyword"] == EXPECTED["poly"]["ligature_keyword_used"] == "UVRECOMPLETE"
    for text, encoded in EXPECTED["poly"]["ligature_encoded"].items():
        if "œ" not in text and "æ" not in text:
            assert poly_subst.encode(text, doc["keyword"]) == encoded, text
        assert poly_subst.decode(encoded, doc["keyword"]) == poly_subst.decode(encoded, "ŒUVRE-COMPLETE")


def test_old_vault_through_the_new_interface(old_vault: SecureVault):
    old_vault.lock()
    api = Api(vault=old_vault, dialogs=_NoDialogs())
    assert api.vault_unlock(MASTER)["ok"]
    entries = {e["filename"]: e for e in api.vault_list()["entries"]}
    assert {e["kind"] for e in entries.values()} == {"aes", "subst", "poly"}
    # the case-sensitive key with ";" and "=" as symbols goes through the text field and back unchanged
    loaded = api.vault_load(entries["casse.localcrypt.json"]["id"])
    assert api.key_save_vault("subst", loaded["state"]["subst"]["map"])["ok"]
    assert api.vault_list()["entries"] and len(api.vault_list()["entries"]) == 5
    saved = api._vault.get_entry(entries["casse.localcrypt.json"]["id"])
    assert saved["doc"] == EXPECTED["entries"]["casse.localcrypt.json"]
    sub = EXPECTED["subst"]
    out = api.fun_convert("encode", "subst", sub["text"], map_text=loaded["state"]["subst"]["map"])
    assert out["output"] == sub["encoded"]
    # Substitution+ of the old vault: same file name, same entry
    api.vault_load(entries["secret.localcrypt.json"]["id"])
    assert api.key_save_vault("poly", api._poly_doc["keyword"])["filename"] == "secret.localcrypt.json"
    assert len(api.vault_list()["entries"]) == 5


def test_old_vault_changes_its_master_password_and_keeps_every_key(old_vault: SecureVault):
    old_vault.change_master_password(MASTER, "nouveau-mot-de-passe-long")
    old_vault.lock()
    with pytest.raises(VaultError):
        SecureVault(old_vault.path).unlock(MASTER)
    again = SecureVault(old_vault.path)
    again.unlock("nouveau-mot-de-passe-long")
    assert _entries(again) == EXPECTED["entries"]
