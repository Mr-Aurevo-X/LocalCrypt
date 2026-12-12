# LocalCrypt: read this before you start

## Encoding or encryption?

- **“Fun encodings”** page, marked **NOT SECURE**: Morse, binary, substitution, Substitution+. These are
  classical encodings and ciphers, for fun and learning. **They protect nothing**: a curious person breaks
  them in a few minutes. Never use them for a real secret.
- **“AES encryption”** page, marked **SECURE**: AES-256-GCM, with a key derived from your passphrase by
  Argon2id (or a random “raw” key). It is the only mode that really protects content, provided the
  passphrase is strong.

## Lost password = lost data

The vault and the encrypted files only open with the right master password, the right passphrase or the
right raw key file. **There is no way to recover them**, neither for you nor for the publisher.
Back up the `keys\coffre.localcrypt.vault` file (in `%LOCALAPPDATA%\LocalCrypt\`) and keep your passphrases somewhere safe.

## 100 % local

No account, no telemetry, no Mr-Aurevo-X server. The only network access is the optional update check
(`api.github.com`), which you can turn off in “About”. Details: “Privacy” tab.

## Free software, without warranty

LocalCrypt is licensed under GPL-3.0-or-later and provided “as is”, without any warranty.
Source code: https://github.com/Mr-Aurevo-X/LocalCrypt
