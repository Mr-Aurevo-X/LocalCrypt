# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

from pathlib import Path

from localcrypt.share_kit import export_share_kit, kit_has_expected_members
from localcrypt.substitute import key_document


def test_share_kit_zip(tmp_path: Path):
    doc = key_document("kit", {"A": "1", "B": "2"})
    zpath = tmp_path / "kit.zip"
    export_share_kit(zpath, doc, key_filename="cle-subst.localcrypt.json")
    assert zpath.exists()
    assert kit_has_expected_members(zpath)
