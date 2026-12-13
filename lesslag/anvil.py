"""Anvil (.mca) region file reader. Streaming + fault-tolerant.

Layout (Minecraft Wiki, Region file format):
  - 8 KiB header: 1024 big-endian location ints, then 1024 timestamps.
  - Each chunk: 4-byte length, 1-byte compression, then compressed NBT.
  - Sectors are 4096 bytes. Slot index = (x % 32) + 32 * (z % 32).

A corrupt chunk yields an error string for that slot only; every other
chunk still scans.  Nothing here raises on bad chunk data.
"""

from __future__ import annotations

import gzip
import os
import re
import struct
import zlib
from typing import Iterator, Optional

from .nbt import NBTError, loads_nbt

SECTOR = 4096
HEADER_SIZE = 8192
SLOTS = 1024

_REGION_RE = re.compile(r"^r\.(-?\d+)\.(-?\d+)\.mca$", re.IGNORECASE)


def parse_region_coords(filename: str) -> Optional[tuple[int, int]]:
    m = _REGION_RE.match(os.path.basename(filename))
    if not m:
        return None
    try:
        return int(m.group(1)), int(m.group(2))
    except ValueError:
        return None


def slot_index(local_x: int, local_z: int) -> int:
    return (local_x % 32) + 32 * (local_z % 32)


class RegionFile:
    def __init__(self, path: str, dimension: str = "overworld"):
        self.path = path
        self.dimension = dimension
        coords = parse_region_coords(path)
        self.rx, self.rz = coords if coords else (0, 0)
        self.locations: list[tuple[int, int]] = [(0, 0)] * SLOTS
        self.timestamps: list[int] = [0] * SLOTS
        self.header_ok = False
        self.error: Optional[str] = None
        self._load_header()

    def _load_header(self) -> None:
        try:
            size = os.path.getsize(self.path)
            if size < HEADER_SIZE:
                self.error = "file smaller than 8 KiB header"
                return
            with open(self.path, "rb") as fh:
                header = fh.read(HEADER_SIZE)
            if len(header) < HEADER_SIZE:
                self.error = "truncated header"
                return
            locs = struct.unpack(">1024I", header[:4096])
            self.locations = [((v >> 8) & 0xFFFFFF, v & 0xFF) for v in locs]
            self.timestamps = list(struct.unpack(">1024I", header[4096:8192]))
            self.header_ok = True
        except OSError as exc:
            self.error = str(exc)

    def present_slots(self) -> list[int]:
        return [i for i, (off, n) in enumerate(self.locations) if off and n]

    def chunk_coords_for_slot(self, slot: int) -> tuple[int, int]:
        lx, lz = slot % 32, slot // 32
        return self.rx * 32 + lx, self.rz * 32 + lz

    def read_chunk_nbt(self, slot: int) -> tuple[Optional[dict], Optional[str]]:
        """Return (nbt, None) or (None, error). Never raises."""
        if not self.header_ok:
            return None, self.error or "bad header"
        off, nsec = self.locations[slot]
        if not off or not nsec:
            return None, "empty slot"
        try:
            with open(self.path, "rb") as fh:
                fh.seek(off * SECTOR)
                head = fh.read(5)
                if len(head) < 5:
                    return None, "truncated chunk header"
                (length,) = struct.unpack(">i", head[:4])
                comp = head[4]
                if length <= 0 or length > 32 * 1024 * 1024:
                    return None, f"bad chunk length {length}"
                payload = fh.read(length - 1)
                if len(payload) < length - 1:
                    return None, "truncated chunk data"
            if comp == 1:
                raw = gzip.decompress(payload)
            elif comp == 2:
                raw = zlib.decompress(payload)
            elif comp == 3:
                raw = payload
            else:
                return None, f"unknown compression {comp}"
            return loads_nbt(raw), None
        except (OSError, zlib.error, EOFError, NBTError, struct.error) as exc:
            return None, str(exc)[:200]
        except Exception as exc:  # absolute last resort: skip chunk
            return None, f"unexpected: {exc}"[:200]

    def iter_chunks(self) -> Iterator[tuple[int, int, int, int, Optional[dict], Optional[str]]]:
        """Yield (local_x, local_z, chunk_x, chunk_z, nbt, error)."""
        for slot in self.present_slots():
            lx, lz = slot % 32, slot // 32
            cx, cz = self.chunk_coords_for_slot(slot)
            nbt, err = self.read_chunk_nbt(slot)
            yield lx, lz, cx, cz, nbt, err


def discover_regions(world_path: str) -> list[RegionFile]:
    """Find every .mca under a world folder, tagged by dimension.

    Handles: <world>/region, <world>/DIM-1/region, <world>/DIM1/region,
    plus nested layouts. Missing folders are fine (returns []).
    """
    found: list[RegionFile] = []
    if not world_path or not os.path.isdir(world_path):
        return found
    for root, _dirs, files in os.walk(world_path):
        # Skip obvious non-world noise quickly.
        if "region" not in root.replace("\\", "/").split("/"):
            # Still allow files directly named r.*.mca anywhere.
            pass
        for name in files:
            if not name.lower().endswith(".mca"):
                continue
            if parse_region_coords(name) is None:
                continue
            full = os.path.join(root, name)
            parts = full.replace("\\", "/").split("/")
            if "DIM-1" in parts:
                dim = "nether"
            elif "DIM1" in parts:
                dim = "end"
            else:
                dim = "overworld"
            found.append(RegionFile(full, dimension=dim))
    found.sort(key=lambda r: (r.dimension, r.rx, r.rz, r.path))
    return found
