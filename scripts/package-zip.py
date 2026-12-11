# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Construit LocalCrypt.zip pour une release GitHub.

N'emballe que des fichiers suivis par git : jamais les cles perso de keys/mes-cles,
ni .venv, ni __pycache__. Inclut legal/ (lu par la fenetre des CGU au premier lancement).

Usage : python scripts/package-zip.py [dossier_de_sortie]
"""
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = [
    "LANCER.bat", "LANCER.sh", "README.md", "requirements.txt", "version.json",
    "LICENSE", "NOTICE", "LICENSE.fr.md", "TRADEMARK.md", "SECURITY.md", "legal", "keys",
    "localcrypt/*.py", "localcrypt/*.json",
]


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    files = subprocess.run(
        ["git", "ls-files", *PATTERNS], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.split()
    if not any(f.startswith("legal/") for f in files):
        sys.exit("legal/ absent : la fenetre des CGU afficherait 'Fichier manquant'")
    out = out_dir / "LocalCrypt.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(ROOT / f, f"LocalCrypt/{f}")
    print(f"{out} : {len(files)} fichiers, {out.stat().st_size} octets")


if __name__ == "__main__":
    main()
