"""Substitution renforcée — polyalphabétique (autokey) moyen+."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class PolySubstError(ValueError):
    pass


_ACCENT_FOLD = str.maketrans(
    {
        "À": "A",
        "Á": "A",
        "Â": "A",
        "Ã": "A",
        "Ä": "A",
        "Å": "A",
        "Æ": "AE",
        "Ç": "C",
        "È": "E",
        "É": "E",
        "Ê": "E",
        "Ë": "E",
        "Ì": "I",
        "Í": "I",
        "Î": "I",
        "Ï": "I",
        "Ñ": "N",
        "Ò": "O",
        "Ó": "O",
        "Ô": "O",
        "Õ": "O",
        "Ö": "O",
        "Ù": "U",
        "Ú": "U",
        "Û": "U",
        "Ü": "U",
        "Ý": "Y",
        "Ÿ": "Y",
    }
)


def normalize_keyword(keyword: str) -> str:
    folded = unicodedata.normalize("NFKD", keyword.upper())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    folded = folded.translate(_ACCENT_FOLD)
    letters = "".join(c for c in folded if c in ALPHABET)
    if len(letters) < 8:
        raise PolySubstError(
            "Mot-clé trop court (min. 8 lettres A–Z après normalisation). "
            "Plus c’est long, plus c’est solide."
        )
    return letters


def normalize_plaintext(text: str, *, strip_non_letters: bool = True) -> str:
    folded = unicodedata.normalize("NFKD", text.upper())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    folded = folded.translate(_ACCENT_FOLD)
    if strip_non_letters:
        return "".join(c for c in folded if c in ALPHABET)
    # keep letters only for cipher stream; spaces already removed for strength
    return "".join(c for c in folded if c in ALPHABET)


def _idx(ch: str) -> int:
    return ALPHABET.index(ch)


def _ch(i: int) -> str:
    return ALPHABET[i % 26]


def encode(text: str, keyword: str, *, strip_non_letters: bool = True, group_size: int = 5) -> str:
    """Autokey Vigenère : keystream = keyword + plaintext."""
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
    """Decode autokey Vigenère (espaces de groupement ignorés)."""
    key = normalize_keyword(keyword)
    raw = re.sub(r"[^A-Za-z]", "", cipher).upper()
    if not raw:
        return ""
    plain: list[str] = []
    for i, ch in enumerate(raw):
        if ch not in ALPHABET:
            raise PolySubstError(f"Caractère illégal dans le ciphertext : {ch!r}")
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
        "greatuit": 1,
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
    return doc
