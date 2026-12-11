# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Chemins locaux de l'application (portable USB-friendly)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def app_root() -> Path:
    """Racine du projet LocalCrypt (dossier contenant LANCER.bat / keys/).

    Exe PyInstaller : dossier de l'exe (keys/, exports/ persistants), jamais le
    dossier temporaire _MEIPASS qui est supprime a la fermeture.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    # LocalCrypt/paths.py → parent package dir → project root
    return Path(__file__).resolve().parent.parent


def resource_root() -> Path:
    """Fichiers en lecture seule embarques (legal/, version.json)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if getattr(sys, "frozen", False) and meipass:
        return Path(meipass)
    return app_root()


def keys_dir() -> Path:
    path = app_root() / "keys"
    path.mkdir(parents=True, exist_ok=True)
    return path


def user_keys_dir() -> Path:
    """Clés créées par l'utilisateur (faciles à retrouver)."""
    path = keys_dir() / "mes-cles"
    path.mkdir(parents=True, exist_ok=True)
    return path


def exports_dir() -> Path:
    path = app_root() / "exports"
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
