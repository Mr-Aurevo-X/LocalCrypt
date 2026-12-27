# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Vérif lecture seule GitHub Latest sur le repo LocalCrypt.
Notification + lien navigateur — jamais de téléchargement automatique.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

from localcrypt import USER_AGENT
from localcrypt.paths import app_root

GITHUB_REPO = "Mr-Aurevo-X/LocalCrypt"
_ALLOWED_API_HOSTS = frozenset({"api.github.com"})
_ALLOWED_RELEASE_HOSTS = frozenset({"github.com", "www.github.com"})
# The repositories are moving from Mr-Aurevo-X to MrAurevo. GitHub redirects the old address, and
# html_url then names the new owner. Exact names only, compared in lower case.
_ALLOWED_RELEASE_ORGS = frozenset({"mr-aurevo-x", "mraurevo"})
_ALLOWED_REPOS = frozenset({GITHUB_REPO})


def normalize_version(raw: str | None) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if s.lower().startswith("v") and len(s) > 1 and s[1].isdigit():
        return s
    if s and s[0].isdigit():
        return f"v{s}"
    return s


def _version_tuple(raw: str | None) -> tuple[int, ...]:
    s = normalize_version(raw)
    if s.lower().startswith("v"):
        s = s[1:]
    parts: list[int] = []
    for piece in s.replace("-", ".").split("."):
        if not piece:
            continue
        digits = ""
        for ch in piece:
            if ch.isdigit():
                digits += ch
            else:
                break
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts) if parts else (0,)


def is_remote_newer(remote: str | None, local: str | None) -> bool:
    return _version_tuple(remote) > _version_tuple(local)


def localappdata_root() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local"))


def user_settings_path() -> Path:
    return localappdata_root() / "Mr-Aurevo-X" / "user-settings.json"


class SettingsUnreadable(Exception):
    """user-settings.json exists but cannot be parsed: writing would erase it."""


def _load_user_settings() -> dict[str, Any]:
    path = user_settings_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SettingsUnreadable(str(exc)) from exc
    if not isinstance(data, dict):
        raise SettingsUnreadable("user-settings.json is not an object")
    return data


def read_user_settings() -> dict[str, Any]:
    try:
        return _load_user_settings()
    except SettingsUnreadable:
        return {}


def write_user_settings_merge(patch: dict[str, Any]) -> dict[str, Any]:
    """Merge `patch` into the settings file shared by every Mr-Aurevo-X app.

    A file that cannot be parsed is left untouched (SettingsUnreadable) instead of
    being replaced by `patch` alone, and the new content goes through a temporary
    file + os.replace so a crash never leaves half a file.
    """
    current = _load_user_settings()
    current.update(patch or {})
    path = user_settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    return current


def is_github_update_check_enabled() -> bool:
    """Défaut True — opt-out via user-settings.checkGithubUpdates = false."""
    val = read_user_settings().get("checkGithubUpdates")
    if val is None:
        return True
    return bool(val)


def set_github_update_check(enabled: bool) -> dict[str, Any]:
    return write_user_settings_merge({"checkGithubUpdates": bool(enabled)})


def suite_language() -> str:
    """Language shared by the Mr-Aurevo-X apps: "fr" (default) or "en"."""
    lang = str(read_user_settings().get("language") or "").strip().lower()
    return lang if lang in ("fr", "en") else "fr"


def set_suite_language(language: str) -> str:
    lang = str(language or "").strip().lower()
    if lang not in ("fr", "en"):
        raise ValueError("Langue inconnue.")
    write_user_settings_merge({"language": lang})
    return lang


def read_local_version(app_dir: Path | None = None) -> str | None:
    roots: list[Path] = [Path(app_dir) if app_dir else app_root()]
    if getattr(sys, "frozen", False):
        meipass = Path(getattr(sys, "_MEIPASS", ""))
        if meipass.is_dir() and meipass not in roots:
            roots.append(meipass)
    for root in roots:
        path = root / "version.json"
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        tag = str(
            data.get("suiteVersion") or data.get("tag") or data.get("version") or ""
        ).strip()
        if tag:
            return normalize_version(tag) or tag
    try:
        from localcrypt import __version__

        return normalize_version(__version__)
    except Exception:  # noqa: BLE001
        return None


def _assert_api_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"non-HTTPS URL rejected: {url!r}")
    host = (parsed.hostname or "").lower()
    if host not in _ALLOWED_API_HOSTS:
        raise ValueError(f"host not allowlisted: {host!r}")


def _api_latest_release(repo: str) -> dict[str, Any]:
    if repo not in _ALLOWED_REPOS:
        raise ValueError(f"release repo not allowlisted: {repo!r}")
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    _assert_api_url(url)
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=8) as resp:  # nosec B310
        return json.loads(resp.read().decode("utf-8"))


def check_latest(app_dir: Path | None = None) -> dict[str, Any]:
    """Compare version.json locale à GitHub Latest. Ne télécharge jamais."""
    local = read_local_version(app_dir)

    if not is_github_update_check_enabled():
        return {
            "ok": True,
            "updateAvailable": False,
            "skipped": True,
            "reason": "checkGithubUpdates disabled",
            "local": local,
            "repo": GITHUB_REPO,
            "checkGithubUpdates": False,
            "message": "Vérification des mises à jour désactivée.",
            "error": None,
        }

    last_err = None
    try:
        raw = _api_latest_release(GITHUB_REPO)
        tag = str(raw.get("tag_name") or "").strip()
        html = str(raw.get("html_url") or "").strip() or (
            f"https://github.com/{GITHUB_REPO}/releases/latest"
        )
        chosen = {
            "repo": GITHUB_REPO,
            "tag": tag,
            "remote": normalize_version(tag) or tag,
            "releaseUrl": html,
        }
        if not chosen["remote"]:
            chosen = None
    except urllib.error.HTTPError as exc:
        last_err = f"HTTP {exc.code}"
        chosen = None
    except Exception as exc:  # noqa: BLE001
        last_err = str(exc)
        chosen = None

    if not chosen:
        return {
            "ok": False,
            "updateAvailable": False,
            "error": last_err or "no release",
            "local": local,
            "repo": GITHUB_REPO,
            "checkGithubUpdates": True,
            "message": (
                "Aucune release GitHub accessible pour l’instant "
                f"(local {local or '?'})."
            ),
        }

    remote = str(chosen.get("remote") or "")
    available = bool(remote) and is_remote_newer(remote, local)
    return {
        "ok": True,
        "error": None,
        "updateAvailable": available,
        "local": local,
        "remote": remote,
        "repo": chosen.get("repo"),
        "releaseUrl": chosen.get("releaseUrl"),
        "checkGithubUpdates": True,
        "message": (
            f"Nouvelle version {remote} (installée : {local or '?'})"
            if available
            else f"À jour ({local or '?'})"
        ),
    }


def open_release_url(url: str) -> dict[str, Any]:
    """Ouvre une page release GitHub Mr-Aurevo-X allowlistée."""
    raw = (url or "").strip()
    parsed = urllib.parse.urlparse(raw)
    host = (parsed.hostname or "").lower()
    parts = [p for p in (parsed.path or "").split("/") if p]
    org = parts[0].lower() if parts else ""
    if (
        parsed.scheme != "https"
        or host not in _ALLOWED_RELEASE_HOSTS
        or org not in _ALLOWED_RELEASE_ORGS
        or "/releases" not in (parsed.path or "").lower()
    ):
        return {"ok": False, "error": "release URL rejected"}
    try:
        webbrowser.open(raw)
        return {"ok": True, "url": raw}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc), "url": raw}
