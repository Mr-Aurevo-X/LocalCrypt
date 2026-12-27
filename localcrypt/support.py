# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Liens de soutien — Discord (navigateur) + dons crypto (presse-papiers).
"""
from __future__ import annotations

import webbrowser
from typing import Any
from urllib.parse import urlparse

from . import hub_update

SUPPORT_URLS = hub_update.SUPPORT_URLS
_ALLOWED_HOSTS = frozenset({"discord.com"})


def support_url(kind: str) -> str:
    return SUPPORT_URLS.get(str(kind or "").lower(), "")


def open_support(kind: str) -> bool:
    key = str(kind or "").lower()
    if key == "crypto":
        return False
    url = support_url(key)
    if not url:
        return False
    host = (urlparse(url).hostname or "").lower()
    if host not in _ALLOWED_HOSTS:
        return False
    webbrowser.open(url)
    return True


def open_source_url() -> bool:
    """Open the source code page (GPL: the source must stay one click away)."""
    from localcrypt import SOURCE_URL
    from localcrypt.release_notice import _ALLOWED_RELEASE_ORGS

    parsed = urlparse(SOURCE_URL)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() != "github.com":
        return False
    if parsed.path.strip("/").split("/")[0].lower() not in _ALLOWED_RELEASE_ORGS:
        return False
    webbrowser.open(SOURCE_URL)
    return True


def list_crypto_donations() -> dict[str, Any]:
    return hub_update.list_crypto_donations()


def copy_crypto_address(asset_id: str) -> dict[str, Any]:
    return hub_update.copy_crypto_address(asset_id)
