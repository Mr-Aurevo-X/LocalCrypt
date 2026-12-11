# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Code Morse international — encode / decode."""

from __future__ import annotations

MORSE_TABLE: dict[str, str] = {
    "A": ".-",
    "B": "-...",
    "C": "-.-.",
    "D": "-..",
    "E": ".",
    "F": "..-.",
    "G": "--.",
    "H": "....",
    "I": "..",
    "J": ".---",
    "K": "-.-",
    "L": ".-..",
    "M": "--",
    "N": "-.",
    "O": "---",
    "P": ".--.",
    "Q": "--.-",
    "R": ".-.",
    "S": "...",
    "T": "-",
    "U": "..-",
    "V": "...-",
    "W": ".--",
    "X": "-..-",
    "Y": "-.--",
    "Z": "--..",
    "0": "-----",
    "1": ".----",
    "2": "..---",
    "3": "...--",
    "4": "....-",
    "5": ".....",
    "6": "-....",
    "7": "--...",
    "8": "---..",
    "9": "----.",
    ".": ".-.-.-",
    ",": "--..--",
    "?": "..--..",
    "'": ".----.",
    "!": "-.-.--",
    "/": "-..-.",
    "(": "-.--.",
    ")": "-.--.-",
    "&": ".-...",
    ":": "---...",
    ";": "-.-.-.",
    "=": "-...-",
    "+": ".-.-.",
    "-": "-....-",
    "_": "..--.-",
    '"': ".-..-.",
    "$": "...-..-",
    "@": ".--.-.",
}

# Accented letters → ASCII base for Morse
_ACCENT_FOLD: dict[str, str] = {
    "À": "A",
    "Á": "A",
    "Â": "A",
    "Ã": "A",
    "Ä": "A",
    "Å": "A",
    "Æ": "A",
    "Ç": "C",
    "È": "E",
    "É": "E",
    "Ê": "E",
    "Ë": "E",
    "Ì": "I",
    "Í": "I",
    "Î": "I",
    "Ï": "I",
    "Ñ": "N",
    "Ò": "O",
    "Ó": "O",
    "Ô": "O",
    "Õ": "O",
    "Ö": "O",
    "Ù": "U",
    "Ú": "U",
    "Û": "U",
    "Ü": "U",
    "Ý": "Y",
    "Ÿ": "Y",
}

MORSE_TO_CHAR: dict[str, str] = {v: k for k, v in MORSE_TABLE.items()}


def _normalize_char(ch: str) -> str:
    upper = ch.upper()
    return _ACCENT_FOLD.get(upper, upper)


def encode(text: str) -> str:
    """Encode plain text to Morse. Letters spaced by space, words by ' / '."""
    words: list[str] = []
    for word in text.split(" "):
        if word == "":
            continue
        letters: list[str] = []
        for ch in word:
            key = _normalize_char(ch)
            if key == " ":
                continue
            code = MORSE_TABLE.get(key)
            if code is None:
                raise ValueError(f"Caractère non supporté en Morse : {ch!r}")
            letters.append(code)
        if letters:
            words.append(" ".join(letters))
    return " / ".join(words)


def decode(morse: str) -> str:
    """Decode Morse to plain text. Words separated by '/'."""
    cleaned = morse.strip()
    if not cleaned:
        return ""
    # Normalize separators
    normalized = cleaned.replace("|", "/")
    raw_words = [p.strip() for p in normalized.split("/")]
    out_words: list[str] = []
    for word in raw_words:
        word = word.strip()
        if not word:
            continue
        letters: list[str] = []
        for token in word.split():
            ch = MORSE_TO_CHAR.get(token)
            if ch is None:
                raise ValueError(f"Code Morse inconnu : {token!r}")
            letters.append(ch)
        out_words.append("".join(letters))
    return " ".join(out_words)
