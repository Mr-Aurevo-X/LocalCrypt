# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""Write THIRD_PARTY_NOTICES.md from the components bundled in LocalCrypt.exe.

Run it with the build environment's Python, after Build.cmd:

    .venv-build\\Scripts\\python.exe scripts\\third-party-notices.py
"""

from __future__ import annotations

import importlib.metadata as md
import ssl
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "THIRD_PARTY_NOTICES.md"

# Python packages that PyInstaller puts inside LocalCrypt.exe.
BUNDLED_PACKAGES = [
    ("cryptography", "AES-256-GCM and Argon2id (includes a statically linked OpenSSL and Rust crates)"),
    ("cffi", "C bindings used by cryptography"),
    ("qrcode", "QR code generation"),
    ("pillow", "Image handling for QR codes (includes its bundled image libraries)"),
    ("pyzbar", "QR code reading (ships the ZBar and libiconv DLLs)"),
    ("pywebview", "Window that shows the web interface (ships the WebView2 SDK DLLs)"),
    ("pythonnet", "Bridge to .NET used by pywebview on Windows (ships Python.Runtime.dll)"),
    ("clr_loader", "Loads the .NET runtime for pythonnet (ships ClrLoader.dll)"),
    ("bottle", "Imported by pywebview; LocalCrypt starts no server"),
    ("proxy_tools", "Helper used by pywebview"),
    ("typing_extensions", "Typing helpers used by pywebview"),
    ("pycparser", "C parser used by cffi"),
    ("setuptools", "Pulled in through cffi (with its vendored jaraco, more_itertools, packaging, tomli, wheel, backports)"),
    ("packaging", "Version parsing, pulled in through setuptools"),
    ("pyinstaller", "Bootloader that starts LocalCrypt.exe"),
]

LICENSES = Path(__file__).resolve().parent / "licenses"
FONTS = ROOT / "ui" / "fonts"

# proxy_tools declares the MIT license in its metadata but ships no license file.
MIT_TEXT = """\
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

ZLIB_LICENSE = """\
(C) 1995-2024 Jean-loup Gailly and Mark Adler

This software is provided 'as-is', without any express or implied
warranty.  In no event will the authors be held liable for any damages
arising from the use of this software.

Permission is granted to anyone to use this software for any purpose,
including commercial applications, and to alter it and redistribute it
freely, subject to the following restrictions:

1. The origin of this software must not be misrepresented; you must not
   claim that you wrote the original software. If you use this software
   in a product, an acknowledgment in the product documentation would be
   appreciated but is not required.
2. Altered source versions must be plainly marked as such, and must not be
   misrepresented as being the original software.
3. This notice may not be removed or altered from any source distribution.
"""

LICENSE_HINTS = ("licen", "copying", "notice")


# Packages whose metadata does not carry a short SPDX expression.
LICENSE_OVERRIDES = {
    "qrcode": "BSD-3-Clause",
    "pyinstaller": "GPL-2.0-or-later WITH Bootloader-exception",
    "pywebview": "BSD-3-Clause",
    "clr_loader": "MIT",
    "bottle": "MIT",
    "proxy_tools": "MIT",
}


def _license_of(dist: md.Distribution) -> str:
    meta = dist.metadata
    override = LICENSE_OVERRIDES.get(meta["Name"].lower())
    if override:
        return override
    expr = meta.get("License-Expression")
    if expr:
        return expr
    text = (meta.get("License") or "").strip().splitlines()
    return text[0] if text else "see license text below"


def _license_files(dist: md.Distribution) -> list[tuple[str, str]]:
    out = []
    for f in dist.files or []:
        name = str(f)
        base = name.rsplit("/", 1)[-1].lower()
        if not any(h in base for h in LICENSE_HINTS):
            continue
        if base.endswith((".py", ".pyc")):
            continue
        path = Path(dist.locate_file(f))
        if path.is_file():
            out.append((name, path.read_text(encoding="utf-8", errors="replace")))
    return out


def _fence(text: str) -> str:
    return "````text\n" + text.rstrip() + "\n````\n"


