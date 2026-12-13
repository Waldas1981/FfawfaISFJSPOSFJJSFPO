"""Build a tiny synthetic world so LessLag can be tried without Minecraft.

Creates: region/r.0.0.mca with 4 chunks (base / empty / stash / bedrock-
hidden), playerdata for one player, level.dat with a spawn.  Uses the
same NBT writer the tests use, so the demo also exercises the reader.
"""

from __future__ import annotations

import gzip
import os
import struct
import zlib

from .nbt import dumps_nbt

SECTOR = 4096


def _pack_palette(names: list[str], counts: list[int]) -> dict:
    """Build a block_states palette + packed data for one section."""
    palette = [{"Name": f"minecraft:{n}"} for n in names]
    import math
    bits = max(4, math.ceil(math.log2(len(names)))) if len(names) > 1 else 0
    if bits == 0:
        return {"palette": palette}
    per_long = 64 // bits
    indices: list[int] = []
    for idx, c in enumerate(counts):
        indices.extend([idx] * c)
    indices = indices[:4096]
    while len(indices) < 4096:
        indices.append(0)
    longs = []
    mask = (1 << bits) - 1
    for i in range(0, 4096, per_long):
        word = 0
        for j, idx in enumerate(indices[i:i + per_long]):
            word |= (idx & mask) << (j * bits)
        # to signed 64-bit like Java
        if word >= (1 << 63):
            word -= (1 << 64)
        longs.append(word)
    return {"palette": palette, "data": longs}


def _section(y: int, names: list[str], counts: list[int]) -> dict:
    return {"Y": y, "block_states": _pack_palette(names, counts)}


def _chunk(cx: int, cz: int, sections: list, block_entities: list) -> dict:
    return {
        "DataVersion": 3465, "xPos": cx, "zPos": cz, "Status": "full",
        "sections": sections,
        "block_entities": block_entities,
        "entities": [],
    }


def _sign(x: int, y: int, z: int, text: str) -> dict:
    return {"id": "minecraft:oak_sign", "x": x, "y": y, "z": z,
            "front_text": {"messages": [text, "", "", ""]}}


def _chest(x: int, y: int, z: int) -> dict:
    return {"id": "minecraft:chest", "x": x, "y": y, "z": z}


def _write_region(path: str, chunks: dict[tuple[int, int], dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    header = bytearray(8192)
    body = bytearray()
    offset_sector = 2
    for (lx, lz), nbt in chunks.items():
        slot = (lx % 32) + 32 * (lz % 32)
        raw = dumps_nbt(nbt)
        comp = zlib.compress(raw)
        record = struct.pack(">i", len(comp) + 1) + bytes([2]) + comp
        sectors = (len(record) + SECTOR - 1) // SECTOR
        struct.pack_into(">I", header, slot * 4, (offset_sector << 8) | sectors)
        body += record
        body += b"\x00" * (sectors * SECTOR - len(record))
        offset_sector += sectors
    with open(path, "wb") as fh:
        fh.write(bytes(header) + bytes(body))


def build_demo_world(world: str) -> str:
    os.makedirs(os.path.join(world, "region"), exist_ok=True)
    os.makedirs(os.path.join(world, "playerdata"), exist_ok=True)

    base = _chunk(0, 0,
                  [_section(4, ["stone", "chest", "furnace", "wheat", "farmland",
                                 "oak_planks", "torch", "diamond_ore"],
                            [4000, 4, 2, 30, 30, 20, 10, 3])],
                  [_sign(8, 66, 8, "BASE DO NOT TOUCH"), _chest(9, 65, 8),
                   _chest(10, 65, 8)])
    empty = _chunk(1, 0, [_section(4, ["stone", "dirt"], [4000, 96])], [])
    stash = _chunk(2, 0,
                   [_section(4, ["stone", "chest"], [4090, 6])],
                   [_chest(40, 65, 8), _chest(41, 65, 8), _chest(42, 65, 8)])
    hidden = _chunk(3, 0,
                    [_section(-4, ["deepslate", "chest", "furnace"],
                              [4090, 4, 2])],
                    [_chest(56, -50, 8), _sign(57, -50, 8, "secret")])

    _write_region(os.path.join(world, "region", "r.0.0.mca"),
                  {(0, 0): base, (1, 0): empty, (2, 0): stash, (3, 0): hidden})

    player = {"Pos": [100.5, 64.0, 200.5], "Health": 20.0,
              "Dimension": "minecraft:overworld"}
    with gzip.open(os.path.join(world, "playerdata",
                                "12345678-1234-1234-1234-123456789abc.dat"), "wb") as fh:
        fh.write(dumps_nbt(player))
    with open(os.path.join(world, "usercache.json"), "w", encoding="utf-8") as fh:
        fh.write('[{"uuid":"12345678-1234-1234-1234-123456789abc","name":"DemoPlayer"}]')
    level = {"Data": {"SpawnX": 0, "SpawnY": 64, "SpawnZ": 0, "LevelName": "LessLag Demo"}}
    with gzip.open(os.path.join(world, "level.dat"), "wb") as fh:
        fh.write(dumps_nbt(level))
    return world
