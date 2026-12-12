# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Where LocalCrypt finds its program files and keeps its data.

Installed (the default): the data (vault, keys, exports, terms acceptance) lives in a folder
of the user, %LOCALAPPDATA%\\LocalCrypt\\ on Windows, never next to the program: an
install in Program Files is read-only. Not %APPDATA%: a key vault must not roam to other
machines with a roaming profile, and the suite already keeps its settings in %LOCALAPPDATA%.

Portable (the zip): only when a LocalCrypt.portable file sits next to the program, the
data stays in that folder (keys/, exports/), so it can travel on a USB stick.

An older install kept its data next to LocalCrypt.exe: prepare_data_dir() copies it once
into the user folder, never overwrites a file and never deletes the old copy.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

APP_FOLDER = "LocalCrypt"
PORTABLE_MARKER = "LocalCrypt.portable"
COPIED_MARK = ".copied-from-app-folder.json"


class DataDirError(OSError):
    """The data folder cannot be created or written to."""

    def __init__(self, path: Path) -> None:
        super().__init__(f"Data folder not writable: {path}")
        self.path = path


def _is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_root() -> Path:
    """Folder of the program: the exe's folder, or the source folder (LANCER.bat)."""
    if _is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_root() -> Path:
    """Read-only files bundled with the program (ui/, legal/, version.json), absolute."""
    meipass = getattr(sys, "_MEIPASS", None)
    if _is_frozen() and meipass:
        # resolve(): PyInstaller can give a relative folder (seen when TEMP did not exist).
        return Path(meipass).resolve()
    return app_root()


def is_portable() -> bool:
    return (app_root() / PORTABLE_MARKER).is_file()


def user_data_root() -> Path:
    """The user's own data folder for LocalCrypt (not created here)."""
    local = os.environ.get("LOCALAPPDATA", "")
    if local and Path(local).is_absolute():
        return Path(local) / APP_FOLDER
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_FOLDER
    xdg = os.environ.get("XDG_DATA_HOME", "")
    if xdg and Path(xdg).is_absolute():
        return Path(xdg) / APP_FOLDER
    return Path.home() / ".local" / "share" / APP_FOLDER


def data_root() -> Path:
    return app_root() if is_portable() else user_data_root()


def copy_from_app_folder(root: Path) -> list[Path]:
    """Copy keys/ and exports/ left next to the exe by an older install into root.

    Once only (a mark file remembers it), only for the installed exe, never overwriting a
    file and never deleting anything: the old copy stays where it was.
    """
    source = app_root()
    mark = root / COPIED_MARK
    if not _is_frozen() or source.resolve() == root.resolve() or mark.exists():
        return []
    copied: list[Path] = []
    for name in ("keys", "exports"):
        src = source / name
        if not src.is_dir():
            continue
        for item in sorted(src.rglob("*")):
            if not item.is_file():
                continue
            dest = root / name / item.relative_to(src)
            if dest.exists():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, dest)
            copied.append(dest)
    mark.write_text(
        json.dumps(
            {
                "from": str(source),
                "files": len(copied),
                "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return copied


def prepare_data_dir() -> Path:
    """Create the data folder, bring over an older install's data, check it is writable.

    Raises DataDirError, with the folder, when any of it fails.
    """
    root = data_root()
    try:
        root.mkdir(parents=True, exist_ok=True)
        if not is_portable():
            copy_from_app_folder(root)
        (root / "keys" / "mes-cles").mkdir(parents=True, exist_ok=True)
        (root / "exports").mkdir(parents=True, exist_ok=True)
        probe = root / "keys" / f".write-test-{os.getpid()}"
        probe.write_bytes(b"")
        probe.unlink()
    except OSError as exc:
        raise DataDirError(root) from exc
    return root


def keys_dir() -> Path:
    path = data_root() / "keys"
    path.mkdir(parents=True, exist_ok=True)
    return path


def user_keys_dir() -> Path:
    """Clés créées par l'utilisateur (faciles à retrouver)."""
    path = keys_dir() / "mes-cles"
    path.mkdir(parents=True, exist_ok=True)
    return path


def exports_dir() -> Path:
    path = data_root() / "exports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def open_in_file_manager(path: Path) -> None:
    path = path.resolve()
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
    target = str(path if path.is_dir() else path.parent)
    if sys.platform.startswith("win"):
        os.startfile(target)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", target], check=False)
    else:
        subprocess.run(["xdg-open", target], check=False)


def list_key_files() -> list[Path]:
    """Liste les JSON de clés sous keys/ (récursif léger)."""
    root = keys_dir()
    files = sorted(root.rglob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [p for p in files if p.name.lower() != "readme-keys.md"]
