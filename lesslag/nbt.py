"""Minimal, dependency-free NBT (Named Binary Tag) reader.

Supports every tag type (0-12), gzip / zlib / raw payloads, with hard
depth and size limits so a corrupt or hostile file can never hang or
crash the scanner -- it raises :class:`NBTError` and the caller skips
that one file/chunk and keeps going.  That is the "can't break" rule:
bad data is skipped, never fatal.

Representation (deliberately plain Python so reports stay simple):
  compound -> dict[str, value]
  list     -> list[value]
  string   -> str
  byte/short/int/long -> int
  float/double -> float
  byte array -> bytes
  int/long array -> list[int]
"""

from __future__ import annotations

import gzip
import struct
import zlib
from typing import Any

MAX_DEPTH = 128
MAX_PAYLOAD = 64 * 1024 * 1024  # 64 MiB per chunk/file is plenty


class NBTError(Exception):
    """Raised for any malformed NBT. Callers should skip, not crash."""


class _Reader:
    __slots__ = ("data", "pos", "end")

    def __init__(self, data: bytes, pos: int = 0):
        self.data = data
        self.pos = pos
        self.end = len(data)

    def need(self, n: int) -> None:
        if n < 0 or self.pos + n > self.end:
            raise NBTError("truncated NBT data")

    def u8(self) -> int:
        self.need(1)
        v = self.data[self.pos]
        self.pos += 1
        return v

    def i8(self) -> int:
        self.need(1)
        v = struct.unpack_from(">b", self.data, self.pos)[0]
        self.pos += 1
        return v

    def u16(self) -> int:
        self.need(2)
        v = struct.unpack_from(">H", self.data, self.pos)[0]
        self.pos += 2
        return v

    def i16(self) -> int:
        self.need(2)
        v = struct.unpack_from(">h", self.data, self.pos)[0]
        self.pos += 2
        return v

    def i32(self) -> int:
        self.need(4)
        v = struct.unpack_from(">i", self.data, self.pos)[0]
        self.pos += 4
        return v

    def i64(self) -> int:
        self.need(8)
        v = struct.unpack_from(">q", self.data, self.pos)[0]
        self.pos += 8
        return v

    def f32(self) -> float:
        self.need(4)
        v = struct.unpack_from(">f", self.data, self.pos)[0]
        self.pos += 4
        return v

    def f64(self) -> float:
        self.need(8)
        v = struct.unpack_from(">d", self.data, self.pos)[0]
        self.pos += 8
        return v

    def bytes(self, n: int) -> bytes:
        self.need(n)
        v = self.data[self.pos:self.pos + n]
        self.pos += n
        return v

    def string(self) -> str:
        n = self.u16()
        raw = self.bytes(n)
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("utf-8", errors="replace")


def _read_payload(r: _Reader, tag: int, depth: int) -> Any:
    if depth > MAX_DEPTH:
        raise NBTError("NBT nesting too deep")
    if tag == 1:
        return r.i8()
    if tag == 2:
        return r.i16()
    if tag == 3:
        return r.i32()
    if tag == 4:
        return r.i64()
    if tag == 5:
        return r.f32()
    if tag == 6:
        return r.f64()
    if tag == 7:
        n = r.i32()
        if n < 0 or n > MAX_PAYLOAD:
            raise NBTError("bad byte-array length")
        return r.bytes(n)
    if tag == 8:
        return r.string()
    if tag == 9:
        elem = r.u8()
        n = r.i32()
        if n < 0 or n > 1_000_000:
            raise NBTError("bad list length")
        if elem == 0:
            if n != 0:
                raise NBTError("list of TAG_End with length")
            return []
        return [_read_payload(r, elem, depth + 1) for _ in range(n)]
    if tag == 10:
        out: dict[str, Any] = {}
        while True:
            t = r.u8()
            if t == 0:
                break
            if t > 12:
                raise NBTError(f"unknown tag id {t}")
            name = r.string()
            out[name] = _read_payload(r, t, depth + 1)
        return out
    if tag == 11:
        n = r.i32()
        if n < 0 or n > 4_000_000:
            raise NBTError("bad int-array length")
        return [r.i32() for _ in range(n)]
    if tag == 12:
        n = r.i32()
        if n < 0 or n > 4_000_000:
            raise NBTError("bad long-array length")
        return [r.i64() for _ in range(n)]
    raise NBTError(f"unknown tag id {tag}")