def main() -> int:
    base = Path(sys.base_prefix)
    py_license = (base / "LICENSE.txt").read_text(encoding="utf-8", errors="replace")

    rows = []
    sections = []
    for name, role in BUNDLED_PACKAGES:
        dist = md.distribution(name)
        lic = _license_of(dist)
        rows.append(f"| {dist.metadata['Name']} | {dist.version} | {lic} | {role} |")
        body = [f"### {dist.metadata['Name']} {dist.version}\n", f"License: {lic}\n"]
        files = _license_files(dist)
        for fname, text in files:
            body.append(f"\n`{fname}`\n\n" + _fence(text))
        if not files and lic == "MIT":
            author = dist.metadata.get("Author") or "the authors"
            body.append(f"\nNo license file ships with this package; MIT License, author {author}:\n\n" + _fence(MIT_TEXT))
        sections.append("\n".join(body))

    py_ver = sys.version.split()[0]
    lines = [
        "# Third-party notices",
        "",
        "LocalCrypt is free software under GPL-3.0-or-later (see `LICENSE`).",
        "The Windows build (`LocalCrypt.exe` and its installer) also contains the",
        "third-party components below, each under its own license.",
        "This file is generated by `scripts/third-party-notices.py`.",
        "",
        "## Summary",
        "",
        "| Component | Version | License | Role |",
        "|---|---|---|---|",
        f"| Python (CPython) | {py_ver} | PSF-2.0 | Runtime interpreter and standard library |",
        f"| OpenSSL (Python runtime) | {ssl.OPENSSL_VERSION.split()[1]} | Apache-2.0 | libcrypto-3 / libssl-3 used by Python |",
        "| libffi | bundled with Python | MIT | Used by ctypes |",
        "| zlib | bundled with Python | Zlib | Compression |",
        "| Microsoft Visual C++ runtime | VCRUNTIME140, MSVCR120, UCRT | Microsoft redistributable terms | C runtime needed by the DLLs above |",
        *rows,
        "| ZBar (libzbar-64.dll) | shipped by pyzbar | LGPL-2.1-or-later | QR code decoder |",
        "| GNU libiconv (libiconv.dll) | shipped by pyzbar | LGPL-2.1-or-later | Character set conversion for ZBar |",
        "| Microsoft WebView2 SDK (`Microsoft.Web.WebView2.Core.dll`, `Microsoft.Web.WebView2.WinForms.dll`, `WebView2Loader.dll`) | shipped by pywebview | BSD-3-Clause-style, Copyright (C) Microsoft Corporation | Starts WebView2 from the app |",
        "| Microsoft Edge WebView2 Runtime | provided by Windows | Microsoft software license | Renders the interface. Not bundled: if it is missing, the installer runs Microsoft's WebView2 bootstrapper |",
        "| .NET Framework 4.x | provided by Windows | Microsoft software license | Used by pythonnet. Not bundled |",
        "| Outfit (font) | 400, 500, 600, 700 | OFL-1.1 | Interface font (`ui/fonts`) |",
        "| JetBrains Mono (font) | 400, 500 | OFL-1.1 | Monospace font (`ui/fonts`) |",
        "",
        "The interface styles, the icons and the brand image come from the author's own",
        "MrAurevoX-UI kit and are part of LocalCrypt under GPL-3.0-or-later.",
        "",
        "## LGPL components (ZBar, libiconv)",
        "",
        "ZBar and libiconv are separate DLLs. At run time LocalCrypt.exe unpacks them",
        "into a temporary folder (`%TEMP%\\_MEI…`), where they are loaded as ordinary",
        "shared libraries; they are not modified. Their source code is available from",
        "the ZBar project (https://github.com/mchehab/zbar) and from the GNU project",
        "(https://www.gnu.org/software/libiconv/). The ZBar license text, which is the",
        "GNU LGPL version 2.1, is reproduced in the pyzbar section below.",
        "",
        "## Microsoft Visual C++ runtime",
        "",
        "The Microsoft runtime DLLs are Microsoft Distributable Code, redistributed",
        "under the terms Microsoft sets for it. See the \"Additional Conditions for",
        "this Windows binary build\" section of the Python license below.",
        "",
        "## Microsoft WebView2 SDK",
        "",
        "From the Microsoft.Web.WebView2 NuGet package (version of the DLLs: 1.0.3856.49),",
        "as shipped by pywebview:",
        "",
        _fence((LICENSES / "webview2-sdk.txt").read_text(encoding="utf-8")),
        "## Fonts (SIL Open Font License 1.1)",
        "",
        "### Outfit",
        "",
        _fence((FONTS / "OFL-Outfit.txt").read_text(encoding="utf-8")),
        "### JetBrains Mono",
        "",
        _fence((FONTS / "OFL-JetBrainsMono.txt").read_text(encoding="utf-8")),
        "## Python packages",
        "",
        *sections,
        "## Python, OpenSSL, libffi and bzip2",
        "",
        "The license file of the CPython Windows build, which covers Python and the",
        "components it bundles:",
        "",
        _fence(py_license),
        "## zlib",
        "",
        _fence(ZLIB_LICENSE),
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
