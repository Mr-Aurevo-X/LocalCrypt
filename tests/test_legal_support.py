# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

import re

from localcrypt.legal_accept import LEGAL_VERSION, is_legal_accepted, mark_legal_accepted
from localcrypt.support import (
    SUPPORT_URLS,
    copy_crypto_address,
    list_crypto_donations,
    open_support,
    support_url,
)

def test_support_urls_allowlisted():
    assert "discord" in SUPPORT_URLS
    assert "paypal" not in SUPPORT_URLS
    assert "revolut" not in SUPPORT_URLS
    assert support_url("discord").startswith("https://")
    assert support_url("evil") == ""

def test_open_support_rejects_unknown(monkeypatch):
    called = {"n": 0}

    def fake_open(_url: str) -> bool:
        called["n"] += 1
        return True

    monkeypatch.setattr("localcrypt.support.webbrowser.open", fake_open)
    assert open_support("not-a-real-kind") is False
    assert called["n"] == 0
    assert open_support("discord") is True
    assert called["n"] == 1
    assert open_support("crypto") is False

def test_crypto_donations_catalog():
    res = list_crypto_donations()
    assert res.get("ok") is True
    symbols = {a["symbol"] for a in res["assets"]}
    assert symbols == {"BTC", "ETH", "SOL", "XRP", "LTC", "DOGE", "BCH", "USDT", "USDC", "HYPE", "XLM"}

def test_copy_crypto_rejects_unknown():
    res = copy_crypto_address("not-real")
    assert res.get("ok") is False

def test_legal_accept_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr("localcrypt.paths.data_root", lambda: tmp_path)
    assert is_legal_accepted() is False
    mark_legal_accepted()
    assert is_legal_accepted() is True
    data = (tmp_path / "keys" / ".legal-accepted.json").read_text(encoding="utf-8")
    assert LEGAL_VERSION in data
    assert "LocalCrypt" in data


def test_open_source_url_points_to_official_repo(monkeypatch):
    opened: list[str] = []
    monkeypatch.setattr("localcrypt.support.webbrowser.open", lambda url: opened.append(url) or True)
    from localcrypt import SOURCE_URL
    from localcrypt.support import open_source_url

    assert open_source_url() is True
    assert opened == [SOURCE_URL] == ["https://github.com/Mr-Aurevo-X/LocalCrypt"]


def test_legal_texts_are_gpl_and_in_sync():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    for name in ("terms.fr.md", "terms.en.md", "mentions.fr.md", "notices.fr.md", "localcrypt.fr.md", "localcrypt.en.md"):
        text = (root / "legal" / name).read_text(encoding="utf-8")
        assert "GPL" in text, name
        assert "PolyForm Noncommercial License 1.0.0 (`LICENSE`)" not in text, name
    # The repo's TERMS.md and the copies shipped in the app (legal/terms.*) name Belgian law.
    terms = (root / "TERMS.md").read_text(encoding="utf-8")
    shipped = (root / "legal" / "terms.en.md").read_text(encoding="utf-8")
    assert "Belgian law" in terms and "French law" not in terms
    # The shipped copies show the publisher as Mr-Aurevo (paths and links keep the real name);
    # the repo's TERMS.md and PRIVACY.md have not been renamed yet.
    def shown(text):
        return re.sub(r"(?<![\\/])Mr-Aurevo-X(?![\\/])", "Mr-Aurevo", text)

    assert shown(terms) == shipped
    privacy = (root / "PRIVACY.md").read_text(encoding="utf-8")
    assert shown(privacy) == (root / "legal" / "privacy.en.md").read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in (root / "LICENSE").read_text(encoding="utf-8")
