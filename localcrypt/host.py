# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Desktop window: the interface in ui/ shown by pywebview, wired to web_api.Api.

The page is loaded straight from disk (file://): no local web server is started, and the
page's Content-Security-Policy forbids any network access from the interface. WebView2
runs in private mode, so its profile is a temporary folder deleted when the window closes.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from localcrypt import APP_NAME, __version__, bridge_guard
from localcrypt.paths import resource_root
from localcrypt.web_api import Api, WebviewDialogs
from localcrypt.window_chrome import create_tool_window


def ui_dir() -> Path:
    return resource_root() / "ui"


def main() -> None:
    import webview

    # Before anything else: the page may only call the public methods of Api.
    bridge_guard.install()
    index = ui_dir() / "index.html"
    if not index.is_file():
        raise SystemExit(f"Interface introuvable : {index}")

    dialogs = WebviewDialogs()
    window_ref: dict[str, Any] = {}

    def notify(event: str, data: dict[str, Any]) -> None:
        window = window_ref.get("window")
        if window is None:
            return
        if event == "quit":
            threading.Timer(0.05, window.destroy).start()
            return
        message = json.dumps({"event": event, **data})
        window.evaluate_js(f"window.LocalCryptHost && window.LocalCryptHost.onEvent({message})")

    api = Api(dialogs=dialogs, notify=notify)
    window = create_tool_window(
        title=f"{APP_NAME} {__version__}",
        url=index.as_uri(),
        js_api=api,
        width=1180,
        height=820,
        min_size=(940, 660),
        background_color="#030304",
        text_select=True,
    )
    window_ref["window"] = window
    dialogs.attach(window)

    stop = threading.Event()
    watcher = threading.Thread(target=api._run_idle_watch, args=(stop,), daemon=True)
    watcher.start()

    def on_closing() -> None:
        stop.set()
        api._shutdown()

    window.events.closing += on_closing
    try:
        webview.start(debug=False, private_mode=True)
    finally:
        stop.set()
        api._shutdown()


if __name__ == "__main__":
    main()
