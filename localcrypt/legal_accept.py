"""Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.

SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
Author: Mr-Aurevo-X | https://github.com/Mr-Aurevo-X

Acceptation CGU / licence au premier lancement.
"""

from __future__ import annotations

import json
from pathlib import Path

from localcrypt.paths import app_root

LEGAL_VERSION = "2026.1"


def _accept_path() -> Path:
    return app_root() / "keys" / ".legal-accepted.json"


def is_legal_accepted() -> bool:
    path = _accept_path()
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return data.get("accepted") is True and data.get("version") == LEGAL_VERSION


def mark_legal_accepted() -> None:
    path = _accept_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "accepted": True,
        "version": LEGAL_VERSION,
        "product": "LocalCrypt",
        "license": "PolyForm-Noncommercial-1.0.0",
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
