# Clés LocalCrypt

- `*.localcrypt.json` — substitution simple (`type: substitution`) ou **Substitution+** (`type: poly-subst`)
- `*.localcrypt-aes.json` — AES (Argon2id + salt, ou clé raw)

La passphrase n'est **jamais** stockée dans le fichier Argon2id.
Partage possible aussi via QR PNG ou kit ZIP depuis l'application.
