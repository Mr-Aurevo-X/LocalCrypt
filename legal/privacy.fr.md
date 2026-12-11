# Politique de confidentialité : LocalCrypt

Éditeur : Mr-Aurevo-X · Produit : LocalCrypt · Copyright (C) 2026 Mr-Aurevo-X

## 1. Ce que l'éditeur collecte : rien

LocalCrypt n'a ni compte, ni statistiques, ni télémétrie, ni rapport de plantage, ni serveur Mr-Aurevo-X.
L'éditeur ne reçoit aucune donnée de l'application.

## 2. Traitement local

Le codage, le chiffrement et le déchiffrement se font sur votre ordinateur. Vos textes, fichiers, clés,
passphrases et mot de passe maître ne sont **jamais envoyés sur le réseau**.

## 3. Accès réseau

LocalCrypt fait **un seul** type de requête réseau, et seulement si la vérification des mises à jour est
active (elle l'est par défaut) :

- Domaine : `api.github.com`
- Quand : au démarrage et à l'ouverture de « À propos »
- Ce qui est envoyé : une requête HTTPS GET sur la dernière release de LocalCrypt. GitHub (Microsoft)
  reçoit votre adresse IP et le User-Agent `LocalCrypt/<version> (+https://github.com/Mr-Aurevo-X/LocalCrypt)`.
  Rien d'autre.

Pour la désactiver : **À propos → Mises à jour** (décocher la case). Rien n'est jamais téléchargé ni installé.

Les liens sur lesquels vous cliquez s'ouvrent dans votre **navigateur**, pas dans l'app : la page de release
GitHub (`github.com`) et la page de contact Discord (`discord.com`). Les politiques de confidentialité de
ces sites s'appliquent. Copier une adresse de don utilise seulement le presse-papiers local.

## 4. Ce qui est stocké en local, et où

- Coffre chiffré (toutes vos clés enregistrées) : `keys\coffre.localcrypt.vault`, à côté de
  `LocalCrypt.exe` (ou du dossier source)
- Acceptation des conditions (numéro de version accepté seulement) : `keys\.legal-accepted.json`
- Clés enregistrées en clair par d'anciennes versions : `keys\mes-cles\`
- QR, kits de partage, exports en clair : `exports\` par défaut, ou là où vous les enregistrez
- Préférence de vérification des mises à jour : `%LOCALAPPDATA%\Mr-Aurevo-X\user-settings.json`
  (`checkGithubUpdates`)
- Fichiers chiffrés / déchiffrés : là où vous les enregistrez

Le texte copié avec les boutons « Copier » est effacé du presse-papiers après 30 secondes s'il n'a pas
changé. L'exe Windows se décompresse dans un dossier temporaire `%TEMP%\_MEI…` pendant qu'il tourne ; ce
dossier est supprimé à la fermeture.

L'interface s'affiche avec Microsoft Edge WebView2 (composant de Windows), dans un profil privé placé
dans un dossier temporaire et supprimé à la fermeture : ni cache, ni historique, ni cookies ne sont
gardés. La page vient des fichiers de l'app ; elle ne charge rien depuis Internet.

## 5. Tout effacer

La désinstallation ne supprime **pas** le coffre ni les exports, volontairement. Pour tout retirer,
supprimez les dossiers `keys\` et `exports\` à côté de l'app et le fichier
`%LOCALAPPDATA%\Mr-Aurevo-X\user-settings.json`. Supprimer le coffre supprime définitivement toutes les
clés qu'il contient.

## 6. Contact

GitHub : https://github.com/Mr-Aurevo-X/LocalCrypt (issues ; failles de sécurité : voir `SECURITY.md`)
