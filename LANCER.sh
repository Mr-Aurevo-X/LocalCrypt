#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
set -euo pipefail
cd "$(dirname "$0")"

# Prérequis système (Debian/Ubuntu) : python3-venv python3-gi gir1.2-webkit2-4.1 libzbar0,
# et xclip (X11) ou wl-clipboard (Wayland) pour le presse-papiers.
# Le venv voit les paquets système pour utiliser PyGObject et WebKitGTK (interface web).
if [[ ! -x .venv/bin/python ]]; then
  echo "Création de l'environnement virtuel..."
  python3 -m venv --system-site-packages .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
fi

# Un environnement créé avant l'interface web n'a pas pywebview : on le complète.
.venv/bin/python -c "import webview" 2>/dev/null || .venv/bin/pip install -r requirements.txt

exec .venv/bin/python -m localcrypt
