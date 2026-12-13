"""Tiny pure-Python PNG writer (no Pillow needed -> nothing to break).

Only supports 8-bit RGB, which is all the minimap needs.
"""

from __future__ import annotations

import struct
import zlib


def _chunk(kind: bytes, data: bytes) -> bytes:
    c = kind + data
    return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)


def write_png(path: str, width: int, height: int, pixels: bytes) -> None:
    """pixels: width*height*3 bytes, row-major RGB."""
    if width <= 0 or height <= 0:
        raise ValueError("bad PNG size")
    if len(pixels) != width * height * 3:
        raise ValueError("pixel buffer size mismatch")
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
