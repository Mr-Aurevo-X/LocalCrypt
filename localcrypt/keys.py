# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Import / export des fichiers de clés LocalCrypt."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from localcrypt import LEGACY_SCHEMA_KEY, SCHEMA_KEY, SCHEMA_VERSION
from localcrypt.poly_subst import PolySubstError, validate_doc as validate_poly_doc
from localcrypt.substitute import SubstitutionError, validate_map


class KeyError_(ValueError):
    pass


def _schema_ok(data: dict[str, Any]) -> bool:
    if data.get(SCHEMA_KEY) == SCHEMA_VERSION:
        return True
    if data.get(LEGACY_SCHEMA_KEY) == SCHEMA_VERSION:
        return True
    # Bulk-rename artifact
    if data.get("LocalCrypt") == SCHEMA_VERSION:
        return True
    return False


def stamp_schema(doc: dict[str, Any]) -> dict[str, Any]:
    out = dict(doc)
    out.pop(LEGACY_SCHEMA_KEY, None)
    out.pop("LocalCrypt", None)
    out[SCHEMA_KEY] = SCHEMA_VERSION
    return out


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise KeyError_(f"Impossible de lire {path.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise KeyError_("JSON de clé invalide.")
    if not _schema_ok(data):
        raise KeyError_("Version LocalCrypt non supportée.")
    return stamp_schema(data)


def save_json(path: Path, doc: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(stamp_schema(doc), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def safe_filename(name: str, suffix: str) -> str:
    cleaned = "".join(c if c.isalnum() or c in "-_" else "-" for c in (name or "cle").strip())
    cleaned = cleaned.strip("-_") or "cle"
    if not suffix.startswith("."):
        suffix = "." + suffix
    return f"{cleaned}{suffix}"


def describe_key(doc: dict[str, Any]) -> str:
    t = doc.get("type", "?")
    name = doc.get("name", "sans-nom")
    if t == "substitution":
        n = len(doc.get("map") or {})
        return f"{name} · substitution ({n} symboles)"
    if t == "poly-subst":
        return f"{name} · Substitution+ (autokey)"
    if t == "aes-gcm":
        return f"{name} · AES ({doc.get('kdf', '?')})"
    return f"{name} · {t}"


def load_any_key(path: Path) -> dict[str, Any]:
    doc = load_json(path)
    return parse_key_dict(doc)


def load_substitution_key(path: Path) -> dict[str, Any]:
    doc = load_json(path)
    if doc.get("type") != "substitution":
        raise KeyError_("Ce fichier n'est pas une clé de substitution.")
    case_sensitive = bool(doc.get("caseSensitive", False))
    try:
        doc["map"] = validate_map(doc.get("map") or {}, case_sensitive=case_sensitive)
    except SubstitutionError as exc:
        raise KeyError_(str(exc)) from exc
    return doc


def load_poly_key(path: Path) -> dict[str, Any]:
    doc = load_json(path)
    if doc.get("type") != "poly-subst":
        raise KeyError_("Ce fichier n'est pas une clé Substitution+.")
    try:
        return validate_poly_doc(doc)
    except PolySubstError as exc:
        raise KeyError_(str(exc)) from exc


def load_aes_key(path: Path) -> dict[str, Any]:
    doc = load_json(path)
    if doc.get("type") != "aes-gcm":
        raise KeyError_("Ce fichier n'est pas une clé AES.")
    return doc


def parse_key_dict(doc: dict[str, Any]) -> dict[str, Any]:
    if not _schema_ok(doc):
        raise KeyError_("Version LocalCrypt non supportée.")
    doc = stamp_schema(doc)
    t = doc.get("type")
    if t == "substitution":
        case_sensitive = bool(doc.get("caseSensitive", False))
        doc = dict(doc)
        doc["map"] = validate_map(doc.get("map") or {}, case_sensitive=case_sensitive)
        return doc
    if t == "poly-subst":
        try:
            return validate_poly_doc(doc)
        except PolySubstError as exc:
            raise KeyError_(str(exc)) from exc
    if t == "aes-gcm":
        return doc
    raise KeyError_(f"Type de clé inconnu : {t!r}")


def dumps_compact(doc: dict[str, Any]) -> str:
    return json.dumps(stamp_schema(doc), ensure_ascii=False, separators=(",", ":"))
