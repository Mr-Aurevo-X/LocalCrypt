@echo off
REM SPDX-License-Identifier: GPL-3.0-or-later
REM Copyright (C) 2026 Mr-Aurevo-X
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creation de l'environnement virtuel...
  python -m venv .venv
  if errorlevel 1 (
    echo Python introuvable. Installez Python 3.11+ depuis python.org
    pause
    exit /b 1
  )
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\pip.exe" install -r requirements.txt
)

REM An environment made before the web interface lacks pywebview: complete it.
".venv\Scripts\python.exe" -c "import webview" 2>nul || ".venv\Scripts\pip.exe" install -r requirements.txt

".venv\Scripts\python.exe" -m localcrypt
if errorlevel 1 pause
