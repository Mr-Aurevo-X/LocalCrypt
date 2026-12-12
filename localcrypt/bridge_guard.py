# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Only the page's own API reaches Python.

pywebview 6.2.1 resolves the name a page sends by getattr, one dotted part at a time
(webview.util.js_bridge_call), and it does not skip names that start with "_". The "_"
prefix only hides a name from window.pywebview.api: the page could still call
window.pywebview._jsApiCallback("_vault.get_entry", ...) and get a decrypted key back,
or "_window.load_url" to load another page that keeps the bridge.

install() puts a check in front of that function. A call goes through only when its
name is one of pywebview's own internal calls, or a plain public method of the js_api
class (no dot, no leading "_"). Anything else is dropped without calling Python.
"""

from __future__ import annotations

import functools
import inspect
import logging
import sys
from typing import Any, Callable

logger = logging.getLogger(__name__)

# The names pywebview's own JavaScript sends; webview.util handles them itself.
PYWEBVIEW_INTERNAL = frozenset(
    {
        "pywebviewMoveWindow",
        "pywebviewEventHandler",
        "pywebviewAsyncCallback",
        "pywebviewStateUpdate",
        "pywebviewStateDelete",
    }
)

_MARK = "_localcrypt_bridge_guard"


def allowed(window: Any, func_name: Any) -> bool:
    """True when the page may call func_name on this window."""
    if not isinstance(func_name, str):
        return False
    if func_name in PYWEBVIEW_INTERNAL:
        return True
    if func_name in (getattr(window, "_functions", None) or {}):
        return True  # registered on purpose with window.expose()
    if not func_name.isidentifier() or func_name.startswith("_"):
        return False
    api = getattr(window, "_js_api", None)
    if api is None or func_name in getattr(api, "__dict__", {}):
        return False
    return inspect.isfunction(inspect.getattr_static(type(api), func_name, None))


def _guarded(original: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(original)
    def js_bridge_call(window: Any, func_name: Any, param: Any, value_id: Any) -> Any:
        if not allowed(window, func_name):
            # The name comes from the page: it is not logged.
            logger.warning("Blocked a call from the page to a name outside its API.")
            return None
        return original(window, func_name, param, value_id)

    setattr(js_bridge_call, _MARK, True)
    return js_bridge_call


def is_guarded(func: Any) -> bool:
    return bool(getattr(func, _MARK, False))


def install() -> None:
    """Guard webview.util.js_bridge_call, before webview.start() loads the platform.

    The platform modules (edgechromium on Windows) import the function by name when they
    load; any that is already loaded gets the guarded function too.
    """
    import webview.util as util

    if not is_guarded(util.js_bridge_call):
        util.js_bridge_call = _guarded(util.js_bridge_call)
    for name, module in list(sys.modules.items()):
        if not name.startswith("webview.platforms") or module is None:
            continue
        current = getattr(module, "js_bridge_call", None)
        if current is not None and not is_guarded(current):
            module.js_bridge_call = util.js_bridge_call
