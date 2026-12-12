# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""French and English: same keys on both sides, and every visible message translated."""

import ast
import re
from pathlib import Path

from localcrypt.messages import translate

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"
PACKAGE = ROOT / "localcrypt"

# Modules whose messages never reach the page (the old hub page is not shipped; the host
# messages are written before the page exists).
NOT_SHOWN = {"hub_update.py", "host.py", "messages.py", "window_chrome.py"}
# Technical details: caught before they reach the page (vault.py, SettingsUnreadable), or
# only shown inside a translated sentence ("Lien release refusé : {detail}").
INTERNAL = {
    "no release",
    "release URL rejected",
    "host not allowlisted: 7",
    "non-HTTPS URL rejected: 7",
    "release repo not allowlisted: 7",
    "user-settings.json is not an object",
    "not an object",
}
# Already the same in English ("7" stands for a value).
SAME_IN_ENGLISH = {
    "7 · AES (7)",
    "7 · Substitution+ (autokey)",
    "Images (*.png;*.jpg;*.jpeg;*.bmp)",
    "JSON (*.json)",
    "PNG (*.png)",
}


def _block(source: str, start: str) -> str:
    """The text of the {...} object that follows `start`."""
    match = re.search(r"(?:^|\n)\s*" + re.escape(start) + r"\s*\{", source)
    assert match, start
    i = match.end() - 1
    depth = 0
    for j in range(i, len(source)):
        depth += {"{": 1, "}": -1}.get(source[j], 0)
        if depth == 0:
            return source[i + 1 : j]
    raise AssertionError(start)


def _keys(block: str) -> list[str]:
    return re.findall(r"^\s*([A-Za-z_][\w]*)\s*:", block, flags=re.M)


def _dict_pair(path: Path, name: str) -> tuple[list[str], list[str]]:
    source = path.read_text(encoding="utf-8")
    table = _block(source, name)
    return _keys(_block(table, "fr:")), _keys(_block(table, "en:"))


def test_page_dictionary_has_the_same_keys_in_french_and_english():
    fr, en = _dict_pair(UI / "js" / "i18n.js", "const DICT =")
    assert len(fr) == len(set(fr)) and len(en) == len(set(en))
    assert fr and sorted(fr) == sorted(en)


def test_donation_screen_has_the_same_keys_in_french_and_english():
    for name in ("const I18N =", "const NOTE_LABELS ="):
        fr, en = _dict_pair(UI / "js" / "support-crypto.js", name)
        assert fr and sorted(fr) == sorted(en), name


def test_every_key_used_by_the_page_exists():
    fr, _ = _dict_pair(UI / "js" / "i18n.js", "const DICT =")
    html = (UI / "index.html").read_text(encoding="utf-8")
    used = set(re.findall(r'data-i18n(?:-[a-z]+)?="([^"]+)"', html))
    js = (UI / "js" / "app.js").read_text(encoding="utf-8")
    used |= set(re.findall(r'\bt\("([A-Za-z]\w*)"', js))
    for a, b in re.findall(r'\bt\([^()]*?\?\s*"(\w+)"\s*:\s*"(\w+)"', js):
        used |= {a, b}
    missing = sorted(used - set(fr))
    assert missing == []


def test_page_script_has_no_french_text_left():
    js = (UI / "js" / "app.js").read_text(encoding="utf-8")
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", js, flags=re.S)
    assert not re.search(r"[\"'][^\"'\n]*[àâçéèêëîïôûùœÀÉ][^\"'\n]*[\"']", code)


def _sample(node: ast.AST) -> str | None:
    """A message string, with "7" in place of each {value} of an f-string."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "7" for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _sample(node.left), _sample(node.right)
        return left + right if left is not None and right is not None else None
    return None


def _messages() -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for path in sorted(PACKAGE.glob("*.py")):
        if path.name in NOT_SHOWN:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            args: list[ast.AST] = []
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
                args = list(node.exc.args)
            elif isinstance(node, ast.Dict):
                args = [v for k, v in zip(node.keys, node.values) if isinstance(k, ast.Constant) and k.value in ("error", "message")]
            elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "error" for t in node.targets):
                args = [node.value]
            elif isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("_dialog_open_file", "_dialog_save_file", "_t"):
                args = list(node.args)
            elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.endswith("_FILE_TYPES") for t in node.targets):
                args = list(getattr(node.value, "elts", []))
            elif isinstance(node, ast.Tuple):
                args = [e for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str) and "(*." in e.value]
            elif isinstance(node, ast.FunctionDef) and node.name == "describe_key":
                args = [n.value for n in ast.walk(node) if isinstance(n, ast.Return) and n.value is not None]
            for arg in args:
                if isinstance(arg, ast.IfExp):
                    args.extend([arg.body, arg.orelse])
                    continue
                text = _sample(arg)
                if text and text.strip() and text not in INTERNAL and re.search(r"[A-Za-zÀ-ÿ]{3}", text):
                    found.add((path.name, text))
    return found


def test_every_message_shown_by_the_host_has_an_english_version():
    messages = _messages()
    assert len(messages) > 60
    untranslated = sorted(
        (name, text) for name, text in messages if translate(text, "en") == text and text not in SAME_IN_ENGLISH
    )
    assert untranslated == []


def test_french_stays_untouched():
    for _name, text in _messages():
        assert translate(text, "fr") == text
