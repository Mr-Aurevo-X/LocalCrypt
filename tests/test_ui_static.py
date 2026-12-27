# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""Static checks on the web interface: strict CSP, no inline code, nothing remote."""

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

UI = Path(__file__).resolve().parents[1] / "ui"
INDEX = UI / "index.html"

REQUIRED_CSP = [
    "default-src 'none'",
    "script-src 'self'",
    "style-src 'self'",
    "connect-src 'none'",
    "object-src 'none'",
    "frame-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
]


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.script_text: list[str] = []
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        self._in_script = tag in ("script", "style")

    def handle_endtag(self, tag):
        self._in_script = False

    def handle_data(self, data):
        if self._in_script and data.strip():
            self.script_text.append(data)


@pytest.fixture(scope="module")
def page() -> _Collector:
    parser = _Collector()
    parser.feed(INDEX.read_text(encoding="utf-8"))
    return parser


def test_csp_is_strict(page):
    metas = [a for t, a in page.tags if t == "meta" and a.get("http-equiv") == "Content-Security-Policy"]
    assert len(metas) == 1
    csp = metas[0]["content"]
    for directive in REQUIRED_CSP:
        assert directive in csp
    assert "unsafe" not in csp
    assert "http" not in csp


def test_no_inline_code(page):
    assert page.script_text == []
    for tag, attrs in page.tags:
        assert "style" not in attrs, tag
        assert not any(name.startswith("on") for name in attrs), tag
        if tag == "script":
            assert attrs.get("src", "").startswith("js/")


def test_referenced_files_exist(page):
    for tag, attrs in page.tags:
        ref = attrs.get("src") or (attrs.get("href") if tag == "link" else None)
        if ref:
            assert (UI / ref).is_file(), ref


def test_nothing_loaded_from_the_network():
    remote = re.compile(r"""(?:url\(|src=|href=|import\s|fetch\(|XMLHttpRequest|WebSocket)\s*["']?https?:""")
    for path in UI.rglob("*"):
        if path.suffix in (".html", ".css", ".js"):
            assert not remote.search(path.read_text(encoding="utf-8")), path
    js = (UI / "js" / "app.js").read_text(encoding="utf-8")
    for api in ("fetch(", "XMLHttpRequest", "WebSocket", "innerHTML", "outerHTML", "insertAdjacentHTML", "eval("):
        assert api not in js, api


def test_safety_messages_are_visible():
    html = INDEX.read_text(encoding="utf-8")
    assert "perdu = données perdues" in html or "perdus = données perdues" in html
    assert "NON SÛRS" in html
    assert "coffre perdu" in html


def test_fonts_ship_with_their_licence():
    assert (UI / "fonts" / "OFL-Outfit.txt").is_file()
    assert (UI / "fonts" / "OFL-JetBrainsMono.txt").is_file()


def test_title_bar_is_name_and_version_only():
    HTML = INDEX.read_text(encoding="utf-8")
    bar = HTML.split('id="hubTitlebar"', 1)[1].split("</header>", 1)[0]
    assert "Mr-Aurevo" not in bar and ">MX<" not in bar
    assert 'class="hub-tool-version" id="hubVersion"></span>' in bar
    assert '$("hubVersion").textContent' in (UI / "js" / "app.js").read_text(encoding="utf-8")
