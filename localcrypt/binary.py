# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Texte ↔ binaire UTF-8 (groupes de 8 bits)."""

from __future__ import annotations


def encode(text: str) -> str:
    data = text.encode("utf-8")
    return " ".join(f"{byte:08b}" for byte in data)


def decode(binary: str) -> str:
    cleaned = binary.strip()
    if not cleaned:
        return ""
    tokens = cleaned.replace(",", " ").split()
    bytes_out: list[int] = []
    for token in tokens:
        if not all(c in "01" for c in token):
            raise ValueError(f"Jeton binaire invalide : {token!r}")
        if len(token) != 8:
            raise ValueError(f"Chaque octet doit faire 8 bits (reçu {len(token)}): {token!r}")
        bytes_out.append(int(token, 2))
    try:
        return bytes(bytes_out).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Séquence binaire non décodable en UTF-8") from exc
