#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -x .venv/bin/python ]]; then
  echo "CrÃ©ation de l'environnement virtuel..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
fi

# PrÃ©requis systÃ¨me : python3-tk, libzbar0 (Debian/Ubuntu)
exec .venv/bin/python -m greatuit
