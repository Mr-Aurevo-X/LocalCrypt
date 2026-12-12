# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Desktop window: the interface in ui/ shown by pywebview, wired to web_api.Api.

The page is loaded straight from disk (file://): no local web server is started, and the
page's Content-Security-Policy forbids any network access from the interface. WebView2
runs in private mode, so its profile is a temporary folder of the user (%TEMP%), deleted when
the window closes. The user's data folder is prepared first (paths.prepare_data_dir); when it
cannot be written to, a plain message says so instead of a Python error.
"""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path
from typing import Any

from localcrypt import APP_NAME, __version__, bridge_guard, paths
from localcrypt.paths import resource_root
from localcrypt.release_notice import suite_language
from localcrypt.web_api import Api, WebviewDialogs
from localcrypt.window_chrome import create_tool_window


DATA_DIR_ERROR = {
    "fr": (
        "LocalCrypt ne peut pas écrire dans son dossier de données :\n{path}\n\n"
        "Vérifiez que ce dossier existe et que votre compte peut y écrire, puis relancez LocalCrypt. "
        "Rien n'a été modifié."
    ),
    "en": (
        "LocalCrypt cannot write to its data folder:\n{path}\n\n"
        "Check that this folder exists and that your account can write to it, then start LocalCrypt again. "
        "Nothing was changed."
    ),
}


def ui_dir() -> Path:
    return (resource_root() / "ui").resolve()


def show_error(text: str) -> None:
    """A plain message box (Windows), or the text on stderr."""
    if sys.platform == "win32":
        import ctypes

        MB_OK_ICONERROR = 0x00000010
        ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, MB_OK_ICONERROR)
    else:
        print(text, file=sys.stderr)


def data_dir_error_text(path: Path) -> str:
    try:
        lang = suite_language()
    except Exception:  # noqa: BLE001 - the message must show whatever the settings file holds
        lang = "fr"
    return DATA_DIR_ERROR.get(lang, DATA_DIR_ERROR["fr"]).format(path=path)


def prepare_data_or_exit() -> Path:
    try:
        return paths.prepare_data_dir()
    except paths.DataDirError as exc:
        show_error(data_dir_error_text(exc.path))
        raise SystemExit(1) from None


def main() -> None:
    import webview

    # Before anything else: the page may only call the public methods of Api.
    bridge_guard.install()
    prepare_data_or_exit()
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
