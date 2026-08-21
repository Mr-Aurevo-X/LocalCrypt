from localcrypt.legal_accept import LEGAL_VERSION, is_legal_accepted, mark_legal_accepted
from localcrypt.support import SUPPORT_URLS, open_support, support_url


def test_support_urls_allowlisted():
    assert "paypal" in SUPPORT_URLS
    assert "revolut" in SUPPORT_URLS
    assert "discord" in SUPPORT_URLS
    assert "paypal.com" in SUPPORT_URLS["paypal"]
    assert support_url("paypal").startswith("https://")
    assert support_url("evil") == ""


def test_open_support_rejects_unknown(monkeypatch):
    called = {"n": 0}

    def fake_open(_url: str) -> bool:
        called["n"] += 1
        return True

    monkeypatch.setattr("localcrypt.support.webbrowser.open", fake_open)
    assert open_support("not-a-real-kind") is False
    assert called["n"] == 0
    assert open_support("paypal") is True
    assert called["n"] == 1


def test_legal_accept_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr("localcrypt.legal_accept.app_root", lambda: tmp_path)
    assert is_legal_accepted() is False
    mark_legal_accepted()
    assert is_legal_accepted() is True
    data = (tmp_path / "keys" / ".legal-accepted.json").read_text(encoding="utf-8")
    assert LEGAL_VERSION in data
    assert "LocalCrypt" in data
