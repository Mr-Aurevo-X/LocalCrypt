# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Construit LocalCrypt.zip pour une release GitHub.

N'emballe que des fichiers suivis par git, jamais le dossier keys/ (ni exemples ni cles :
l'app le cree au premier lancement), ni exports/, logs/, .venv, __pycache__.
Inclut legal/ (CGU lues au premier lancement) et ui/ (interface web), et ajoute le
marqueur LocalCrypt.portable : le zip garde ses donnees dans son propre dossier (keys/,
exports/), alors que l'exe installe les range dans %LOCALAPPDATA%\\LocalCrypt\\.

Usage : python scripts/package-zip.py [dossier_de_sortie]
"""
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = [
    "LANCER.bat", "LANCER.sh", "README.md", "CHANGELOG.md", "requirements.txt", "version.json",
    "LICENSE", "NOTICE", "LICENSE.fr.md", "TRADEMARK.md", "SECURITY.md", "TERMS.md", "PRIVACY.md",
    "THIRD_PARTY_NOTICES.md", "legal", "ui",
    "localcrypt/*.py", "localcrypt/*.json",
]
PORTABLE_MARKER = "LocalCrypt.portable"
PORTABLE_TEXT = (
    "This file makes LocalCrypt portable: your vault, keys and exports stay in this folder\n"
    "(keys/, exports/). Delete it to keep them in %LOCALAPPDATA%\\LocalCrypt\\ instead.\n"
    "\n"
    "Ce fichier rend LocalCrypt portable : coffre, cles et exports restent dans ce dossier\n"
    "(keys/, exports/). Supprimez-le pour les ranger plutot dans %LOCALAPPDATA%\\LocalCrypt\\.\n"
)
FORBIDDEN_DIRS = {"keys", "exports", "logs", ".venv", ".venv-build", "build", "dist"}
FORBIDDEN_EXT = (".vault", ".enc", ".log", ".env")


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    files = subprocess.run(
        ["git", "ls-files", *PATTERNS], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.split()
    forbidden = [f for f in files if f.split("/")[0] in FORBIDDEN_DIRS or f.endswith(FORBIDDEN_EXT)]
    if forbidden:
        sys.exit(f"refus : fichiers utilisateur dans le zip : {forbidden}")
    if not any(f.startswith("legal/") for f in files):
        sys.exit("legal/ absent : la fenetre des CGU afficherait 'Fichier manquant'")
    if "ui/index.html" not in files:
        sys.exit("ui/ absent : l'interface ne pourrait pas s'ouvrir")
    out = out_dir / "LocalCrypt.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(ROOT / f, f"LocalCrypt/{f}")
        z.writestr(f"LocalCrypt/{PORTABLE_MARKER}", PORTABLE_TEXT)
    print(f"{out} : {len(files) + 1} fichiers, {out.stat().st_size} octets")


if __name__ == "__main__":
    main()
