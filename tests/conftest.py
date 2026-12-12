# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""Every test gets its own LOCALAPPDATA: the suite's shared settings file is never touched."""

import pytest


@pytest.fixture(autouse=True)
def _private_localappdata(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path_factory.mktemp("localappdata")))
