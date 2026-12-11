# Security Policy - LocalCrypt

## Scope

LocalCrypt is a **local** desktop app (Windows and Linux, Python with a web interface shown
by pywebview; no local server, strict Content-Security-Policy, no remote content). Everything it
encodes, encrypts or stores stays on your machine.

- **No telemetry**, no analytics, no account, no Mr-Aurevo-X server.
- Outbound network happens only in these cases:
  - an **optional**, read-only check of the latest GitHub release of `Mr-Aurevo-X/LocalCrypt`
    (host allowlisted, nothing is downloaded or installed; can be turned off in About);
  - **support links** (Discord, crypto tips), opened in your browser only when you click them.
- Official builds are only the Releases of `Mr-Aurevo-X/LocalCrypt`. Forks and modified
  copies are not covered by this policy.

## Reporting a vulnerability

- Use **private vulnerability reporting** on GitHub:
  https://github.com/Mr-Aurevo-X/LocalCrypt/security/advisories/new
- If that is not possible: a private message on Discord, https://discord.com/users/406891052516114442
- Please do **not** open a public issue with exploit details or sample secrets.

Include the LocalCrypt version (About window or `version.json`), your OS, and steps to reproduce.
Reports are handled on a best-effort basis. Only the latest release receives fixes.
LocalCrypt is provided as is, without warranty (GPL-3.0-or-later, sections 15 and 16).

## Cryptography

- Text and file encryption: **AES-256-GCM** (pyca `cryptography`), random 96-bit nonce per message.
- Keys from a passphrase: **Argon2id** (time cost 3, memory 64 MiB, parallelism 4, random 128-bit salt),
  or a random 256-bit raw key.
- Morse, binary, substitution and "Substitution+" are **encodings / classical ciphers**, not security.
  Do not use them to protect real secrets.

## Vault threat model

The vault (`keys/coffre.localcrypt.vault`, next to the app or the installed exe) is a single
AES-256-GCM container whose key is derived from your master password with Argon2id. Keys exist
in clear only in memory while the vault is unlocked.

Protects against:
- someone who copies the vault file, a backup or a USB stick, without your master password
  (offline guessing is slowed by Argon2id; strength depends on your password, minimum 10 characters);
- tampering with the vault file (GCM authentication: a modified file fails to open);
- leftover secrets after you walk away: the vault locks itself after 5 minutes of inactivity,
  and secrets copied to the clipboard are cleared after 30 seconds if the clipboard did not change.

Does **not** protect against:
- malware, keyloggers or anyone with control of your unlocked session or of the process memory;
- a forgotten master password: there is no recovery, no backdoor, no reset;
- keys you export **in clear** on purpose (JSON, QR PNG, share kit ZIP in `exports/`): treat them as secrets;
- copies made by the OS or third-party tools (clipboard history, cloud sync of the folder, backups of exports);
- weak passphrases.

Uninstalling LocalCrypt does **not** delete `keys/` or `exports/`: delete them yourself if needed.

## Dependencies

Versions are pinned in `requirements.txt` (`requirements-dev.txt` adds the test tools).
The app never installs or updates anything by itself.
