# LocalCrypt : à lire avant de commencer

## Codage ou chiffrement ?

- Page **« Codages ludiques »**, marquée **NON SÛRS** : Morse, binaire, substitution, Substitution+. Ce sont des
  codages et des chiffrements classiques, pour le jeu et l'apprentissage. **Ils ne protègent rien** : un
  curieux les casse en quelques minutes. Ne les utilisez jamais pour un vrai secret.
- Page **« Chiffrement AES »**, marquée **SÛR** : AES-256-GCM, clé dérivée de votre passphrase par Argon2id (ou clé
  aléatoire « raw »). C'est le seul mode qui protège réellement un contenu, à condition que la passphrase
  soit forte.

## Mot de passe perdu = données perdues

Le coffre et les fichiers chiffrés ne s'ouvrent qu'avec le bon mot de passe maître, la bonne passphrase ou
le bon fichier de clé raw. **Il n'y a aucune récupération possible**, ni par vous, ni par l'éditeur.
Sauvegardez le fichier `keys\coffre.localcrypt.vault` (dans `%LOCALAPPDATA%\LocalCrypt\`) et notez vos passphrases en lieu sûr.

## 100 % local

Pas de compte, pas de télémétrie, pas de serveur Mr-Aurevo-X. Le seul accès réseau est la vérification
facultative des mises à jour (`api.github.com`), désactivable dans « À propos ». Détails : onglet
« Confidentialité ».

## Logiciel libre, sans garantie

LocalCrypt est sous licence GPL-3.0-or-later et fourni « en l'état », sans aucune garantie.
Code source : https://github.com/Mr-Aurevo-X/LocalCrypt
