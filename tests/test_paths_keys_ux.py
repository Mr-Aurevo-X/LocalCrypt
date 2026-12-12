# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X


from localcrypt.keys import describe_key, safe_filename
from localcrypt.paths import keys_dir, user_keys_dir
from localcrypt.substitute import key_document


def test_user_keys_dir_exists():
    d = user_keys_dir()
    assert d.is_dir()
    assert d.name == "mes-cles"


def test_safe_filename():
    name = safe_filename("Ma Cle 1", ".localcrypt.json")
    assert name.endswith(".localcrypt.json")
    assert " " not in name



def test_describe_key():
    doc = key_document("x", {"A": "1", "B": "2"})
    assert "substitution" in describe_key(doc)


def test_keys_dir_is_in_the_user_data_folder():
    # conftest gives every test its own LOCALAPPDATA; no LocalCrypt.portable in the source folder.
    assert keys_dir().is_dir()
    assert "LocalCrypt" in keys_dir().parts
