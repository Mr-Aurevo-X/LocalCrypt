# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Substitution+ : Vigenère autokey (chiffrement classique, non sûr, usage ludique)."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from localcrypt import SCHEMA_KEY, SCHEMA_VERSION

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class PolySubstError(ValueError):
    pass


def _fold_letters(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.upper())
    return "".join(c for c in folded if not unicodedata.combining(c))


def normalize_keyword(keyword: str) -> str:
    folded = _fold_letters(keyword)
    letters = "".join(c for c in folded if c in ALPHABET)
    if len(letters) < 8:
        raise PolySubstError(
            "Mot-cle trop court (min. 8 lettres A-Z apres normalisation). "
            "Plus c'est long, plus c'est solide."
        )
    return letters


def normalize_plaintext(text: str, *, strip_non_letters: bool = True) -> str:
    folded = _fold_letters(text.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae").replace("Æ", "AE"))
    return "".join(c for c in folded if c in ALPHABET)


def _idx(ch: str) -> int:
    return ALPHABET.index(ch)


def _ch(i: int) -> str:
    return ALPHABET[i % 26]


def encode(text: str, keyword: str, *, strip_non_letters: bool = True, group_size: int = 5) -> str:
    """Autokey Vigenere : keystream = keyword + plaintext."""
    key = normalize_keyword(keyword)
    plain = normalize_plaintext(text, strip_non_letters=strip_non_letters)
    if not plain:
        return ""
    out: list[str] = []
    for i, ch in enumerate(plain):
        shift = _idx(key[i]) if i < len(key) else _idx(plain[i - len(key)])
        out.append(_ch(_idx(ch) + shift))
    cipher = "".join(out)
    if group_size and group_size > 0:
        return " ".join(cipher[i : i + group_size] for i in range(0, len(cipher), group_size))
    return cipher


def decode(cipher: str, keyword: str, *, strip_non_letters: bool = True) -> str:
    """Decode autokey Vigenere (espaces de groupement ignores)."""
    key = normalize_keyword(keyword)
    raw = re.sub(r"[^A-Za-z]", "", cipher).upper()
    if not raw:
        return ""
    plain: list[str] = []
    for i, ch in enumerate(raw):
        if ch not in ALPHABET:
            raise PolySubstError(f"Caractere illegal dans le ciphertext : {ch!r}")
        shift = _idx(key[i]) if i < len(key) else _idx(plain[i - len(key)])
        plain.append(_ch(_idx(ch) - shift))
    return "".join(plain)


def key_document(
    name: str,
    keyword: str,
    *,
    strip_non_letters: bool = True,
    group_size: int = 5,
) -> dict[str, Any]:
    normalized = normalize_keyword(keyword)
    return {
        SCHEMA_KEY: SCHEMA_VERSION,
        "type": "poly-subst",
        "name": name,
        "variant": "autokey",
        "keyword": normalized,
        "stripNonLetters": strip_non_letters,
        "groupSize": group_size,
    }


def validate_doc(doc: dict[str, Any]) -> dict[str, Any]:
    if doc.get("type") != "poly-subst":
        raise PolySubstError("Document poly-subst invalide.")
    kw = doc.get("keyword") or ""
    doc = dict(doc)
    doc["keyword"] = normalize_keyword(str(kw))
    doc.setdefault("variant", "autokey")
    doc.setdefault("stripNonLetters", True)
    doc.setdefault("groupSize", 5)
    doc[SCHEMA_KEY] = SCHEMA_VERSION
    doc.pop("greatuit", None)
    doc.pop("LocalCrypt", None)
    return doc
