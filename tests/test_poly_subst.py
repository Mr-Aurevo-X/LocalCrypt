# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

from localcrypt.poly_subst import decode, encode, key_document, normalize_plaintext


def test_poly_roundtrip():
    kw = "MOTCLELONGEXEMPLE"
    text = "Bonjour comment va tu Café"
    cipher = encode(text, kw)
    plain = decode(cipher, kw)
    assert plain == normalize_plaintext(text)


def test_poly_wrong_key_differs():
    text = "MESSAGESECRETASSEZLONG"
    c = encode(text, "PREMIERMOTCLEXX")
    assert decode(c, "PREMIERMOTCLEXX") == normalize_plaintext(text)
    # Wrong key usually yields garbage, not original
    assert decode(c, "AUTREMOTCLEYYYY") != normalize_plaintext(text)


def test_poly_key_doc():
    doc = key_document("t", "motcleassezlong")
    assert doc["type"] == "poly-subst"
    assert doc["variant"] == "autokey"
    assert len(doc["keyword"]) >= 8


def test_poly_keyword_too_short():
    try:
        encode("HELLO", "ABC")
        assert False
    except Exception:
        pass


def test_ligatures_are_spelled_out_in_the_text_but_not_in_the_keyword():
    assert normalize_plaintext("cœur de l'œuvre, Æther, Straße") == "COEURDELOEUVREAETHERSTRASSE"
    # a keyword written with a ligature keeps the letters it always had: already encrypted texts stay readable
    from localcrypt.poly_subst import normalize_keyword

    assert normalize_keyword("ŒUVRE-COMPLETE") == "UVRECOMPLETE"
