# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""A key that encrypted something is in the vault: the encrypted text holds neither the key nor its salt."""

from __future__ import annotations

import pytest

from localcrypt.vault import SecureVault
from localcrypt.web_api import IDLE_LOCK_S
from tests.test_web_api import MASTER, _fast_passphrase_key, env  # noqa: F401 - env is a fixture


def _new_key(api, kdf: str) -> str:
    """Creates a key as the interface does and returns the passphrase to use with it."""
    if kdf == "raw":
        assert api.aes_new_key("raw", "cle")["ok"]
        return ""
    _fast_passphrase_key(api, "cle")
    return "bonne passphrase"


@pytest.mark.parametrize("kdf", ["raw", "passphrase"])
def test_text_encrypted_with_a_new_key_can_be_read_after_the_idle_lock(env, kdf):  # noqa: F811
    api = env["api"]
    word = _new_key(api, kdf)
    res = api.aes_encrypt_text(word, "message")
    assert res["keySaved"] == "cle.localcrypt-aes.json"
    assert api.aes_encrypt_text(word, "encore")["keySaved"] is None  # already there

    env["clock"].now += IDLE_LOCK_S + 1
    assert api._idle_tick() is True
    assert api.vault_unlock(MASTER)["ok"]
    [entry] = api.vault_list()["entries"]
    assert api.vault_load(entry["id"])["ok"]
    assert api.aes_decrypt_text(word, res["output"])["output"] == "message"


def test_a_key_is_kept_before_another_one_takes_its_place(env):  # noqa: F811
    api = env["api"]
    texts = []
    for _ in range(2):
        _new_key(api, "raw")
        res = api.aes_encrypt_text("", "x")
        texts.append(res["output"])
    assert res["keySaved"] == "cle-2.localcrypt-aes.json"
    assert res["state"]["aes"]["name"] == "cle-2"
    assert '"keyRef": "cle-2"' in texts[1]
    for entry, text in zip(api.vault_list()["entries"], texts, strict=True):
        api.vault_load(entry["id"])
        assert api.aes_decrypt_text("", text)["output"] == "x"


def test_a_file_keeps_its_key_too_and_a_cancelled_one_saves_nothing(env):  # noqa: F811
    api, dialogs = env["api"], env["dialogs"]
    src, dest = env["tmp"] / "note.txt", env["tmp"] / "note.txt.localcrypt.enc"
    src.write_text("contenu", encoding="utf-8")
    _new_key(api, "raw")
    dialogs.open_queue, dialogs.save_queue = [src], [None]
    assert api.aes_encrypt_file("")["cancelled"]
    assert api.vault_list()["entries"] == []
    dialogs.open_queue, dialogs.save_queue = [src], [dest]
    assert api.aes_encrypt_file("")["keySaved"] == "cle.localcrypt-aes.json"
    assert len(api.vault_list()["entries"]) == 1


def test_nothing_is_encrypted_when_the_key_cannot_be_saved(env, monkeypatch):  # noqa: F811
    api = env["api"]
    _new_key(api, "raw")

    def full(self) -> None:
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as broken:
        broken.setattr(SecureVault, "_persist", full)
        for _ in range(2):  # a second try must not believe the first one saved the key
            res = api.aes_encrypt_text("", "message")
            assert res["ok"] is False and "output" not in res
    assert api.vault_list()["entries"] == []
    assert api.aes_encrypt_text("", "message")["keySaved"] == "cle.localcrypt-aes.json"


def test_a_key_already_in_the_vault_under_another_name_is_not_added_again(env):  # noqa: F811
    api = env["api"]
    _new_key(api, "raw")
    api._vault.upsert_key(api._aes_doc, filename="autre.json")
    assert api.aes_encrypt_text("", "x")["keySaved"] is None
    assert len(api.vault_list()["entries"]) == 1
