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
