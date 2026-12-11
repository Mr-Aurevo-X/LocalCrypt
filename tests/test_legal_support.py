# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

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
    assert res.get("count", 0) >= 11
    ids = {a["id"] for a in res["assets"]}
    assert "btc" in ids and "eth" in ids

def test_copy_crypto_rejects_unknown():
    res = copy_crypto_address("not-real")
    assert res.get("ok") is False

def test_legal_accept_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr("localcrypt.legal_accept.app_root", lambda: tmp_path)
    assert is_legal_accepted() is False
    mark_legal_accepted()
    assert is_legal_accepted() is True
    data = (tmp_path / "keys" / ".legal-accepted.json").read_text(encoding="utf-8")
    assert LEGAL_VERSION in data
    assert "LocalCrypt" in data
