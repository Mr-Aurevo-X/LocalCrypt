:: Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
:: SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
:: Author: Mr-Aurevo-X

@echo off
REM LocalCrypt Windows build (PyInstaller onefile) -> dist\LocalCrypt.exe
REM Clean build: a fresh .venv-build with only requirements-build.txt (runtime pins + PyInstaller),
REM never the dev .venv nor the global Python. PyInstaller cache stays in build\ (gitignored).
REM keys/ (user keys), exports/ and tests/ are never bundled: see LocalCrypt.spec.
cd /d "%~dp0"
set "PYINSTALLER_CONFIG_DIR=%~dp0build\pyinstaller-config"
if exist ".venv-build" rmdir /s /q ".venv-build"
python -m venv .venv-build || exit /b 1
".venv-build\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements-build.txt || exit /b 1
".venv-build\Scripts\python.exe" -m PyInstaller --noconfirm --clean LocalCrypt.spec || exit /b 1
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
