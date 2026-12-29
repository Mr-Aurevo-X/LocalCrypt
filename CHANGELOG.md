# Changelog

## 1.5.6

- About shows the project's new address: github.com/MrAurevo/LocalCrypt.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 1.5.5

- **Security: encrypting with an AES passphrase now requires at least 10 characters.** Anything already encrypted with a
  shorter passphrase can still be decrypted.
- Making a share kit no longer reuses or empties a folder that was already there.
- The title bar shows the app name and version.
- The author's name is now shown as Mr-Aurevo.
- Updates: release pages are also accepted from the project's new GitHub home, MrAurevo. Install this version so that the
  button of an update notice keeps opening the release page after the move; earlier versions refuse the new address.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 1.5.4

- New app icon.
- Close button translated.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 1.5.3

- **An AES key is now saved in the vault before it encrypts anything.** Until now, a new key stayed in memory until
  you pressed "Save in the vault". If the vault locked, the app closed or another key took its place first, what it
  had encrypted could no longer be read, even with the right passphrase. The app now saves the key by itself and says so.
- **Vault: a new AES key no longer replaces another one of the same name.** Until now, saving two keys under the
  proposed name kept only the second one, without a word, and what the first had encrypted could no longer be read.
  Both are now kept: the new one gets a number ("raw-key-2") and the app says so. Importing a key file and
  migrating the `mes-cles` folder follow the same rule. Keys already lost with an earlier version
  cannot be recovered by this update.
- New: change the master password of the vault, on the Keys page.
- Safer saving: the vault file is fully written to disk before it replaces the previous one, and a failed save
  leaves the previous file untouched.
- Migrating the `mes-cles` folder no longer stops at the first unreadable file: these files are listed with the
  reason and left in place.
- Copied text now asks Windows to keep it out of the clipboard history (Win+V) and the cloud clipboard.
- Substitution: tables containing `;`, `=`, `\` or spaces at the edges are kept as they are, and the case-sensitive
  setting is no longer lost. In the table text, write these characters with a `\` in front.
- Substitution+: œ and æ become OE and AE instead of being dropped.

Vaults and keys from earlier versions open as before.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 1.5.2

- Crypto tips: the dialog now works the same way in every app; the Discord and tips buttons no longer open twice per click; XRP and XLM are shown with no destination tag or memo.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 1.5.1

- English: US spelling (Minimize, Maximize, License, startup) and shorter button labels ("Open folder", "Open release", "View release", "Crypto tips").
- Legal: the in-app terms now say they are governed by Belgian law, like `TERMS.md`.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 1.5.0

- New interface, shared with the other Mr-Aurevo-X apps: a local web page in its own window (pywebview,
  Microsoft Edge WebView2 on Windows) instead of Tkinter. No local server, nothing loaded from the internet,
  strict Content-Security-Policy. The crypto core, the vault format and the key files are unchanged.
- The exe, the installer, the shortcuts and the page now use the LocalCrypt padlock icon.
- The window has the suite's own title bar (move, double-click to maximise, resize from the edges).
- French and English: every screen, warning, error message and legal text, with a FR / EN switch. The language
  is shared with the other Mr-Aurevo-X apps. The ZIP share kit's readme is in both languages.
- A shared settings file that cannot be read is left as it is instead of being replaced.
- The page can call only the public methods of its interface: pywebview also answered calls to private
  attributes by name (`_x.y`), which reached the vault object.
- Your vault, keys and exports now live in `%LOCALAPPDATA%\LocalCrypt\`, not next to the exe: installed in
  Program Files, the app stopped at start. Data that 1.4.9 or earlier kept next to the exe is copied there once,
  without overwriting or deleting anything. A copy holding a `LocalCrypt.portable` file stays portable (its data
  stays in its own folder). A data folder that cannot be written to now shows a plain message.
- The installer checks for the WebView2 runtime (part of Windows 11) and installs it only if it is missing.
- License changed to GPL-3.0-or-later. Versions up to 1.4.9 stay under the PolyForm Noncommercial License 1.0.0.
- New legal texts: `TERMS.md`, `PRIVACY.md`, `THIRD_PARTY_NOTICES.md`, a GPL-compatible `TRADEMARK.md`, and the
  in-app terms, privacy policy and notices to match. You accept the new terms once at first launch.
- « À propos » shows the license, a link to the source code and the "provided as is, without warranty" line.
- Morse, binary, substitution and Substitution+ are now clearly labelled as not secure (fun and learning only),
  on their own page apart from AES.
- The AES tab and the vault creation screen warn that a lost passphrase or master password means lost data.
- Key files and the vault now reject out-of-range Argon2id parameters, and a damaged vault file shows an error
  instead of crashing.
- Donations: full legal text, and the network is shown when you copy an address (XRP: no destination tag,
  Stellar: no memo).
- The update check identifies itself as `LocalCrypt/<version>`; the exe carries Windows file version details.
- Pillow 13.0.0 (security fixes).
- Issues are welcome; security reports go through GitHub private vulnerability reporting.

## 1.4.9

- In-app legal texts (licenses / notices, privacy policy) now describe LocalCrypt itself: Python + Tkinter,
  cryptography, qrcode, Pillow, pyzbar/ZBar, PyInstaller, and its only network access (optional update check).
  They are LocalCrypt-owned and no longer generic suite texts.
- `legal/ISOLATION.md` rewritten for LocalCrypt.
- Clean Windows build: fresh build venv with only the runtime requirements and a pinned PyInstaller.
- Release zip (source, for Linux and Windows) is back; it never contains the `keys/` folder.
- Installer kit 1.1.1: if LocalCrypt is still running and cannot be closed, setup stops with a message instead of leaving a half-updated install.

## 1.4.8

- Standard PolyForm Noncommercial 1.0.0 `LICENSE` plus `NOTICE`, `SECURITY.md`, English README.
- Fixed garbled accented characters in some French interface texts.
- Installer kit 1.1.0.

## 1.4.7

- First Windows installer (per-user, no admin rights) and single-file exe.
- The exe keeps `keys\` and `exports\` next to itself.
