"""Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.

SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
Author: Mr-Aurevo-X | https://github.com/Mr-Aurevo-X

Liens de soutien (dons / contact) — allowlist stricte, ouverture navigateur volontaire.
"""

from __future__ import annotations

import webbrowser
from urllib.parse import urlparse

SUPPORT_URLS: dict[str, str] = {
    "discord": "https://discord.com/users/406891052516114442",
    "paypal": "https://www.paypal.com/paypalme/aurevo1",
    "revolut": "https://revolut.me/mr_aurevo_x",
}

_ALLOWED_HOSTS = frozenset(
    {
        "discord.com",
        "www.paypal.com",
        "paypal.com",
        "revolut.me",
    }
)


def support_url(kind: str) -> str:
    return SUPPORT_URLS.get(str(kind or "").lower(), "")


def open_support(kind: str) -> bool:
    """Ouvre un lien de soutien allowlisté. Retourne False si refusé."""
    url = support_url(kind)
    if not url:
        return False
    host = (urlparse(url).hostname or "").lower()
    if host not in _ALLOWED_HOSTS:
        return False
    webbrowser.open(url)
    return True
