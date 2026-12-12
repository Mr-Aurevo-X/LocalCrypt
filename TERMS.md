# Terms of Use: LocalCrypt

Publisher: Mr-Aurevo-X · Product: LocalCrypt · Copyright (C) 2026 Mr-Aurevo-X
Source code: https://github.com/Mr-Aurevo-X/LocalCrypt

These terms explain how LocalCrypt is provided. They are **not** a license and do not limit the rights
that the GNU General Public License gives you.

## 1. License

LocalCrypt is free software under the **GNU General Public License v3.0 or later** (`LICENSE`). You may use it
for any purpose, study it, modify it and redistribute it under the terms of the GPL. The complete source code
is published at the address above.

Releases up to and including v1.4.9 were published under the PolyForm Noncommercial License 1.0.0 and stay
under that license.

## 2. No warranty

LocalCrypt is provided **as is, without warranty of any kind**, express or implied, to the extent permitted
by law (see sections 15 and 16 of the GPL). You use it at your own risk.

## 3. A lost password means lost data

There is **no password recovery, no backdoor and no reset**. If you forget the vault master password or an
AES passphrase, or if you lose a raw key file, the data encrypted with it **cannot be recovered** by anyone,
including the publisher. Keep a backup of your vault file and of your passphrases in a safe place.

## 4. Encodings are not encryption

Morse, binary, substitution and "Substitution+" (autokey Vigenère) are **classical encodings and ciphers,
for fun and learning only**. They are **not secure**: they can be broken by hand or by any online tool.
Never use them to protect real secrets. Only the **AES encryption** page (AES-256-GCM with Argon2id) protects content.

## 5. Your responsibility

- Keys exported in clear (JSON file, QR PNG, share kit ZIP) contain secrets: protect them like passwords.
- Check the rules that apply to encryption where you live.
- Windows builds are not Authenticode-signed: Windows SmartScreen may show a reputation warning. You can
  build LocalCrypt from source instead.

## 6. Updates

No future version, fix or support is guaranteed. The optional update check only compares version numbers
with GitHub and opens the release page in your browser when you click; LocalCrypt never downloads or
installs anything by itself.

## 7. Donations

Donations are **voluntary**. They are **not** a license fee and do **not** buy support, updates or any right.
Cryptocurrency transactions are irreversible: **no refund** is possible. Check the address **and** the
network before sending.

## 8. Contributions

Issues are welcome (bugs, ideas). Pull requests are not accepted. Security issues: see `SECURITY.md`
(private reporting).

## 9. Governing law

Belgian law, subject to the mandatory consumer protection rules of your country of residence.
