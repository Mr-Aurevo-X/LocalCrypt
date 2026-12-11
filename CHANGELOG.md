# Changelog

## 1.4.9

- In-app legal texts (licenses / notices, privacy policy) now describe LocalCrypt itself: Python + Tkinter,
  cryptography, qrcode, Pillow, pyzbar/ZBar, PyInstaller, and its only network access (optional update check).
  They are LocalCrypt-owned and no longer generic suite texts.
- `legal/ISOLATION.md` rewritten for LocalCrypt.
- Clean Windows build: fresh build venv with only the runtime requirements and a pinned PyInstaller.
- Release zip (source, for Linux and Windows) is back; it never contains the `keys/` folder.
- Installer kit 1.1.1: if LocalCrypt is still running and cannot be closed, setup stops with a message instead of leaving a half-updated install.

## 1.4.8

- Standard PolyForm Noncommercial 1.0.0 `LICENSE` plus `NOTICE`, `SECURITY.md`, English README.
- Fixed garbled accented characters in some French interface texts.
- Installer kit 1.1.0.

## 1.4.7

- First Windows installer (per-user, no admin rights) and single-file exe.
- The exe keeps `keys\` and `exports\` next to itself.
