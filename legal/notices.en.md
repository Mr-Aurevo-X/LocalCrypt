# Licenses: LocalCrypt

LocalCrypt: GNU General Public License v3.0 or later (`LICENSE`). Copyright (C) 2026 Mr-Aurevo-X.
Source code: https://github.com/Mr-Aurevo-X/LocalCrypt

Third-party components used by LocalCrypt (bundled in the Windows exe), each under its own license:

- Python and its standard library: PSF License
- pywebview (window for the web interface): BSD-3-Clause; pythonnet, clr_loader, bottle, proxy_tools: MIT;
  typing_extensions: PSF License
- Microsoft WebView2 SDK DLLs (shipped by pywebview): BSD-3-Clause-style license, Microsoft Corporation.
  The WebView2 runtime itself and .NET Framework are part of Windows and are not bundled
- Outfit and JetBrains Mono fonts: SIL Open Font License 1.1
- cryptography (pyca), for AES-256-GCM and Argon2id: Apache-2.0 OR BSD-3-Clause
- cffi: MIT-0; pycparser: BSD-3-Clause
- OpenSSL (through cryptography and Python): Apache-2.0
- qrcode: BSD-3-Clause
- Pillow and its image libraries: MIT-CMU (HPND) and their own licenses
- pyzbar: MIT; ZBar and libiconv libraries: LGPL-2.1-or-later (separate, unmodified DLLs)
- PyInstaller bootloader (Windows exe): GPL-2.0-or-later with the bootloader exception
- libffi: MIT; zlib: zlib License
- Microsoft Visual C++ runtime: Microsoft redistribution terms (system library)

Detailed list and texts: `THIRD_PARTY_NOTICES.md` in the source code.
