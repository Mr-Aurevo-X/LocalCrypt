from pathlib import Path

from greatuit.keys import describe_key, safe_filename
from greatuit.paths import keys_dir, user_keys_dir
from greatuit.substitute import key_document


def test_user_keys_dir_exists():
    d = user_keys_dir()
    assert d.is_dir()
    assert d.name == "mes-cles"


def test_safe_filename():
    name = safe_filename("Ma Cle 1", ".greatuit.json")
    assert name.endswith(".greatuit.json")
    assert " " not in name



def test_describe_key():
    doc = key_document("x", {"A": "1", "B": "2"})
    assert "substitution" in describe_key(doc)


def test_keys_dir_under_app():
    assert (keys_dir() / "example-subst.greatuit.json").exists() or keys_dir().is_dir()
