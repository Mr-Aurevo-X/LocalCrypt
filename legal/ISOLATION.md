# Isolated runtime - LocalCrypt

LocalCrypt is a local desktop app for Windows and Linux: Python, with a web interface shown by pywebview
(Microsoft Edge WebView2 on Windows, WebKitGTK on Linux). It needs no administrator rights and no network for
encryption. WebView2 is part of Windows 11; the installer checks for it and, only if it is missing, runs
Microsoft's WebView2 bootstrapper. Isolation means a pinned runtime, not a container.

## 1. Pinned Python venv (from source)

`LANCER.bat` (Windows) or `LANCER.sh` (Linux) creates `.venv` and installs `requirements.txt` on first run.
Manually:

```bat
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m localcrypt
```

`requirements.txt` uses **exact** `==` pins. Do not float versions if you want the same behavior next year.

## 2. Windows Sandbox

Map the LocalCrypt folder read-only in a `.wsb` file, copy it to a writable folder inside the sandbox,
then run the installed exe or `LANCER.bat`. Your vault (`%LOCALAPPDATA%\LocalCrypt\keys\`) stays outside the sandbox unless you copy it in.

## 3. No OS-forever promise

The publisher does **not** guarantee future Windows builds. Pinning + sandbox is how the app stays usable
without waiting for patches.

## 4. Windows SmartScreen ("potentially unsafe")

Official `.exe` builds are **not code-signed** (no paid publisher certificate) and may lack Microsoft download
reputation, so Windows may show "Windows protected your PC". That is a **SmartScreen reputation warning**,
not an antivirus malware verdict. Check a downloaded installer against `SHA256SUMS.txt` from the same GitHub Release, or run
from source via `LANCER.bat` / Python instead.
See also `TERMS.md` and `legal/terms.en.md`.
