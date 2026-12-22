# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""System clipboard without a GUI toolkit, and delayed clearing of copied secrets."""

from __future__ import annotations

import shutil
import subprocess
import sys
import threading
from typing import Callable


class ClipboardError(Exception):
    pass


def _win_user32_kernel32():
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
    user32.RegisterClipboardFormatW.restype = wintypes.UINT
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL
    return ctypes, user32, kernel32


_CF_UNICODETEXT = 13


# Formats that ask Windows to keep a copy out of the clipboard history (Win+V) and the cloud clipboard.
_NO_HISTORY_FORMATS = ("ExcludeClipboardContentFromMonitorProcessing", "CanIncludeInClipboardHistory")


def _put_data_windows(ctypes, user32, kernel32, fmt: int, raw: bytes) -> bool:
    handle = kernel32.GlobalAlloc(0x0002, len(raw))  # GMEM_MOVEABLE
    if not handle:
        return False
    locked = kernel32.GlobalLock(handle)
    if not locked:
        kernel32.GlobalFree(handle)
        return False
    try:
        ctypes.memmove(locked, raw, len(raw))
    finally:
        kernel32.GlobalUnlock(handle)
    if not user32.SetClipboardData(fmt, handle):
        kernel32.GlobalFree(handle)
        return False
    return True


def _set_text_windows(text: str) -> None:
    ctypes, user32, kernel32 = _win_user32_kernel32()
    if not user32.OpenClipboard(None):
        raise ClipboardError("Presse-papiers occupé, réessayez.")
    try:
        user32.EmptyClipboard()
        raw = text.encode("utf-16-le") + b"\x00\x00"
        handle = kernel32.GlobalAlloc(0x0002, len(raw))  # GMEM_MOVEABLE
        if not handle:
            raise ClipboardError("Mémoire insuffisante pour le presse-papiers.")
        locked = kernel32.GlobalLock(handle)
        if not locked:
            kernel32.GlobalFree(handle)
            raise ClipboardError("Presse-papiers inaccessible.")
        try:
            ctypes.memmove(locked, raw, len(raw))
        finally:
            kernel32.GlobalUnlock(handle)
        if not user32.SetClipboardData(_CF_UNICODETEXT, handle):
            kernel32.GlobalFree(handle)
            raise ClipboardError("Presse-papiers inaccessible.")
        for name in _NO_HISTORY_FORMATS:
            fmt = user32.RegisterClipboardFormatW(name)
            if fmt:
                _put_data_windows(ctypes, user32, kernel32, fmt, b"\x00\x00\x00\x00")
    finally:
        user32.CloseClipboard()


def _get_text_windows() -> str | None:
    ctypes, user32, kernel32 = _win_user32_kernel32()
    if not user32.OpenClipboard(None):
        return None
    try:
        handle = user32.GetClipboardData(_CF_UNICODETEXT)
        if not handle:
            return None
        locked = kernel32.GlobalLock(handle)
        if not locked:
            return None
        try:
            return ctypes.wstring_at(locked)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def _unix_commands() -> tuple[list[str], list[str]] | None:
    """(copy, paste) commands for Wayland or X11, if a clipboard tool is installed."""
    if shutil.which("wl-copy") and shutil.which("wl-paste"):
        return ["wl-copy"], ["wl-paste", "--no-newline"]
    if shutil.which("xclip"):
        return ["xclip", "-selection", "clipboard"], ["xclip", "-selection", "clipboard", "-o"]
    if shutil.which("xsel"):
        return ["xsel", "--clipboard", "--input"], ["xsel", "--clipboard", "--output"]
    return None


def set_text(text: str) -> None:
    if sys.platform.startswith("win"):
        _set_text_windows(text)
        return
    commands = _unix_commands()
    if commands is None:
        raise ClipboardError("Aucun outil de presse-papiers trouvé (installez wl-clipboard, xclip ou xsel).")
    subprocess.run(commands[0], input=text.encode("utf-8"), check=True, timeout=5)


def get_text() -> str | None:
    if sys.platform.startswith("win"):
        return _get_text_windows()
    commands = _unix_commands()
    if commands is None:
        return None
    result = subprocess.run(commands[1], capture_output=True, check=False, timeout=5)
    return result.stdout.decode("utf-8", "replace") if result.returncode == 0 else None


class ClipboardGuard:
    """Copy text, then clear the clipboard after a delay if it still holds that text."""

    def __init__(
        self,
        delay_s: float = 30.0,
        *,
        setter: Callable[[str], None] = set_text,
        getter: Callable[[], str | None] = get_text,
    ) -> None:
        self.delay_s = delay_s
        self._set = setter
        self._get = getter
        self._lock = threading.Lock()
        self._timer: threading.Timer | None = None
        self._token: str | None = None

    def copy_secret(self, text: str) -> None:
        self._set(text)
        with self._lock:
            self._cancel_timer()
            self._token = text
            self._timer = threading.Timer(self.delay_s, self.clear_if_unchanged)
            self._timer.daemon = True
            self._timer.start()

    def clear_if_unchanged(self) -> bool:
        with self._lock:
            token, self._token, self._timer = self._token, None, None
        if token is None:
            return False
        try:
            if self._get() == token:
                self._set("")
                return True
        except (ClipboardError, OSError, subprocess.SubprocessError):
            pass
        return False

    def _cancel_timer(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def cancel(self) -> None:
        """At exit: clear now if the clipboard still holds the copied secret."""
        with self._lock:
            self._cancel_timer()
        self.clear_if_unchanged()
