# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""Build localcrypt.ico (exe, installer, shortcuts, uninstaller) from the padlock of
ui/assets/app-icon.svg, drawn with Pillow at every size so small sizes stay sharp.

Run: .venv-build\\Scripts\\python.exe scripts\\make-icon.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "localcrypt.ico"
SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
SUPERSAMPLE = 8

# Same shapes and colours as ui/assets/app-icon.svg (viewBox 0 0 64 64).
BACKGROUND = "#0b0b0d"
SHACKLE = "#eef2f8"
BODY = "#e03545"


def draw(size: int) -> Image.Image:
    s = size * SUPERSAMPLE / 64
    big = round(64 * s)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def box(x0: float, y0: float, x1: float, y1: float) -> list[float]:
        return [x0 * s, y0 * s, x1 * s, y1 * s]

    d.rounded_rectangle(box(0, 0, 64, 64), radius=14 * s, fill=BACKGROUND)
    # Shackle: stroke 5 centred on a radius-11 arc around (32, 23), then down to y=29.
    stroke = 5
    d.arc(box(32 - 11 - stroke / 2, 23 - 11 - stroke / 2, 32 + 11 + stroke / 2, 23 + 11 + stroke / 2),
          start=180, end=360, fill=SHACKLE, width=round(stroke * s))
    for x in (21, 43):
        d.rectangle(box(x - stroke / 2, 23, x + stroke / 2, 29), fill=SHACKLE)
    d.rounded_rectangle(box(14, 28, 50, 54), radius=6 * s, fill=BODY)
    d.ellipse(box(28, 35, 36, 43), fill=BACKGROUND)
    d.rounded_rectangle(box(30.25, 40, 33.75, 48), radius=1.5 * s, fill=BACKGROUND)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    images = [draw(n) for n in SIZES]
    largest = images[-1]
    largest.save(OUT, format="ICO", sizes=[(n, n) for n in SIZES], append_images=images[:-1])
    print(f"{OUT}: {', '.join(str(n) for n in SIZES)}")


if __name__ == "__main__":
    main()
