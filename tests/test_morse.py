# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

from localcrypt import morse


def test_morse_roundtrip_basic():
    text = "SOS HELP"
    assert morse.decode(morse.encode(text)) == text


def test_morse_roundtrip_accents():
    # Accents folded to ASCII base letters
    encoded = morse.encode("Café")
    assert morse.decode(encoded) == "CAFE"


def test_morse_unknown_raises():
    try:
        morse.encode("你好")
        assert False, "expected ValueError"
    except ValueError:
        pass
