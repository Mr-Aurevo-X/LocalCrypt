# Privacy Policy: LocalCrypt

Publisher: Mr-Aurevo-X · Product: LocalCrypt · Copyright (C) 2026 Mr-Aurevo-X

## 1. What the publisher collects: nothing

LocalCrypt has no account, no analytics, no telemetry, no crash reporting and no Mr-Aurevo-X server.
The publisher receives no data from the app.

## 2. Local processing

Encoding, encryption and decryption run on your computer. Your texts, files, keys, passphrases and master
password are **never sent over the network**.

## 3. Network access

LocalCrypt makes **one** kind of network request, and only if the update check is on (it is on by default):

| Domain | When | What is sent |
|---|---|---|
| `api.github.com` | at startup and when you open About | an HTTPS GET for the latest LocalCrypt release. GitHub (Microsoft) receives your IP address and the User-Agent `LocalCrypt/<version> (+https://github.com/Mr-Aurevo-X/LocalCrypt)`. Nothing else. |

Turn it off in **About → Updates** (untick the box). Nothing is ever downloaded or installed.

Links you click open in your **browser**, not in the app: the GitHub release page (`github.com`) and the
Discord contact page (`discord.com`). Those sites' own privacy policies apply. Copying a donation address
uses the local clipboard only.

## 4. What is stored locally, and where

| What | Where |
|---|---|
| Encrypted vault (all your saved keys) | `keys\coffre.localcrypt.vault`, next to `LocalCrypt.exe` (or next to the source folder) |
| Terms acceptance (the accepted version number only) | `keys\.legal-accepted.json`, same folder |
| Keys saved in clear by older versions | `keys\mes-cles\` |
| QR codes, share kits, clear exports | `exports\` by default, or wherever you choose to save them |
| Update-check preference | `%LOCALAPPDATA%\Mr-Aurevo-X\user-settings.json` (`checkGithubUpdates`) |
| Encrypted / decrypted files | wherever you choose to save them |

Text copied with the copy buttons is cleared from the clipboard after 30 seconds if it did not change.
The Windows exe unpacks itself to a temporary `%TEMP%\_MEI…` folder while it runs; it is removed when the
app closes.

The interface is shown by Microsoft Edge WebView2 (part of Windows) in a private profile kept in a
temporary folder and deleted when the app closes: no cache, history or cookies are kept. The page is
loaded from the app's own files; it loads nothing from the internet.

## 5. Deleting everything

Uninstalling LocalCrypt does **not** delete your vault or exports, on purpose. To remove everything, delete
the `keys\` and `exports\` folders next to the app and the file
`%LOCALAPPDATA%\Mr-Aurevo-X\user-settings.json`. Deleting the vault deletes every key it contains,
permanently.

## 6. Contact

GitHub: https://github.com/Mr-Aurevo-X/LocalCrypt (issues; security reports: see `SECURITY.md`)
