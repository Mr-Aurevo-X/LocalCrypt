# Greatuit

Application **bureau** 100 % locale (Windows et Linux) pour :

- **Coder / décoder** : Morse, binaire UTF-8, substitution à clé partageable
- **Chiffrer / déchiffrer** : AES-256-GCM (Argon2id ou clé raw) — texte et fichiers
- **Partager une clé** : fichier JSON, QR code PNG, kit ZIP

Aucun navigateur, aucun serveur, aucune connexion réseau.

> Le hash n’est pas inclus (déjà couvert par un outil de la Suite).

## Lancer (Windows)

1. Installez [Python 3.11+](https://www.python.org/downloads/) (cocher « Add to PATH »).
2. Double-cliquez `LANCER.bat`  
   (crée `.venv`, installe les dépendances au premier lancement, ouvre Greatuit).

## Lancer (Linux)

```bash
sudo apt install python3 python3-venv python3-tk libzbar0   # Debian/Ubuntu
chmod +x LANCER.sh
./LANCER.sh
```

## Coffre sécurisé (conteneur)

Au lancement : création ou déverrouillage d’un **coffre** AES-256-GCM (`keys/coffre.greatuit.vault`).

- **Enregistrer** → clé stockée **dans le coffre** (chiffrée au repos)
- **Enregistrer sous…** → export JSON **en clair** (pour partager) — à utiliser volontairement
- Inactivité / **Verrouiller coffre** → clés effacées de la mémoire
- Onglet **Mes clés** → contenu du coffre + migration depuis `mes-cles/`

Sans le mot de passe maître, le fichier coffre est illisible.

Complement OS recommandé : BitLocker (Windows) ou chiffrement disque Linux.

## Où sont mes clés ?

- **`keys/coffre.greatuit.vault`** — conteneur chiffré (source de vérité)
- **`keys/mes-cles/`** — ancien stockage clair (à migrer puis supprimer)
- **`keys/`** — exemples fournis (non secrets)
- **`exports/`** — QR / kits / exports volontaires en clair

## Mode USB portable

1. Copiez **tout le dossier** Greatuit (y compris `.venv` si déjà créé) sur une clé USB.
2. Sur l’autre PC : lancez `LANCER.bat` ou `LANCER.sh` depuis ce dossier.
3. Chemins relatifs uniquement — pas besoin d’installer Greatuit « système ».

Si `.venv` n’est pas présent ou vient d’un autre OS, le script en recrée un localement.

## Utilisation rapide

### Codage (onglet Convertir)

1. Choisir Morse, Binaire, Substitution ou **Substitution+**.
2. Saisir le texte clair → **Encoder**, ou le texte codé → **Décoder**.
3. Substitution : éditer la map `A=P;B=+;…`, importer/exporter JSON, QR ou kit.
4. **Substitution+** (niveau moyen+) : mot-clé long (≥ 8 lettres) → polyalphabétique **autokey**, texte normalisé (sans accents/espaces), groupes de 5. Toujours **pas** un secret militaire — pour ça → AES.

### Chiffrement (onglet AES)

1. **Nouvelle clé (passphrase)** ou **Nouvelle clé raw**, ou importer une clé.
2. Saisir la passphrase (mode Argon2id).
3. **Chiffrer** / **Déchiffrer** texte, ou fichiers (`.greatuit.enc`).
4. Exporter la clé (JSON / QR / kit) vers l’autre PC — **la passphrase n’est jamais dans le fichier** (sauf clé raw).

Règle d’or : avec la **bonne clé**, déchiffrer restaure exactement le contenu d’origine.

## Sécurité session

- Copie d’un secret → presse-papiers effacé automatiquement après **30 s**.
- Inactivité **5 min**, changement d’onglet ou fermeture → passphrase AES oubliée et champs vidés.

## Tests

```bash
.venv\Scripts\python.exe -m pytest -q          # Windows
.venv/bin/python -m pytest -q                  # Linux
```

## Dépendances

Voir `requirements.txt` : `cryptography`, `qrcode`, `Pillow`, `pyzbar`.

Linux : paquet système `libzbar0` requis pour lire les QR.
