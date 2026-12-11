# Licences : LocalCrypt

LocalCrypt : GNU General Public License v3.0 ou ultérieure (`LICENSE`). Copyright (C) 2026 Mr-Aurevo-X.
Code source : https://github.com/Mr-Aurevo-X/LocalCrypt

Composants tiers utilisés par LocalCrypt (inclus dans l'exe Windows), chacun sous sa propre licence :

- Python et sa bibliothèque standard, dont tkinter : PSF License
- Tcl/Tk : licence Tcl/Tk (type BSD)
- cryptography (pyca), pour AES-256-GCM et Argon2id : Apache-2.0 ou BSD-3-Clause
- cffi : MIT-0 ; pycparser : BSD-3-Clause
- OpenSSL (via cryptography et Python) : Apache-2.0
- qrcode : BSD-3-Clause
- Pillow et ses bibliothèques d'images : MIT-CMU (HPND) et leurs propres licences
- pyzbar : MIT ; bibliothèques ZBar et libiconv : LGPL-2.1-or-later (DLL séparées, non modifiées)
- Chargeur PyInstaller (exe Windows) : GPL-2.0-or-later avec exception pour le chargeur
- libffi : MIT ; zlib : licence zlib
- Runtime Microsoft Visual C++ : conditions de redistribution Microsoft (bibliothèque système)

Liste détaillée et textes : `THIRD_PARTY_NOTICES.md` dans le code source.
