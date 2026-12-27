# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Kit de partage ZIP : clé + QR + LISEZMOI."""

from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path
from typing import Any

from localcrypt.keys import save_json
from localcrypt.qr_share import QrShareError, contains_raw_secret, save_qr_png

LISEZMOI = """LocalCrypt — kit de partage de clé / key share kit
=================================================

FRANÇAIS

1. Installez / lancez LocalCrypt sur cet ordinateur (LANCER.bat ou LANCER.sh).
2. Ouvrez la bonne page (Codages ludiques = substitution, Chiffrement AES = AES).
3. Importez le fichier .json de clé, OU le PNG du QR (« Importer un QR… »).
4. Si la clé utilise une passphrase (Argon2id), saisissez la MÊME passphrase
   que sur l'ordinateur d'origine. Elle n'est PAS dans ce kit.
5. Déchiffrez / décodez votre message ou fichier.

Rappel : Morse, binaire, substitution et Substitution+ sont des codages NON SÛRS
(jeu, apprentissage). Seul AES-GCM protège vraiment un contenu, si la passphrase est forte.
Passphrase perdue = données perdues : aucune récupération possible.

LocalCrypt fonctionne 100 % en local, sans réseau.

ENGLISH

1. Install / start LocalCrypt on this computer (LANCER.bat or LANCER.sh).
2. Open the right page (Fun encodings = substitution, AES encryption = AES).
3. Import the key .json file, OR the QR code PNG ("Import a QR code…").
4. If the key uses a passphrase (Argon2id), type the SAME passphrase as on the
   original computer. It is NOT in this kit.
5. Decrypt / decode your message or file.

Reminder: Morse, binary, substitution and Substitution+ are NOT SECURE encodings
(fun, learning). Only AES-GCM really protects content, if the passphrase is strong.
Lost passphrase = lost data: there is no way to recover it.

LocalCrypt runs 100 % locally, with no network.
"""


def export_share_kit(dest_zip: Path, key_doc: dict[str, Any], *, key_filename: str) -> None:
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    # A new folder of its own: nothing that was already there is used or deleted.
    with tempfile.TemporaryDirectory(prefix=dest_zip.stem + ".", dir=dest_zip.parent) as tmp:
        tmp_dir = Path(tmp)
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


def kit_has_expected_members(zip_path: Path) -> bool:
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    return "LISEZMOI.txt" in names and any(n.endswith(".json") for n in names)
