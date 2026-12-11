# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Kit de partage ZIP : clé + QR + LISEZMOI."""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

from localcrypt.keys import save_json
from localcrypt.qr_share import QrShareError, contains_raw_secret, save_qr_png

LISEZMOI = """LocalCrypt — kit de partage de clé
================================

1. Installez / lancez LocalCrypt sur cet ordinateur (LANCER.bat ou LANCER.sh).
2. Ouvrez l'onglet adapté (Codages ludiques = substitution, AES = chiffrement).
3. Importez le fichier .json de clé, OU le PNG du QR (Importer depuis image QR).
4. Si la clé utilise une passphrase (Argon2id), saisissez la MÊME passphrase
   que sur l'ordinateur d'origine. Elle n'est PAS dans ce kit.
5. Déchiffrez / décodez votre message ou fichier.

Rappel : Morse, binaire, substitution et Substitution+ sont des codages NON SÛRS
(jeu, apprentissage). Seul AES-GCM protège vraiment un contenu, si la passphrase est forte.
Passphrase perdue = données perdues : aucune récupération possible.

LocalCrypt fonctionne 100 % en local, sans réseau.
"""


def export_share_kit(dest_zip: Path, key_doc: dict[str, Any], *, key_filename: str) -> None:
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = dest_zip.with_suffix(".kit_tmp")
    tmp_dir.mkdir(exist_ok=True)
    try:
        json_path = tmp_dir / key_filename
        save_json(json_path, key_doc)
        png_path = tmp_dir / (Path(key_filename).stem + ".png")
        qr_ok = True
        try:
            save_qr_png(key_doc, png_path)
        except QrShareError:
            qr_ok = False
            if png_path.exists():
                png_path.unlink()

        readme = LISEZMOI
        if contains_raw_secret(key_doc):
            readme += "\nATTENTION : cette clé raw contient le secret dans le JSON/QR.\n"
        if not qr_ok:
            readme += "\nNote : QR non inclus (clé trop volumineuse) — utilisez le JSON.\n"
        readme_path = tmp_dir / "LISEZMOI.txt"
        readme_path.write_text(readme, encoding="utf-8")

        with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(json_path, arcname=key_filename)
            zf.write(readme_path, arcname="LISEZMOI.txt")
            if qr_ok and png_path.exists():
                zf.write(png_path, arcname=png_path.name)
    finally:
        for p in tmp_dir.glob("*"):
            p.unlink(missing_ok=True)
        tmp_dir.rmdir()


def kit_has_expected_members(zip_path: Path) -> bool:
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    return "LISEZMOI.txt" in names and any(n.endswith(".json") for n in names)
