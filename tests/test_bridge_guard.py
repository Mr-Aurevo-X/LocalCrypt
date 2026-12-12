# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""The page reaches only Api's public methods: pywebview 6.2.1 would resolve "_x.y" too."""

from __future__ import annotations

import sys
import types
from pathlib import Path
from unittest import mock

import webview.util

from localcrypt import bridge_guard
from localcrypt.vault import SecureVault
from localcrypt.web_api import Api

from .test_web_api import EXPOSED, FakeDialogs

ROOT = Path(__file__).resolve().parents[1]


def _window(api: object) -> types.SimpleNamespace:
    return types.SimpleNamespace(_js_api=api, _functions={})


def _api() -> Api:
    return Api(vault=SecureVault(Path("unused.vault")), dialogs=FakeDialogs())


def test_every_exposed_method_is_allowed_and_nothing_else():
    window = _window(_api())
    for name in EXPOSED:
        assert bridge_guard.allowed(window, name), name
    for name in bridge_guard.PYWEBVIEW_INTERNAL:
        assert bridge_guard.allowed(window, name), name
    for name in [
        "_lang.upper",
        "_vault.get_entry",
        "_vault.list_entries",
        "_window.load_url",
        "_window.destroy",
        "_is_zoomed",
        "_shutdown",
        "__class__",
        "__init__",
        "__setattr__",
        "vault_list.__func__",
        "vault_list.__globals__.clear",
        "bootstrap.__self__._vault.get_entry",
        "set_language ",
        "",
        "no_such_method",
        None,
        123,
    ]:
        assert not bridge_guard.allowed(window, name), name


def test_an_instance_attribute_is_never_called_even_with_a_public_name():
    api = _api()
    api.__dict__["vault_list"] = lambda: "shadow"
    assert not bridge_guard.allowed(_window(api), "vault_list")


def test_blocked_calls_never_reach_pywebview():
    calls = []

    def original(window, func_name, param, value_id):
        calls.append(func_name)

    guarded = bridge_guard._guarded(original)
    window = _window(_api())
    guarded(window, "_vault.get_entry", ["id"], "1")
    guarded(window, "__class__", [], "2")
    guarded(window, "vault_list", [], "3")
    guarded(window, "pywebviewMoveWindow", [0, 0], "4")
    assert calls == ["vault_list", "pywebviewMoveWindow"]


def test_install_guards_util_and_loaded_platform_modules():
    original = webview.util.js_bridge_call
    fake_platform = types.ModuleType("webview.platforms.fake_test_platform")
    fake_platform.js_bridge_call = original
    try:
        with mock.patch.dict(sys.modules, {fake_platform.__name__: fake_platform}):
            bridge_guard.install()
            bridge_guard.install()  # twice: still one guard
            assert bridge_guard.is_guarded(webview.util.js_bridge_call)
            assert webview.util.js_bridge_call.__wrapped__ is original
            assert fake_platform.js_bridge_call is webview.util.js_bridge_call
    finally:
        webview.util.js_bridge_call = original


def test_edgechromium_takes_the_function_from_webview_util_when_it_loads():
    # install() runs before webview.start(), which is when edgechromium is imported.
    source = Path(webview.util.__file__).with_name("platforms") / "edgechromium.py"
    text = source.read_text(encoding="utf-8")
    assert "from webview.util import (" in text and "    js_bridge_call," in text
    assert "webview.platforms.edgechromium" not in sys.modules or bridge_guard.is_guarded(
        sys.modules["webview.platforms.edgechromium"].js_bridge_call
    )


def test_the_host_installs_the_guard_before_creating_the_window():
    host = (ROOT / "localcrypt" / "host.py").read_text(encoding="utf-8")
    assert host.index("bridge_guard.install()") < host.index("create_tool_window(")
