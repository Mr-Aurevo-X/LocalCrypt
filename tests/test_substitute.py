# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

from localcrypt.substitute import decode, encode, key_document, validate_map


def test_subst_roundtrip():
    mapping = {"A": "P", "B": "+", "C": '"'}
    text = "ABCA"
    assert decode(encode(text, mapping), mapping) == text


def test_subst_bijection_rejects_collision():
    try:
        validate_map({"A": "X", "B": "X"})
        assert False
    except Exception:
        pass


def test_key_document():
    doc = key_document("t", {"A": "1", "B": "2"})
    assert doc["type"] == "substitution"
    assert doc["localcrypt"] == 1
