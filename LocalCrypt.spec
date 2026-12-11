# -*- mode: python ; coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
# LocalCrypt - PyInstaller onefile build (Build.cmd).
# Never bundle keys/ (user keys, vault, legal acceptance) nor tests/: user data
# lives next to the exe (localcrypt.paths.app_root), read-only files in _MEIPASS.
import json

from PyInstaller.utils.hooks import collect_dynamic_libs
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

# Windows file properties, from version.json (the single source of the release version).
with open('version.json', encoding='utf-8') as fh:
    _version = json.load(fh)['suiteVersion'].lstrip('v')
_version_nums = tuple(int(x) for x in _version.split('.')) + (0,)
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=_version_nums, prodvers=_version_nums),
    kids=[
        StringFileInfo([
            StringTable('040904B0', [
                StringStruct('CompanyName', 'Mr-Aurevo-X'),
                StringStruct('FileDescription', 'LocalCrypt'),
                StringStruct('FileVersion', _version),
                StringStruct('InternalName', 'LocalCrypt'),
                StringStruct('LegalCopyright', 'Copyright (C) 2026 Mr-Aurevo-X. GPL-3.0-or-later.'),
                StringStruct('OriginalFilename', 'LocalCrypt.exe'),
                StringStruct('ProductName', 'LocalCrypt'),
                StringStruct('ProductVersion', _version),
            ])
        ]),
        VarFileInfo([VarStruct('Translation', [0x0409, 1200])]),
    ],
)

a = Analysis(
    ['localcrypt\\__main__.py'],
    pathex=['.'],
    binaries=collect_dynamic_libs('pyzbar'),  # libzbar-64.dll + libiconv.dll (QR import)
    datas=[
        ('legal', 'legal'),
        ('version.json', '.'),
        ('localcrypt/crypto_donations.json', 'localcrypt'),
        ('ui', 'ui'),  # web interface (HTML, CSS, JS, fonts), loaded from disk by pywebview
    ],
    hiddenimports=[
        'localcrypt.host',
        'cryptography.hazmat.primitives.ciphers.aead',
        'cryptography.hazmat.primitives.kdf.argon2',
        'pyzbar.pyzbar',
        'webview.platforms.edgechromium',
        'webview.platforms.winforms',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['pytest', '_pytest', 'tests', 'tkinter', '_tkinter'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='LocalCrypt',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['brand-icon.ico'],
    version=version_info,
)
