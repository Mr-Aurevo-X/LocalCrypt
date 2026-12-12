# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

from localcrypt.release_notice import (
    GITHUB_REPO,
    check_latest,
    is_remote_newer,
    normalize_version,
    open_release_url,
    read_local_version,
)


def test_normalize_version():
    assert normalize_version("1.4.1") == "v1.4.1"
    assert normalize_version("v1.4.1") == "v1.4.1"


def test_is_remote_newer():
    assert is_remote_newer("v1.5.0", "v1.4.1") is True
    assert is_remote_newer("v1.4.1", "v1.4.1") is False
    assert is_remote_newer("v1.4.0", "v1.4.1") is False


def test_read_local_version_from_version_json():
    ver = read_local_version()
    assert ver is not None
    assert ver.startswith("v")


def test_check_latest_skipped(monkeypatch):
    monkeypatch.setattr(
        "localcrypt.release_notice.is_github_update_check_enabled",
        lambda: False,
    )
    info = check_latest()
    assert info["ok"] is True
    assert info.get("skipped") is True
    assert info["updateAvailable"] is False


def test_check_latest_with_mock(monkeypatch):
    monkeypatch.setattr(
        "localcrypt.release_notice.is_github_update_check_enabled",
        lambda: True,
    )
    monkeypatch.setattr(
        "localcrypt.release_notice.read_local_version",
        lambda _app_dir=None: "v1.0.0",
    )

    def fake_api(repo: str):
        assert repo == GITHUB_REPO
        return {
            "tag_name": "v9.9.9",
            "html_url": f"https://github.com/{GITHUB_REPO}/releases/tag/v9.9.9",
            "assets": [],
        }

    monkeypatch.setattr("localcrypt.release_notice._api_latest_release", fake_api)
    info = check_latest()
    assert info["ok"] is True
    assert info["updateAvailable"] is True
    assert info["remote"] == "v9.9.9"


def test_open_release_url_rejects_evil(monkeypatch):
    monkeypatch.setattr("localcrypt.release_notice.webbrowser.open", lambda _u: True)
    bad = open_release_url("https://evil.example/releases/latest")
    assert bad["ok"] is False
    good = open_release_url(f"https://github.com/{GITHUB_REPO}/releases/latest")
    assert good["ok"] is True


def test_user_agent_names_app_version_and_source():
    from localcrypt import USER_AGENT, __version__

    assert USER_AGENT == f"LocalCrypt/{__version__} (+https://github.com/Mr-Aurevo-X/LocalCrypt)"


def test_version_json_matches_package_version():
    import json
    from pathlib import Path

    from localcrypt import __version__

    data = json.loads((Path(__file__).resolve().parents[1] / "version.json").read_text(encoding="utf-8"))
    assert data["suiteVersion"] == f"v{__version__}"


def test_unreadable_shared_settings_are_never_overwritten(monkeypatch, tmp_path):
    import pytest

    from localcrypt import release_notice

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = release_notice.user_settings_path()
    path.parent.mkdir(parents=True)
    path.write_text("{ broken by another app", encoding="utf-8")
    with pytest.raises(release_notice.SettingsUnreadable):
        release_notice.set_github_update_check(False)
    with pytest.raises(release_notice.SettingsUnreadable):
        release_notice.set_suite_language("en")
    assert path.read_text(encoding="utf-8") == "{ broken by another app"
    assert release_notice.suite_language() == "fr"


def test_suite_language_is_merged_into_shared_settings(monkeypatch, tmp_path):
    import json

    from localcrypt import release_notice

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = release_notice.user_settings_path()
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"otherApp": {"x": 1}, "language": "fr"}), encoding="utf-8")
    assert release_notice.set_suite_language("EN") == "en"
    assert release_notice.suite_language() == "en"
    assert json.loads(path.read_text(encoding="utf-8")) == {"otherApp": {"x": 1}, "language": "en"}
    assert [p.name for p in path.parent.iterdir()] == ["user-settings.json"]
