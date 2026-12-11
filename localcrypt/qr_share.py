# Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

"""Génération / lecture QR locale pour clés localcrypt."""

from __future__ import annotations

import base64
import json
import zlib
from pathlib import Path
from typing import Any

import qrcode
from PIL import Image
from pyzbar.pyzbar import decode as zbar_decode

from localcrypt.keys import dumps_compact, parse_key_dict

MAX_QR_BYTES = 1800
GZ_PREFIX = "GZ1:"


class QrShareError(ValueError):
    pass


def _encode_payload(doc: dict[str, Any]) -> str:
    raw = dumps_compact(doc).encode("utf-8")
    compressed = GZ_PREFIX + base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    plain = raw.decode("utf-8")
    # Prefer smaller of compressed vs plain
    payload = compressed if len(compressed.encode("utf-8")) < len(raw) else plain
    if len(payload.encode("utf-8")) > MAX_QR_BYTES:
        raise QrShareError(
            "Clé trop volumineuse pour un QR fiable — utilisez l'export fichier."
        )
    return payload


def _decode_payload(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith(GZ_PREFIX):
        raw = zlib.decompress(base64.b64decode(text[len(GZ_PREFIX) :].encode("ascii")))
        data = json.loads(raw.decode("utf-8"))
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise QrShareError("Payload QR invalide.")
    return parse_key_dict(data)


def payload_to_qr_image(doc: dict[str, Any]) -> Image.Image:
    payload = _encode_payload(doc)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=6,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def save_qr_png(doc: dict[str, Any], path: Path) -> None:
    img = payload_to_qr_image(doc)
    img.save(path, format="PNG")


def image_to_key(path: Path) -> dict[str, Any]:
    img = Image.open(path)
    results = zbar_decode(img)
    if not results:
        raise QrShareError("Aucun QR code détecté dans l'image.")
    text = results[0].data.decode("utf-8")
    return _decode_payload(text)


def contains_raw_secret(doc: dict[str, Any]) -> bool:
    return doc.get("type") == "aes-gcm" and doc.get("kdf") == "raw"
