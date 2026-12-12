# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""Where the data goes: the user's folder when installed, next to the program only with the
LocalCrypt.portable marker; an older install's data is copied once, never moved; a folder
that cannot be written to gives a plain message, not a Python error."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from localcrypt import host, legal_accept, paths
from localcrypt.vault import vault_path

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def installed(tmp_path, monkeypatch):
    """A frozen exe in a program folder, with its own LOCALAPPDATA."""
    program = tmp_path / "Program Files" / "LocalCrypt"
    program.mkdir(parents=True)
    local = tmp_path / "AppData" / "Local"
    local.mkdir(parents=True)
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(program / "LocalCrypt.exe"))
    return {"program": program, "data": local / "LocalCrypt"}


def test_installed_data_goes_to_localappdata(installed):
    assert not paths.is_portable()
    assert paths.data_root() == installed["data"]
    assert paths.prepare_data_dir() == installed["data"]
    assert paths.keys_dir() == installed["data"] / "keys"
    assert paths.exports_dir() == installed["data"] / "exports"
    assert vault_path() == installed["data"] / "keys" / "coffre.localcrypt.vault"
    legal_accept.mark_legal_accepted()
    assert (installed["data"] / "keys" / ".legal-accepted.json").is_file()
    assert sorted(p.name for p in installed["program"].iterdir()) == []


def test_portable_only_with_the_marker(installed):
    (installed["program"] / paths.PORTABLE_MARKER).write_text("portable\n", encoding="utf-8")
    assert paths.is_portable()
    assert paths.prepare_data_dir() == installed["program"]
    assert paths.keys_dir() == installed["program"] / "keys"
    assert not installed["data"].exists()


def test_the_source_folder_is_not_portable_by_default():
    assert not (ROOT / paths.PORTABLE_MARKER).exists()
    assert paths.data_root() == Path(os.environ["LOCALAPPDATA"]) / "LocalCrypt"


def test_an_older_install_is_copied_once_never_moved_or_overwritten(installed):
    old_keys = installed["program"] / "keys"
    (old_keys / "mes-cles").mkdir(parents=True)
    (old_keys / "coffre.localcrypt.vault").write_bytes(b"old vault")
    (old_keys / ".legal-accepted.json").write_text("{}", encoding="utf-8")
    (old_keys / "mes-cles" / "ancienne.json").write_text("{}", encoding="utf-8")
    (installed["program"] / "exports").mkdir()
    (installed["program"] / "exports" / "kit.zip").write_bytes(b"zip")
    existing = installed["data"] / "keys" / "mes-cles" / "ancienne.json"
    existing.parent.mkdir(parents=True)
    existing.write_text('{"kept": true}', encoding="utf-8")

    paths.prepare_data_dir()

    data = installed["data"]
    assert (data / "keys" / "coffre.localcrypt.vault").read_bytes() == b"old vault"
    assert (data / "keys" / ".legal-accepted.json").is_file()
    assert (data / "exports" / "kit.zip").read_bytes() == b"zip"
    assert existing.read_text(encoding="utf-8") == '{"kept": true}'  # never overwritten
    assert (old_keys / "coffre.localcrypt.vault").read_bytes() == b"old vault"  # never deleted
    mark = json.loads((data / paths.COPIED_MARK).read_text(encoding="utf-8"))
    assert mark["files"] == 3

    # Once only: a file removed later in the user folder is not brought back.
    (data / "exports" / "kit.zip").unlink()
    paths.prepare_data_dir()
    assert not (data / "exports" / "kit.zip").exists()


def test_no_copy_when_running_from_source(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert paths.copy_from_app_folder(tmp_path / "LocalCrypt") == []
    assert not (tmp_path / "LocalCrypt" / paths.COPIED_MARK).exists()


def test_a_relative_localappdata_is_not_used(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", "relative\\folder")
    assert paths.user_data_root().is_absolute()


def _read_only(folder: Path, monkeypatch) -> None:
    real_mkdir = Path.mkdir
    real_write = Path.write_bytes

    def mkdir(self, *args, **kwargs):
        if folder in self.parents or self == folder:
            if not self.exists():
                raise PermissionError(13, "Access is denied", str(self))
        return real_mkdir(self, *args, **kwargs)

    def write_bytes(self, data):
        if folder in self.parents:
            raise PermissionError(13, "Access is denied", str(self))
        return real_write(self, data)

    monkeypatch.setattr(Path, "mkdir", mkdir)
    monkeypatch.setattr(Path, "write_bytes", write_bytes)


def test_a_read_only_data_folder_raises_data_dir_error(installed, monkeypatch):
    installed["data"].mkdir()
    _read_only(installed["data"], monkeypatch)
    with pytest.raises(paths.DataDirError) as info:
        paths.prepare_data_dir()
    assert info.value.path == installed["data"]


def test_the_host_shows_a_plain_message_instead_of_a_traceback(installed, monkeypatch):
    installed["data"].mkdir()
    _read_only(installed["data"], monkeypatch)
    shown: list[str] = []
    monkeypatch.setattr(host, "show_error", shown.append)
    with pytest.raises(SystemExit) as info:
        host.prepare_data_or_exit()
    assert info.value.code == 1
    assert len(shown) == 1 and str(installed["data"]) in shown[0]
    assert "Traceback" not in shown[0]


def test_the_error_message_exists_in_french_and_english():
    path = Path("C:/x")
    assert set(host.DATA_DIR_ERROR) == {"fr", "en"}
    for text in host.DATA_DIR_ERROR.values():
        assert "{path}" in text
    assert "C:" in host.data_dir_error_text(path)


def test_the_page_url_is_absolute_even_with_a_relative_bundle_folder(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", "relative-bundle", raising=False)
    assert paths.resource_root().is_absolute()
    assert host.ui_dir().is_absolute()
    assert (host.ui_dir() / "index.html").as_uri().startswith("file:///")


def test_the_host_prepares_the_data_before_the_api_and_the_window():
    source = (ROOT / "localcrypt" / "host.py").read_text(encoding="utf-8")
    main = source[source.index("def main()"):]
    assert main.index("prepare_data_or_exit()") < main.index("Api(") < main.index("create_tool_window(")
