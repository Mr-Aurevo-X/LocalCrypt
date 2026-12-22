# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

import time

from localcrypt.clipboard import ClipboardGuard


def test_guard_clears_after_the_delay():
    board = {"text": None}
    guard = ClipboardGuard(0.05, setter=lambda t: board.__setitem__("text", t), getter=lambda: board["text"])
    guard.copy_secret("secret")
    assert board["text"] == "secret"
    deadline = time.monotonic() + 2
    while board["text"] and time.monotonic() < deadline:
        time.sleep(0.01)
    assert board["text"] == ""


def test_cancel_at_exit_clears_immediately():
    board = {"text": None}
    guard = ClipboardGuard(60, setter=lambda t: board.__setitem__("text", t), getter=lambda: board["text"])
    guard.copy_secret("secret")
    guard.cancel()
    assert board["text"] == ""
    assert guard.clear_if_unchanged() is False


class _FakeWindowsClipboard:
    """Stands in for user32 and kernel32: records what a copy puts on the clipboard."""

    def __init__(self) -> None:
        import ctypes

        self.ctypes = ctypes
        self.formats: dict[str, int] = {}
        self.buffers: dict[int, object] = {}
        self.data: dict[int, bytes] = {}
        self.open = False
        self.freed: list[int] = []
        self.user32 = self
        self.kernel32 = self

    def triple(self):
        return self.ctypes, self.user32, self.kernel32

    def OpenClipboard(self, _hwnd):
        self.open = True
        return 1

    def CloseClipboard(self):
        self.open = False
        return 1

    def EmptyClipboard(self):
        self.data.clear()
        return 1

    def RegisterClipboardFormatW(self, name):
        return self.formats.setdefault(name, 0xC000 + len(self.formats))

    def GlobalAlloc(self, _flags, size):
        buf = self.ctypes.create_string_buffer(size)
        handle = len(self.buffers) + 1
        self.buffers[handle] = buf
        return handle

    def GlobalLock(self, handle):
        return self.ctypes.addressof(self.buffers[handle])

    def GlobalUnlock(self, _handle):
        return 1

    def GlobalFree(self, handle):
        self.freed.append(handle)
        return 0

    def SetClipboardData(self, fmt, handle):
        assert self.open
        self.data[fmt] = bytes(self.buffers[handle].raw)
        return handle


def test_windows_copy_asks_to_stay_out_of_history_and_cloud_clipboard(monkeypatch):
    from localcrypt import clipboard

    fake = _FakeWindowsClipboard()
    monkeypatch.setattr(clipboard, "_win_user32_kernel32", fake.triple)
    clipboard._set_text_windows("secret")
    assert fake.data[clipboard._CF_UNICODETEXT] == "secret".encode("utf-16-le") + b"\x00\x00"
    for name in ("ExcludeClipboardContentFromMonitorProcessing", "CanIncludeInClipboardHistory"):
        assert name in fake.formats, name
        assert fake.data[fake.formats[name]] == b"\x00\x00\x00\x00"
    assert fake.open is False


def test_windows_copy_still_works_when_the_exclusion_formats_are_refused(monkeypatch):
    from localcrypt import clipboard

    fake = _FakeWindowsClipboard()
    fake.RegisterClipboardFormatW = lambda _name: 0
    monkeypatch.setattr(clipboard, "_win_user32_kernel32", fake.triple)
    clipboard._set_text_windows("secret")
    assert list(fake.data) == [clipboard._CF_UNICODETEXT]
