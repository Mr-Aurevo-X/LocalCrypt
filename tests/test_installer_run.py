# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""The installer's "launch LocalCrypt" box must start the app as the user who ran the setup,
never with an administrator setup's token: the data goes to that user's %LOCALAPPDATA%."""

from __future__ import annotations

from pathlib import Path

ISS = Path(__file__).resolve().parents[1] / "installer" / "app.iss"


def _run_lines() -> list[str]:
    lines = ISS.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    section = ""
    for line in lines:
        text = line.strip()
        if text.startswith("[") and text.endswith("]"):
            section = text.lower()
        elif section == "[run]" and text and not text.startswith(";") and not text.startswith("#"):
            out.append(text)
    return out


def test_the_launch_after_setup_runs_as_the_original_user():
    lines = _run_lines()
    assert lines, "no [Run] entry found"
    for line in lines:
        flags = line.split("Flags:", 1)[1].split()
        assert "runasoriginaluser" in flags
        assert "runascurrentuser" not in flags
