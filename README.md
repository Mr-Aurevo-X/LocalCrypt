# LocalCrypt

Application **bureau** 100 % locale (Windows et Linux) — thème **Void Glow**.

- **Coder / décoder** : Morse, binaire UTF-8, substitution, Substitution+ (autokey)
- **Chiffrer / déchiffrer** : AES-256-GCM (Argon2id ou clé raw) — texte et fichiers
- **Coffre sécurisé** : conteneur chiffré pour toutes les clés
- **Partage** : JSON, QR PNG, kit ZIP (export volontaire en clair)

Ancien nom : Greatuit (fichiers `.greatuit.*` encore lisibles).

> Le hash n’est pas inclus (déjà dans la Suite).

## Lancer (Windows)

1. Python 3.11+ (Add to PATH).
2. Double-clic `LANCER.bat`

## Lancer (Linux)

```bash
sudo apt install python3 python3-venv python3-tk libzbar0
chmod +x LANCER.sh
./LANCER.sh
```

## Coffre sécurisé

Au lancement : créer / déverrouiller `keys/coffre.localcrypt.vault`.

- **Enregistrer** → dans le coffre (chiffré)
- **Enregistrer sous…** → export JSON clair (partage)
- Inactivité / **Verrouiller coffre** → purge mémoire

## Où sont les fichiers

- `keys/coffre.localcrypt.vault` — conteneur chiffré
- `keys/mes-cles/` — ancien clair (à migrer)
- `keys/*.localcrypt.json` — exemples
- `exports/` — QR / kits

## Mode USB

Copier tout le dossier LocalCrypt (avec `.venv` ou recreation auto) sur une clé USB.

## Tests

```bash
.venv\Scripts\python.exe -m pytest -q
```
