# LocalCrypt

[![License: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/license-PolyForm%20Noncommercial%201.0.0-blue)](LICENSE)

A 100 % **local** desktop app (Windows and Linux) to encode, decode, encrypt and decrypt text and files,
with a **Void Glow** theme. The interface is in French.

- **Encode / decode**: Morse, UTF-8 binary, substitution, Substitution+ (autokey)
- **Encrypt / decrypt**: AES-256-GCM (Argon2id passphrase or raw key), text and files
- **Secure vault**: one encrypted container for all your keys
- **Sharing**: JSON, QR PNG, ZIP kit (deliberate export in clear)

Formerly named Greatuit (`.greatuit.*` files can still be read).

> Hashing is not included (it is part of the PC Command suite).

## Install (Windows)

1. Download `LocalCrypt-Setup-<version>.exe` from the [latest release](https://github.com/Mr-Aurevo-X/LocalCrypt/releases/latest) and run it (**no admin rights** needed).
2. It installs into `%LOCALAPPDATA%\Programs\LocalCrypt\`, adds a Start menu shortcut, and can be
   uninstalled from Settings > Apps.
3. Your vault and exports are created next to the exe (`keys\`, `exports\`). They are **never** part of
   the installer, and uninstalling does not delete them.
4. To update, run the new setup.

## Run from source (Windows)

Download `LocalCrypt.zip` from the latest release (or clone the repository), then:

1. Install Python 3.11+ (tick "Add to PATH").
2. Double-click `LANCER.bat` (it creates `.venv` and installs `requirements.txt` on first run).

## Run from source (Linux)

Download `LocalCrypt.zip` from the latest release (or clone the repository), unzip it, then:

```bash
sudo apt install python3 python3-venv python3-tk libzbar0
chmod +x LANCER.sh
./LANCER.sh
```

## Secure vault

At startup, create or unlock `keys/coffre.localcrypt.vault`.

- **Enregistrer** (Save) stores the key in the vault (encrypted)
- **Enregistrer sous…** (Save as) exports a JSON key in clear, for sharing
- Inactivity (5 minutes) or **Verrouiller coffre** (Lock vault) wipes the keys from memory

There is no password recovery. See [SECURITY.md](SECURITY.md) for the threat model.

## Where files are

- `keys/coffre.localcrypt.vault`: encrypted container
- `keys/mes-cles/`: older keys in clear (to migrate into the vault)
- `keys/*.localcrypt.json`: example keys (source repository only, never shipped)
- `exports/`: QR codes and share kits
- `legal/`: terms, privacy, legal notices (shown in the app)

## USB mode

Copy the whole LocalCrypt folder (with `.venv`, or let it be recreated) to a USB stick.
The installed exe also keeps `keys\` and `exports\` next to itself.

## Legal and privacy

- First launch: you accept the terms and the license
- **About / donations** button: legal texts, GitHub update check, support links
- Provided **as is**; **non-commercial** use only; no telemetry

## Updates

Read-only comparison with the latest GitHub release of `Mr-Aurevo-X/LocalCrypt`.
Nothing is downloaded automatically: a banner and an "open the release" button appear.
It can be turned off in About (`checkGithubUpdates` in the Mr-Aurevo-X settings).

## Support (optional donations)

A donation is **not** a license fee and does not buy support or updates.

- Crypto tips: https://github.com/Mr-Aurevo-X#user-content-support (or copy from About)
- Discord (contact): https://discord.com/users/406891052516114442

## Development

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Windows build: `Build.cmd` (fresh `.venv-build` from `requirements-build.txt`, PyInstaller exe in `dist\`),
`Build.cmd setup` (also builds the Inno Setup installer). Release zip: `python scripts/package-zip.py`.
Changes: [CHANGELOG.md](CHANGELOG.md).

## License

LocalCrypt is source-available under the **PolyForm Noncommercial License 1.0.0**.
See [LICENSE](LICENSE), [NOTICE](NOTICE) and [TRADEMARK.md](TRADEMARK.md).
A French informative translation is in [LICENSE.fr.md](LICENSE.fr.md).
