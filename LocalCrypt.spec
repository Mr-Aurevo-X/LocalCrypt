# -*- mode: python ; coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
# LocalCrypt - PyInstaller onefile build (Build.cmd).
# Never bundle keys/ (user keys, vault, legal acceptance) nor tests/: user data
# lives next to the exe (localcrypt.paths.app_root), read-only files in _MEIPASS.
from PyInstaller.utils.hooks import collect_dynamic_libs

a = Analysis(
    ['localcrypt\\__main__.py'],
    pathex=['.'],
    binaries=collect_dynamic_libs('pyzbar'),  # libzbar-64.dll + libiconv.dll (QR import)
    datas=[
        ('legal', 'legal'),
        ('version.json', '.'),
        ('localcrypt/crypto_donations.json', 'localcrypt'),
    ],
    hiddenimports=[
        'localcrypt.app',
        'cryptography.hazmat.primitives.ciphers.aead',
        'cryptography.hazmat.primitives.kdf.argon2',
        'pyzbar.pyzbar',
        'PIL.ImageTk',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['pytest', '_pytest', 'tests'],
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
)
