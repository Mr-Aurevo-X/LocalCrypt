# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""English versions of the messages the Python side shows in the interface.

The crypto core and the key modules raise their errors in French and stay unchanged:
the bridge (web_api.Api) passes every message, file dialog title and key label through
translate() before it reaches the page. tests/test_i18n.py checks that every message
written in the package has an English version here.
"""

from __future__ import annotations

import re

EXACT: dict[str, str] = {
    # aes_crypto.py
    "Passphrase vide.": "Empty passphrase.",
    "Clé raw AES-256 : 32 octets requis.": "Raw AES-256 key: 32 bytes required.",
    "Document de clé AES invalide.": "Invalid AES key document.",
    "Clé AES-256 invalide.": "Invalid AES-256 key.",
    "Payload ciphertext invalide.": "Invalid ciphertext payload.",
    "Clé raw invalide.": "Invalid raw key.",
    "Passphrase requise pour cette clé.": "This key needs a passphrase.",
    "Clé ou passphrase incorrecte.": "Wrong key or passphrase.",
    # binary.py
    "Séquence binaire non décodable en UTF-8": "This binary sequence is not valid UTF-8",
    # clipboard.py
    "Presse-papiers occupé, réessayez.": "The clipboard is busy, try again.",
    "Aucun outil de presse-papiers trouvé (installez wl-clipboard, xclip ou xsel).": (
        "No clipboard tool found (install wl-clipboard, xclip or xsel)."
    ),
    "Mémoire insuffisante pour le presse-papiers.": "Not enough memory for the clipboard.",
    "Presse-papiers inaccessible.": "The clipboard cannot be reached.",
    # keys.py
    "JSON de clé invalide.": "Invalid key JSON.",
    "Version LocalCrypt non supportée.": "Unsupported LocalCrypt version.",
    "Ce fichier n'est pas une clé de substitution.": "This file is not a substitution key.",
    "Ce fichier n'est pas une clé Substitution+.": "This file is not a Substitution+ key.",
    "Ce fichier n'est pas une clé AES.": "This file is not an AES key.",
    # poly_subst.py
    "Mot-cle trop court (min. 8 lettres A-Z apres normalisation). Plus c'est long, plus c'est solide.": (
        "Keyword too short (at least 8 letters A-Z after normalisation). The longer, the stronger."
    ),
    "Document poly-subst invalide.": "Invalid Substitution+ document.",
    # qr_share.py
    "Clé trop volumineuse pour un QR fiable — utilisez l'export fichier.": (
        "Key too large for a reliable QR code: use the file export."
    ),
    "Payload QR invalide.": "Invalid QR payload.",
    "Aucun QR code détecté dans l'image.": "No QR code found in the image.",
    # release_notice.py
    "Vérification des mises à jour désactivée.": "Update check turned off.",
    "Langue inconnue.": "Unknown language.",
    # substitute.py
    "La map de substitution est vide ou invalide.": "The substitution table is empty or invalid.",
    "Clés et valeurs doivent être des chaînes.": "Keys and values must be strings.",
    # vault.py
    "Un coffre existe déjà.": "A vault already exists.",
    "Aucun coffre. Créez-en un d'abord.": "No vault yet. Create one first.",
    "Fichier coffre invalide.": "Invalid vault file.",
    "Coffre verrouillé.": "Vault locked.",
    "Coffre incohérent (salt manquant).": "Inconsistent vault (missing salt).",
    "Entrée introuvable dans le coffre.": "Entry not found in the vault.",
    "Mot de passe maître incorrect.": "Wrong master password.",
    # web_api.py
    "Map vide.": "Empty table.",
    "Aucune clé AES chargée.": "No AES key loaded.",
    "Document inconnu.": "Unknown document.",
    "Les mots de passe ne correspondent pas.": "The passwords do not match.",
    "Sens inconnu.": "Unknown direction.",
    "Nom de clé requis.": "A key name is required.",
    "JSON ciphertext invalide.": "Invalid ciphertext JSON.",
    "Ce QR contiendrait le secret de la clé raw : il n'est pas affiché. "
    "Utilisez « Enregistrer le QR » si vous devez vraiment le partager.": (
        "This QR code would hold the raw key's secret, so it is not shown. "
        "Use “Save QR code” if you really need to share it."
    ),
    "Aucun fichier exporté.": "No file exported.",
    "Rien à copier.": "Nothing to copy.",
    "Entrée introuvable.": "Entry not found.",
    "Lien du code source refusé.": "Source code link refused.",
    "Lien Discord refusé.": "Discord link refused.",
    "Copie impossible.": "Could not copy.",
    "Type de clé AES inconnu.": "Unknown AES key type.",
    "Vérification désactivée.": "Check turned off.",
    "JSON invalide.": "Invalid JSON.",
    "Réglages partagés illisibles : le fichier n'a pas été modifié.": (
        "The shared settings file cannot be read: it was left unchanged."
    ),
    # file dialogs (web_api.py)
    "Tous les fichiers (*.*)": "All files (*.*)",
    "Clés LocalCrypt (*.json)": "LocalCrypt keys (*.json)",
    "Images (*.png;*.jpg;*.jpeg;*.bmp)": "Images (*.png;*.jpg;*.jpeg;*.bmp)",
    "LocalCrypt chiffré (*.localcrypt.enc)": "LocalCrypt encrypted (*.localcrypt.enc)",
    "Clé AES LocalCrypt (*.localcrypt-aes.json)": "LocalCrypt AES key (*.localcrypt-aes.json)",
    "Clé LocalCrypt (*.localcrypt.json)": "LocalCrypt key (*.localcrypt.json)",
    "Kit ZIP (*.zip)": "ZIP kit (*.zip)",
    "Fichier à chiffrer": "File to encrypt",
    "Enregistrer le fichier chiffré": "Save the encrypted file",
    "Fichier chiffré": "Encrypted file",
    "Enregistrer le fichier déchiffré": "Save the decrypted file",
    "Charger une clé": "Load a key",
    "Importer un QR": "Import a QR code",
    "Exporter la clé en clair": "Export the key in plain text",
    "Enregistrer le QR": "Save the QR code",
    "Exporter le kit de partage": "Export the share kit",
    "Importer une clé dans le coffre": "Import a key into the vault",
}

# Messages that carry a value. The value (group 1, 2…) is kept as it is.
PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^KDF inconnu : (.*)$", re.S), "Unknown KDF: {0}"),
    (re.compile(r"^Paramètres KDF invalides \((.*)\)\.$", re.S), "Invalid KDF parameters ({0})."),
    (re.compile(r"^Jeton binaire invalide : (.*)$", re.S), "Invalid binary token: {0}"),
    (re.compile(r"^Chaque octet doit faire 8 bits \(reçu (.*)\): (.*)$", re.S), "Each byte must be 8 bits (got {0}): {1}"),
    (re.compile(r"^Type de clé inconnu : (.*)$", re.S), "Unknown key type: {0}"),
    (re.compile(r"^Type de clé non géré : (.*)$", re.S), "Unsupported key type: {0}"),
    (re.compile(r"^Impossible de lire (.*?): (.*)$", re.S), "Cannot read {0}: {1}"),
    (re.compile(r"^Caractère non supporté en Morse : (.*)$", re.S), "Character not supported in Morse: {0}"),
    (re.compile(r"^Code Morse inconnu : (.*)$", re.S), "Unknown Morse code: {0}"),
    (re.compile(r"^Caractere illegal dans le ciphertext : (.*)$", re.S), "Illegal character in the ciphertext: {0}"),
    (re.compile(r"^Aucune release GitHub accessible pour l’instant \(local (.*)\)\.$", re.S),
     "No GitHub release available yet (installed: {0})."),
    (re.compile(r"^Nouvelle version (.*) \(installée : (.*)\)$", re.S), "New version {0} (installed: {1})"),
    (re.compile(r"^À jour \((.*)\)$", re.S), "Up to date ({0})"),
    (re.compile(r"^Clé doit être un seul caractère : (.*)$", re.S), "A key must be a single character: {0}"),
    (re.compile(r"^Valeur vide pour (.*)$", re.S), "Empty value for {0}"),
    (re.compile(r"^Clé en double après normalisation : (.*)$", re.S), "Duplicate key after normalisation: {0}"),
    (re.compile(r"^Valeur non bijective \(collision\) : (.*)$", re.S), "Value used twice (collision): {0}"),
    (re.compile(r"^Caractère non mappé : (.*)$", re.S), "Character not in the table: {0}"),
    (re.compile(r"^Symbole inconnu à la position (.*)$", re.S), "Unknown symbol at position {0}"),
    (re.compile(r"^Mot de passe maître : minimum (.*) caractères\.$", re.S), "Master password: at least {0} characters."),
    (re.compile(r"^Passphrase : minimum (.*) caractères pour chiffrer\.$", re.S), "Passphrase: at least {0} characters to encrypt."),
    (re.compile(r"^Nouveau mot de passe : minimum (.*) caractères\.$", re.S), "New password: at least {0} characters."),
    (re.compile(r"^(.*) \(coffre\)$", re.S), "{0} (vault)"),
    (re.compile(r"^Entrée invalide : (.*)$", re.S), "Invalid entry: {0}"),
    (re.compile(r"^Ce n'est pas une clé (.*)\.$", re.S), "This is not a {0} key."),
    (re.compile(r"^Lien release refusé : (.*)$", re.S), "Release link refused: {0}"),
    (re.compile(r"^Erreur fichier : (.*)$", re.S), "File error: {0}"),
    (re.compile(r"^Erreur inattendue \((.*)\)\.$", re.S), "Unexpected error ({0})."),
    (re.compile(r"^Mode inconnu : (.*)$", re.S), "Unknown mode: {0}"),
    (re.compile(r"^Interface introuvable : (.*)$", re.S), "Interface not found: {0}"),
    # key labels from keys.describe_key()
    (re.compile(r"^(.*) · substitution \((\d+) symboles\)$", re.S), "{0} · substitution ({1} symbols)"),
    (re.compile(r"^sans-nom · (.*)$", re.S), "unnamed · {0}"),
]


def translate(text: str, lang: str) -> str:
    """The English version of a French message when lang is "en", else the text as it is."""
    if lang != "en" or not text:
        return text
    if text in EXACT:
        return EXACT[text]
    for pattern, template in PATTERNS:
        match = pattern.match(text)
        if match:
            return template.format(*(translate(g, lang) if g in EXACT else g for g in match.groups()))
    return text
