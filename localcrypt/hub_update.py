# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Support links and crypto donation addresses (read from crypto_donations.json)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from localcrypt import clipboard

SUPPORT_URLS: dict[str, str] = {
    "discord": "https://discord.com/users/406891052516114442",
}

_CRYPTO_JSON_NAME = "crypto_donations.json"
_CRYPTO_CACHE: list[dict[str, Any]] | None = None

def _crypto_json_candidates() -> list[Path]:
    here = Path(__file__).resolve().parent
    return [
        here / _CRYPTO_JSON_NAME,
        here.parent / _CRYPTO_JSON_NAME,
        Path(getattr(sys, "_MEIPASS", "")) / _CRYPTO_JSON_NAME
        if getattr(sys, "_MEIPASS", None)
        else Path(),
    ]

def load_crypto_donations() -> list[dict[str, Any]]:
    """Load allowlisted crypto tip addresses from adjacent JSON."""
    global _CRYPTO_CACHE
    if _CRYPTO_CACHE is not None:
        return list(_CRYPTO_CACHE)
    for path in _crypto_json_candidates():
        if not path or not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            continue
        assets = data.get("assets") if isinstance(data, dict) else None
        if not isinstance(assets, list):
            continue
        out: list[dict[str, Any]] = []
        for row in assets:
            if not isinstance(row, dict):
                continue
            aid = str(row.get("id") or "").strip().lower()
            addr = str(row.get("address") or "").strip()
            if not aid or not addr:
                continue
            item: dict[str, Any] = {
                "id": aid,
                "symbol": str(row.get("symbol") or "").strip(),
                "name": str(row.get("name") or "").strip(),
                "network": str(row.get("network") or "").strip(),
                "address": addr,
            }
            note = str(row.get("note") or "").strip()
            if note:
                item["note"] = note
            out.append(item)
        if out:
            _CRYPTO_CACHE = out
            return list(out)
    _CRYPTO_CACHE = []
    return []

def list_crypto_donations() -> dict[str, Any]:
    assets = load_crypto_donations()
    return {"ok": True, "assets": assets, "count": len(assets)}

def copy_crypto_address(asset_id: str) -> dict[str, Any]:
    """Copy a catalogued donation address to the clipboard. Never accepts raw addresses."""
    key = (asset_id or "").strip().lower()
    if not key:
        return {"ok": False, "error": "missing asset id"}
    match: dict[str, Any] | None = None
    for row in load_crypto_donations():
        if row.get("id") == key:
            match = row
            break
    if not match:
        return {"ok": False, "error": f"unknown asset: {asset_id!r}"}
    address = str(match.get("address") or "")
    if not address:
        return {"ok": False, "error": "empty address"}
    try:
        clipboard.set_text(address)
    except (clipboard.ClipboardError, OSError, subprocess.SubprocessError) as exc:
        return {"ok": False, "error": str(exc), "asset": key}
    return {
        "ok": True,
        "asset": key,
        "symbol": match.get("symbol"),
        "network": match.get("network"),
        "preview": address[:8] + "..." + address[-6:] if len(address) > 16 else address,
    }
