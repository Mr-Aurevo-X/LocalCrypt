:: Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
:: SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
:: Author: Mr-Aurevo-X

@echo off
REM LocalCrypt Windows build (PyInstaller onefile) -> dist\LocalCrypt.exe
REM Uses the project .venv (pinned requirements.txt), never the global Python.
REM keys/ (user keys) and tests/ are never bundled: see LocalCrypt.spec.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv || exit /b 1
)
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt pyinstaller || exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean LocalCrypt.spec || exit /b 1
if exist "dist\LocalCrypt.exe" (
  echo OK: dist\LocalCrypt.exe
) else (
  echo Build failed.
  exit /b 1
)
REM Optional: "Build.cmd setup" also builds dist\LocalCrypt-Setup-<version>.exe (Inno Setup 6, DevTreeTemplates/installer)
if /i "%~1"=="setup" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\Build-Installer.ps1"
  if errorlevel 1 exit /b 1
)
