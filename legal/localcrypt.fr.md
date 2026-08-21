# LocalCrypt — note confidentialité (spécifique produit)

Éditeur : Mr-Aurevo-X · Produit : LocalCrypt  
Copyright © 2026 Mr-Aurevo-X. Tous droits réservés.

## Fonctionnement

LocalCrypt est une application **bureau 100 % locale** (Python + Tkinter).  
Pas de compte, pas de télémétrie, pas d’analytics, pas de serveur Mr-Aurevo-X.

Les clés, le coffre (`*.localcrypt.vault`), les fichiers chiffrés et les exports restent **sur votre machine** (ou clé USB).  
Vous êtes responsable de la confidentialité de votre mot de passe maître, des clés exportées en clair, des QR et des kits ZIP.

## Réseau

LocalCrypt **n’ouvre pas le réseau** pour chiffrer, décoder ou gérer le coffre.

Exceptions **volontaires / opt-out** :
- Vérification des mises à jour : comparaison lecture seule avec `api.github.com` (GitHub Latest). Désactivable dans **À propos**. Pas de téléchargement automatique.
- Liens Discord, PayPal, Revolut (soutien / dons).

Voir aussi `privacy.fr.md` (kit Suite) et `LICENSE` (PolyForm Noncommercial 1.0.0).
