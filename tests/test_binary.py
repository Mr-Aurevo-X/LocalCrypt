# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

from localcrypt import binary


def test_binary_roundtrip_ascii():
    text = "Hello"
    assert binary.decode(binary.encode(text)) == text


def test_binary_roundtrip_unicode():
    text = "Café 🎉"
    assert binary.decode(binary.encode(text)) == text


def test_binary_bad_token():
    try:
        binary.decode("0100000")
        assert False
    except ValueError:
        pass
