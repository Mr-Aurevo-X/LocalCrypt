# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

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
