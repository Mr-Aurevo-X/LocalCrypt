# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Substitution bijective lettre → symbole."""

from __future__ import annotations

from typing import Any


class SubstitutionError(ValueError):
    pass


def validate_map(mapping: dict[str, str], *, case_sensitive: bool = False) -> dict[str, str]:
    if not isinstance(mapping, dict) or not mapping:
        raise SubstitutionError("La map de substitution est vide ou invalide.")
    normalized: dict[str, str] = {}
    seen_values: set[str] = set()
    for raw_key, raw_val in mapping.items():
        if not isinstance(raw_key, str) or not isinstance(raw_val, str):
            raise SubstitutionError("Clés et valeurs doivent être des chaînes.")
        if len(raw_key) != 1:
            raise SubstitutionError(f"Clé doit être un seul caractère : {raw_key!r}")
        if len(raw_val) < 1:
            raise SubstitutionError(f"Valeur vide pour {raw_key!r}")
        key = raw_key if case_sensitive else raw_key.upper()
        if key in normalized:
            raise SubstitutionError(f"Clé en double après normalisation : {key!r}")
        if raw_val in seen_values:
            raise SubstitutionError(f"Valeur non bijective (collision) : {raw_val!r}")
        seen_values.add(raw_val)
        normalized[key] = raw_val
    return normalized


def invert_map(mapping: dict[str, str]) -> dict[str, str]:
    return {v: k for k, v in mapping.items()}


def encode(text: str, mapping: dict[str, str], *, case_sensitive: bool = False, strict: bool = False) -> str:
    m = validate_map(mapping, case_sensitive=case_sensitive)
    out: list[str] = []
    for ch in text:
        lookup = ch if case_sensitive else ch.upper()
        if lookup in m:
            out.append(m[lookup])
        elif strict:
            raise SubstitutionError(f"Caractère non mappé : {ch!r}")
        else:
            out.append(ch)
    return "".join(out)


def decode(text: str, mapping: dict[str, str], *, case_sensitive: bool = False, strict: bool = False) -> str:
    m = validate_map(mapping, case_sensitive=case_sensitive)
    inv = invert_map(m)
    # Greedy: longer symbols first
    symbols = sorted(inv.keys(), key=len, reverse=True)
    i = 0
    out: list[str] = []
    while i < len(text):
        matched = False
        for sym in symbols:
            if text.startswith(sym, i):
                out.append(inv[sym])
                i += len(sym)
                matched = True
                break
        if not matched:
            if strict:
                raise SubstitutionError(f"Symbole inconnu à la position {i}")
            out.append(text[i])
            i += 1
    return "".join(out)


from localcrypt import SCHEMA_KEY, SCHEMA_VERSION


def key_document(name: str, mapping: dict[str, str], *, case_sensitive: bool = False) -> dict[str, Any]:
    validated = validate_map(mapping, case_sensitive=case_sensitive)
    return {
        SCHEMA_KEY: SCHEMA_VERSION,
        "type": "substitution",
        "name": name,
        "caseSensitive": case_sensitive,
        "map": validated,
    }
