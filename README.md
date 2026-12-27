# LocalCrypt

Encrypt text and files with AES-256-GCM, keep your keys in an encrypted vault, all 100 % on your own machine.

> **Beta.** LocalCrypt is beta software: it works, but it may still have bugs and change between versions.
> Keep a backup of your vault and of anything you encrypt, and report problems in
> [Issues](https://github.com/MrAurevo/LocalCrypt/issues).

[![Release](https://img.shields.io/github/v/release/MrAurevo/LocalCrypt?style=flat-square&label=&color=e53935)](https://github.com/MrAurevo/LocalCrypt/releases/latest)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue?style=flat-square)](LICENSE)
[![Platform: Windows | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-informational?style=flat-square)](#download)

![LocalCrypt main window](docs/screenshots/ui.png)

The interface is in French and English (FR / EN switch in the sidebar). Formerly named Greatuit (`.greatuit.*` files can still be read).

> **Without warranty. A lost password means lost data.** LocalCrypt has no account, no server and no
> backdoor: if you forget a passphrase or the vault master password, nobody can recover what it protects.
> Write it down somewhere safe.

## Features

**Real encryption (use this for secrets)**

- AES-256-GCM for text and files (pyca `cryptography`), a fresh random nonce for every message.
- Keys from a passphrase with Argon2id (random salt), or a random 256-bit raw key.
- Secure vault: one encrypted file for all your keys, locked after 5 minutes of inactivity. An AES key is saved there
  before it encrypts anything.
- Secrets copied to the clipboard are cleared after 30 seconds.
- Sharing keys as JSON, QR code or ZIP kit (a deliberate export in clear, with a warning).

**Interface**

A local web page shown in its own window by pywebview (Microsoft Edge WebView2 on Windows). No local server
is started, the page loads nothing from the internet, and a strict Content-Security-Policy blocks inline and
remote scripts. Keys are kept in the Python process and raw keys are never sent to the page; a passphrase
typed in the page is cleared when you leave the AES page or the vault locks.

**Fun encodings (NOT secure)**

Morse, UTF-8 binary, simple substitution and "Substitution+" (autokey Vigenère) are encodings and
classical ciphers. They are for games, puzzles and learning only: anyone can break them in minutes.
They live in their own tab, "Codages ludiques (non sûrs)", apart from AES. Never use them to protect
a real secret.

## Download

Get the installer from the [latest release](https://github.com/MrAurevo/LocalCrypt/releases/latest):
`LocalCrypt-Setup-<version>.exe`, for Windows, per user, **no admin rights** needed. It installs into
`%LOCALAPPDATA%\Programs\LocalCrypt\` and can be removed from Settings > Apps. On Linux, run LocalCrypt from
the source (see [Build from source](#build-from-source)).

Check the download against the SHA-256 published with the release (`SHA256SUMS.txt`):

```powershell
Get-FileHash .\LocalCrypt-Setup-<version>.exe -Algorithm SHA256
```

> [!NOTE]
> **SmartScreen or antivirus warning?** The app is not code-signed, so Windows SmartScreen may warn about an unknown publisher, and an antivirus may flag it by mistake (false positive). Check that the file comes from the [releases](https://github.com/MrAurevo/LocalCrypt/releases) and that its SHA-256 matches the one published there, then choose "More info" › "Run anyway". If it does not match, do not run it. Never turn off your antivirus for it: when in doubt, build it from source.

Your vault and exports are kept in `%LOCALAPPDATA%\LocalCrypt\` (`keys\`, `exports\`). They are never part
of the installer, and uninstalling does not delete them. To update, run the new setup: data that an older
version kept next to the exe is copied there once, and the old copy is left in place.

## Privacy

- No telemetry, no analytics, no account, no Mr-Aurevo-X server.
- The only automatic network request is an optional, read-only check of the latest GitHub release
  (`api.github.com`). Nothing is downloaded or installed. Turn it off in « À propos ».
- Support links (Discord, donations) open in your browser only when you click them.
- Details: [PRIVACY.md](PRIVACY.md).

## Build from source

**Run with Python (Windows).** Install Python 3.11+ (tick "Add to PATH"), then double-click
`LANCER.bat`. It creates `.venv` and installs `requirements.txt` on first run.

**Run with Python (Linux).** Not tested on Linux for this release. The interface needs WebKitGTK
(`python3-gi`, `gir1.2-webkit2-4.1`); `.venv` is created with access to these system packages.

```bash
sudo apt install python3 python3-venv python3-gi gir1.2-webkit2-4.1 libzbar0 xclip
chmod +x LANCER.sh
./LANCER.sh
```

**Tests and lint.**

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
```

**Windows exe and installer.**

- `Build.cmd` builds `dist\LocalCrypt.exe` with PyInstaller, in a fresh `.venv-build` that holds only
  `requirements-build.txt`.
- `Build.cmd setup` also builds `dist\LocalCrypt-Setup-<version>.exe`. This needs
  [Inno Setup 6](https://jrsoftware.org/isinfo.php).
- `python scripts/package-zip.py` builds `dist\LocalCrypt.zip`, a portable copy of the source: its
  `LocalCrypt.portable` file keeps the data in the zip's own folder. It is not published with the releases.
- `.venv-build\Scripts\python.exe scripts\third-party-notices.py` refreshes `THIRD_PARTY_NOTICES.md`
  after a dependency change.

Where files are (in `%LOCALAPPDATA%\LocalCrypt\`, or in the app's folder when it holds `LocalCrypt.portable`):

- `keys/coffre.localcrypt.vault`: the encrypted vault.
- `keys/mes-cles/`: older keys in clear, to move into the vault.
- `exports/`: QR codes and share kits.
- `legal/`: terms, privacy policy and notices shown in the app.
- `ui/`: the web interface (HTML, CSS, JavaScript, fonts), shown by pywebview.

Changes: [CHANGELOG.md](CHANGELOG.md).

## Support the project

Donations are welcome: https://mraurevo.com/#support (addresses can also be copied
from « À propos » in the app). A donation is voluntary, not a license fee: it buys no support, update or
right.

## Security

See [SECURITY.md](SECURITY.md) for the threat model and how to report a vulnerability privately.

## Contributing

Issues are welcome (bugs, ideas). Pull requests are not accepted. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Disclaimer

> [!IMPORTANT]
> **Provided as is, without warranty of any kind.** You use it at your own risk. To the extent permitted by law, the author is not liable for any damage or loss of data.
>
> **The only official downloads are the [releases of this repository](https://github.com/MrAurevo/LocalCrypt/releases).** The author is not responsible for copies, modified versions or downloads offered anywhere else.

## License

GPL-3.0-or-later — see [LICENSE](LICENSE).
Versions up to 1.4.9 were published under the PolyForm Noncommercial License 1.0.0 and stay under it.
LocalCrypt is provided as is, without warranty; see [TERMS.md](TERMS.md).
Name and logo: [TRADEMARK.md](TRADEMARK.md). Third-party components: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

[mraurevo.com](https://mraurevo.com)