def decompress_maybe(data: bytes) -> bytes:
    """Return decompressed bytes for gzip/zlib/raw payloads."""
    if len(data) > MAX_PAYLOAD * 2:
        raise NBTError("payload too large")
    if len(data) >= 2 and data[0] == 0x1F and data[1] == 0x8B:
        try:
            return gzip.decompress(data)
        except Exception as exc:  # corrupt gzip -> skip, don't crash
            raise NBTError(f"gzip failed: {exc}") from exc
    if len(data) >= 2 and (data[0] & 0x0F) == 8 and ((data[0] << 8) + data[1]) % 31 == 0:
        try:
            return zlib.decompress(data)
        except Exception:
            pass  # fall through: maybe raw NBT that happens to look zlib-ish
    return data


def loads_nbt(data: bytes) -> dict[str, Any]:
    """Parse a full NBT document (with or without compression).

    Returns the root compound as a dict. Raises NBTError on bad data.
    """
    if not data:
        raise NBTError("empty data")
    raw = decompress_maybe(data)
    if len(raw) > MAX_PAYLOAD:
        raise NBTError("decompressed payload too large")
    r = _Reader(raw)
    tag = r.u8()
    if tag != 10:
        raise NBTError(f"root tag must be compound, got {tag}")
    _name = r.string()
    value = _read_payload(r, 10, 0)
    if not isinstance(value, dict):
        raise NBTError("root is not a compound")
    return value


def load_nbt_file(path: str) -> dict[str, Any]:
    with open(path, "rb") as fh:
        data = fh.read(MAX_PAYLOAD * 2 + 1)
    if len(data) > MAX_PAYLOAD * 2:
        raise NBTError("file too large")
    return loads_nbt(data)


# --- Minimal writer (only used by tests / demo world builder) ---------------

def _write_payload(out: bytearray, tag: int, value: Any) -> None:
    if tag == 1:
        out += struct.pack(">b", int(value))
    elif tag == 2:
        out += struct.pack(">h", int(value))
    elif tag == 3:
        out += struct.pack(">i", int(value))
    elif tag == 4:
        out += struct.pack(">q", int(value))
    elif tag == 5:
        out += struct.pack(">f", float(value))
    elif tag == 6:
        out += struct.pack(">d", float(value))
    elif tag == 7:
        b = bytes(value)
        out += struct.pack(">i", len(b)) + b
    elif tag == 8:
        b = str(value).encode("utf-8")
        out += struct.pack(">H", len(b)) + b
    elif tag == 9:
        elem, items = value  # (elem_tag, list)
        out.append(elem)
        out += struct.pack(">i", len(items))
        for item in items:
            _write_payload(out, elem, item)
    elif tag == 10:
        for k, v in value.items():
            t, payload = _infer(v)
            out.append(t)
            kb = str(k).encode("utf-8")
            out += struct.pack(">H", len(kb)) + kb
            _write_payload(out, t, payload)
        out.append(0)
    elif tag == 11:
        out += struct.pack(">i", len(value))
        for v in value:
            out += struct.pack(">i", int(v))
    elif tag == 12:
        out += struct.pack(">i", len(value))
        for v in value:
            out += struct.pack(">q", int(v))
    else:  # pragma: no cover
        raise NBTError(f"cannot write tag {tag}")


def _infer(value: Any) -> tuple[int, Any]:
    """Infer a tag for the writer. Lists need explicit (tag, items) tuples
    when the element type is ambiguous; empty lists default to compound.
    Use ("__longarray__", [...]) / ("__intarray__", [...]) for arrays."""
    if isinstance(value, tuple) and len(value) == 2 and value[0] in ("__longarray__", "__intarray__"):
        return (12 if value[0] == "__longarray__" else 11), list(value[1])
    if isinstance(value, bool):
        return 1, int(value)
    if isinstance(value, int):
        if -2147483648 <= value <= 2147483647:
            return 3, value
        return 4, value
    if isinstance(value, float):
        return 6, value
    if isinstance(value, str):
        return 8, value
    if isinstance(value, (bytes, bytearray)):
        return 7, bytes(value)
    if isinstance(value, dict):
        return 10, value
    if isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], int):
        return 9, value
    if isinstance(value, list):
        if not value:
            return 9, (10, [])
        first = value[0]
        if isinstance(first, dict):
            return 9, (10, value)
        if isinstance(first, str):
            return 9, (8, value)
        if isinstance(first, float):
            return 9, (6, value)
        if isinstance(first, int) and any(
            not (-2147483648 <= v <= 2147483647) for v in value if isinstance(v, int)
        ):
            return 12, value
        return 9, (3, value)
    raise NBTError(f"cannot infer NBT tag for {type(value)!r}")


def dumps_nbt(root: dict[str, Any]) -> bytes:
    out = bytearray()
    out.append(10)
    out += struct.pack(">H", 0)
    _write_payload(out, 10, root)
    return bytes(out)
