# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""The app's icon (exe, installer, shortcuts, uninstaller, page) is the LocalCrypt padlock,
never the author's avatar (ui/assets/brand-icon.png, kept only as the publisher mark in About)."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SIZES = {16, 24, 32, 48, 256}


def test_the_exe_and_the_installer_use_the_padlock_icon():
    spec = (ROOT / "LocalCrypt.spec").read_text(encoding="utf-8")
    assert "icon=['localcrypt.ico']" in spec
    config = json.loads((ROOT / "installer" / "installer.json").read_text(encoding="utf-8"))
    assert config["icon"] == "localcrypt.ico"
    assert not (ROOT / "brand-icon.ico").exists()


def test_the_icon_has_every_size_from_16_to_256():
    with Image.open(ROOT / "localcrypt.ico") as icon:
        assert SIZES <= set(w for w, h in icon.info["sizes"] if w == h)


def test_the_page_uses_the_padlock_and_the_avatar_only_as_the_publisher_mark():
    html = (ROOT / "ui" / "index.html").read_text(encoding="utf-8")
    assert '<link rel="icon" type="image/svg+xml" href="assets/app-icon.svg" />' in html
    avatar = [line.strip() for line in html.splitlines() if "brand-icon" in line]
    assert len(avatar) == 1 and 'class="editor-mark"' in avatar[0]
