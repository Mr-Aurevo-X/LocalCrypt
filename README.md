# LocalCrypt

Application **bureau** 100 % locale (Windows et Linux) — thème **Void Glow**.  
© 2026 Mr-Aurevo-X · Licence **PolyForm Noncommercial 1.0.0** (`LICENSE`).

- **Coder / décoder** : Morse, binaire UTF-8, substitution, Substitution+ (autokey)
- **Chiffrer / déchiffrer** : AES-256-GCM (Argon2id ou clé raw) — texte et fichiers
- **Coffre sécurisé** : conteneur chiffré pour toutes les clés
- **Partage** : JSON, QR PNG, kit ZIP (export volontaire en clair)

Ancien nom : Greatuit (fichiers `.greatuit.*` encore lisibles).

> Le hash n’est pas inclus (déjà dans la Suite).

## Légal / protection

- Premier lancement : acceptation des **CGU** + licence
- Dossier `legal/` : CGU, confidentialité, mentions, licences, note LocalCrypt
- Bouton **À propos / dons** : textes + **vérif maj GitHub** + liens de soutien
- Fourni **en l’état** ; usage **non commercial** ; pas de télémétrie éditeur

## Mises à jour

Comparaison lecture seule avec GitHub Latest (`Mr-Aurevo-X/LocalCrypt`).  
Pas de téléchargement auto — bandeau + bouton « Ouvrir la release ».  
Désactivable dans À propos (`checkGithubUpdates` dans les réglages Mr-Aurevo-X).

## Soutien (dons facultatifs)

Un don **n’est pas** un prix de licence et n’achète ni support ni mises à jour.

- Dons crypto : https://github.com/Mr-Aurevo-X#user-content-support (ou copie depuis À propos)
- Discord (contact) : https://discord.com/users/406891052516114442

## Installer (Windows)

1. Télécharge `LocalCrypt-Setup-1.4.7.exe` sur la page Releases et lance-le (**sans droits admin**).
2. Installation dans `%LOCALAPPDATA%\Programs\LocalCrypt\`, raccourci menu Démarrer, désinstallation via Paramètres → Applications.
3. Ton coffre et tes exports sont créés à côté de l’exe (`keys\`, `exports\`) : ils ne sont **jamais** inclus dans l’installeur et la désinstallation ne les supprime pas.
4. Mise à jour : relance le nouveau setup.

## Lancer depuis les sources (Windows)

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
- `legal/` — CGU / RGPD / mentions

## Mode USB

Copier tout le dossier LocalCrypt (avec `.venv` ou recreation auto) sur une clé USB.

## Tests

```bash
.venv\Scripts\python.exe -m pytest -q
```
