# Conditions d'utilisation : LocalCrypt

Éditeur : Mr-Aurevo-X · Produit : LocalCrypt · Copyright (C) 2026 Mr-Aurevo-X
Code source : https://github.com/Mr-Aurevo-X/LocalCrypt

Ces conditions expliquent comment LocalCrypt est fourni. Ce n'est **pas** une licence et elles ne
limitent pas les droits que vous donne la licence publique générale GNU.

## 1. Licence

LocalCrypt est un logiciel libre sous **GNU General Public License v3.0 ou ultérieure** (fichier `LICENSE`,
seul le texte anglais fait foi). Vous pouvez l'utiliser pour tout usage, l'étudier, le modifier et le
redistribuer selon les termes de la GPL. Le code source complet est publié à l'adresse ci-dessus.

Les versions publiées jusqu'à la v1.4.9 incluse restent sous leur ancienne licence (PolyForm
Noncommercial 1.0.0).

## 2. Sans garantie

LocalCrypt est fourni **« en l'état », sans aucune garantie**, expresse ou implicite, dans la limite
permise par la loi (articles 15 et 16 de la GPL). Vous l'utilisez à vos risques.

## 3. Mot de passe perdu = données perdues

Il n'existe **aucune récupération, aucune porte dérobée, aucune réinitialisation**. Si vous oubliez le mot
de passe maître du coffre ou une passphrase AES, ou si vous perdez un fichier de clé raw, les données
chiffrées avec **ne peuvent être récupérées par personne**, pas même par l'éditeur. Gardez une sauvegarde
du fichier coffre et de vos passphrases en lieu sûr.

## 4. Un codage n'est pas un chiffrement

Morse, binaire, substitution et « Substitution+ » (Vigenère autokey) sont des **codages et chiffrements
classiques, pour le jeu et l'apprentissage**. Ils **ne sont pas sûrs** : on les casse à la main ou avec
n'importe quel outil en ligne. Ne les utilisez jamais pour protéger un vrai secret. Seule la page **Chiffrement AES**
(AES-256-GCM avec Argon2id) protège réellement un contenu.

## 5. Votre responsabilité

- Les clés exportées en clair (fichier JSON, QR PNG, kit ZIP) contiennent des secrets : protégez-les
  comme des mots de passe.
- Vérifiez les règles qui s'appliquent au chiffrement là où vous vivez.
- Les exe Windows ne sont pas signés Authenticode : Windows SmartScreen peut afficher un avertissement de
  réputation. Vous pouvez aussi lancer LocalCrypt depuis le code source.

## 6. Mises à jour

Aucune version future, aucun correctif ni support n'est garanti. La vérification facultative des mises à
jour compare seulement des numéros de version avec GitHub et ouvre la page de la release dans votre
navigateur quand vous cliquez ; LocalCrypt ne télécharge et n'installe jamais rien tout seul.

## 7. Dons

Les dons sont **volontaires**. Ce **n'est pas** un prix de licence et ils **n'achètent ni support, ni mise
à jour, ni aucun droit**. Une transaction en cryptomonnaie est irréversible : **aucun remboursement** n'est
possible. Vérifiez l'adresse **et** le réseau avant d'envoyer.

## 8. Contributions

Les issues sont les bienvenues (bugs, idées). Les pull requests ne sont pas acceptées. Failles de
sécurité : voir `SECURITY.md` (signalement privé).

## 9. Droit applicable

Droit français, sous réserve des règles impératives de protection des consommateurs de votre pays de
résidence.
