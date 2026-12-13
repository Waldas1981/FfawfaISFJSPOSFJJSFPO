"""Chunk decoding: palettes -> block counts, signs, block entities.

Supports modern (1.18+, ``sections`` + ``block_states`` palette) and
1.13-1.17 (``Level/Sections`` + ``BlockStates``) layouts.  Pre-1.13
numeric ``Blocks`` arrays are counted for the blocks we know; unknown
ids are ignored.  Every helper is defensive: weird NBT shapes yield
empty results for that section, never an exception.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Optional

# Pre-1.13 numeric ids for scoring-relevant blocks (partial map is fine:
# unknown blocks simply do not score).
LEGACY_IDS = {
    1: "stone", 3: "dirt", 5: "oak_planks", 12: "sand", 13: "gravel",
    17: "oak_log", 20: "glass", 22: "lapis_block", 24: "sandstone",
    35: "white_wool", 41: "gold_block", 42: "iron_block", 43: "stone_slab",
    44: "stone_slab", 45: "bricks", 46: "tnt", 49: "obsidian",
    50: "torch", 53: "oak_stairs", 54: "chest", 55: "redstone_wire",
    56: "diamond_ore", 57: "diamond_block", 58: "crafting_table",
    59: "wheat", 60: "farmland", 61: "furnace", 63: "oak_sign",
    64: "oak_door", 65: "ladder", 66: "rail", 67: "cobblestone_stairs",
    68: "oak_wall_sign", 69: "lever", 70: "stone_pressure_plate",
    71: "iron_door", 72: "redstone_ore", 73: "redstone_ore",
    76: "redstone_torch", 77: "stone_button", 78: "snow", 79: "snow_block",
    80: "cactus", 81: "clay", 82: "sugar_cane", 83: "jukebox",
    84: "oak_fence", 85: "oak_fence", 86: "pumpkin", 87: "netherrack",
    88: "soul_sand", 89: "glowstone", 90: "nether_portal", 91: "jack_o_lantern",
    92: "cake", 93: "unpowered_repeater", 94: "powered_repeater",
    95: "white_stained_glass", 96: "oak_trapdoor", 98: "stone_bricks",
    99: "brown_mushroom_block", 100: "red_mushroom_block", 101: "iron_bars",
    102: "glass_pane", 103: "melon", 104: "pumpkin_stem", 105: "melon_stem",
    106: "vine", 107: "oak_fence", 108: "brick_stairs", 109: "nether_brick_stairs",
    110: "nether_bricks", 111: "lily_pad", 112: "nether_brick_fence",
    113: "nether_brick_fence", 114: "nether_brick_stairs", 115: "enchanting_table",
    116: "enchanting_table", 117: "lit_pumpkin", 118: "cake", 119: "end_portal_frame",
    120: "end_stone", 121: "end_stone", 122: "dragon_egg", 123: "redstone_lamp",
    124: "lit_redstone_lamp", 125: "double_stone_slab", 126: "double_stone_slab",
    127: "cocoa", 128: "sandstone_stairs", 129: "emerald_ore", 130: "ender_chest",
    131: "tripwire_hook", 132: "tripwire", 133: "emerald_block", 134: "spruce_stairs",
    135: "birch_stairs", 136: "jungle_stairs", 137: "command_block",
    138: "beacon", 139: "cobblestone_wall", 140: "flower_pot", 141: "carrots",
    142: "potatoes", 143: "oak_button", 144: "skull", 145: "anvil", 146: "trapped_chest",
    147: "light_weighted_pressure_plate", 148: "heavy_weighted_pressure_plate",
    149: "unpowered_comparator", 150: "powered_comparator", 151: "daylight_detector",
    152: "redstone_block", 153: "quartz_ore", 154: "hopper", 155: "quartz_block",
    156: "quartz_stairs", 157: "activator_rail", 158: "dispenser", 159: "dropper",
    160: "white_stained_glass_pane", 161: "leaves", 162: "leaves", 163: "acacia_stairs",
    164: "dark_oak_stairs", 165: "slime_block", 166: "barrier", 167: "iron_trapdoor",
    168: "prismarine", 169: "sea_lantern", 170: "hay_block", 171: "white_carpet",
    172: "hardened_clay", 173: "coal_block", 174: "packed_ice", 175: "banner",
    176: "inverted_daylight_detector", 177: "red_sandstone_stairs",
    178: "double_stone_slab", 179: "red_sandstone", 180: "red_sandstone",
    181: "double_red_sandstone_slab", 182: "spruce_fence_gate", 183: "birch_fence_gate",
    184: "jungle_fence_gate", 185: "dark_oak_fence_gate", 186: "acacia_fence_gate",
    187: "spruce_fence", 188: "birch_fence", 189: "jungle_fence", 190: "acacia_fence",
    191: "dark_oak_fence", 192: "end_rod", 193: "chorus_plant", 194: "chorus_flower",
    195: "purpur_block", 196: "purpur_pillar", 197: "purpur_slab", 198: "purpur_stairs",
    199: "end_bricks", 200: "end_bricks", 201: "end_bricks", 202: "end_bricks",
    203: "end_bricks", 204: "end_bricks", 205: "end_bricks", 206: "end_bricks",
    207: "end_bricks", 208: "end_bricks", 209: "end_bricks", 210: "end_bricks",
    211: "end_bricks", 212: "end_bricks", 213: "end_bricks", 214: "end_bricks",
    215: "end_bricks", 216: "end_bricks", 217: "end_bricks", 218: "end_bricks",
    219: "end_bricks", 220: "end_bricks", 221: "end_bricks", 222: "end_bricks",
    223: "end_bricks", 224: "end_bricks", 225: "end_bricks", 226: "end_bricks",
    227: "end_bricks", 228: "end_bricks", 229: "end_bricks", 230: "end_bricks",
    231: "end_bricks", 232: "end_bricks", 233: "end_bricks", 234: "end_bricks",
    235: "end_bricks", 236: "end_bricks", 237: "end_bricks", 238: "end_bricks",
    239: "end_bricks", 240: "end_bricks", 241: "end_bricks", 242: "end_bricks",
    243: "end_bricks", 244: "end_bricks", 245: "end_bricks", 246: "end_bricks",
    247: "end_bricks", 248: "end_bricks", 249: "end_bricks", 250: "end_bricks",
    251: "end_bricks", 252: "end_bricks", 253: "end_bricks", 254: "end_bricks",
    255: "end_bricks",
}


def _short_name(name: Any) -> str:
    if not isinstance(name, str):
        return ""
    if name.startswith("minecraft:"):
        return name[len("minecraft:"):]
    return name


def _palette_names(palette: Any) -> list[str]:
    names: list[str] = []
    if not isinstance(palette, list):
        return names
    for entry in palette:
        if isinstance(entry, dict):
            names.append(_short_name(entry.get("Name", "")))
        elif isinstance(entry, int):
            names.append(LEGACY_IDS.get(entry, f"legacy_{entry}"))
        elif isinstance(entry, str):
            names.append(_short_name(entry))
        else:
            names.append("")
    return names


def _decode_packed(data: Any, palette_len: int, expected: int = 4096) -> list[int]:
    """Decode a LongArray of packed palette indices. Defensive: any
    malformed input yields a best-effort list, never an exception."""
    if palette_len <= 1:
        return [0] * expected
    if not isinstance(data, list) or not data:
        return []
    bits = max(4, math.ceil(math.log2(palette_len)))
    mask = (1 << bits) - 1
    per_long = 64 // bits
    out: list[int] = []
    for word in data:
        if not isinstance(word, int):
            continue
        # Java longs are signed; mask to unsigned 64-bit.
        u = word & 0xFFFFFFFFFFFFFFFF
        for i in range(per_long):
            out.append((u >> (i * bits)) & mask)
            if len(out) >= expected:
                return out
    return out[:expected]


@dataclass
class SignInfo:
    x: int
    y: int
    z: int
    text: str
    kind: str = "sign"


@dataclass
class BlockEntityInfo:
    id: str
    x: int
    y: int
    z: int


@dataclass
class ChunkInfo:
    chunk_x: int
    chunk_z: int
    dimension: str = "overworld"
    data_version: int = 0
    status: str = ""
    block_counts: Counter = field(default_factory=Counter)
    palette_names: set = field(default_factory=set)
    signs: list = field(default_factory=list)
    block_entities: list = field(default_factory=list)
    entities: list = field(default_factory=list)
    section_ys: list = field(default_factory=list)
    # Highest non-air block y seen (for "cleared shaft" hints), -999 if none.
    surface_y: int = -999


def _sign_text(be: dict) -> str:
    parts: list[str] = []
    # Modern (1.20+): front_text.messages / back_text.messages
    for side in ("front_text", "back_text"):
        side_data = be.get(side)
        if isinstance(side_data, dict):
            msgs = side_data.get("messages")
            if isinstance(msgs, list):
                for m in msgs:
                    if isinstance(m, str) and m.strip():
                        parts.append(m.strip().strip('"'))
    # Legacy: Text1..Text4 / Lines
    for key in ("Text1", "Text2", "Text3", "Text4"):
        v = be.get(key)
        if isinstance(v, str) and v.strip():
            parts.append(v.strip())
    lines = be.get("Lines")
    if isinstance(lines, list):
        for m in lines:
            if isinstance(m, str) and m.strip():
                parts.append(m.strip())
    return " | ".join(parts)[:200]


def _extract_block_entities(level: dict, info: ChunkInfo) -> None:
    raw = None
    for key in ("block_entities", "BlockEntities", "TileEntities", "tile_entities"):
        if isinstance(level.get(key), list):
            raw = level[key]
            break
    if not raw:
        return
    for be in raw:
        if not isinstance(be, dict):
            continue
        be_id = _short_name(be.get("id", "")).lower()
        try:
            x = int(be.get("x", 0)); y = int(be.get("y", 0)); z = int(be.get("z", 0))
        except (TypeError, ValueError):
            continue
        info.block_entities.append(BlockEntityInfo(be_id, x, y, z))
        if "sign" in be_id:
            info.signs.append(SignInfo(x, y, z, _sign_text(be), be_id))


def _extract_entities(level: dict, info: ChunkInfo) -> None:
    raw = None
    for key in ("entities", "Entities"):
        if isinstance(level.get(key), list):
            raw = level[key]
            break
    if not raw:
        return
    for ent in raw:
        if not isinstance(ent, dict):
            continue
        ent_id = _short_name(ent.get("id", ""))
        pos = ent.get("Pos")
        px = py = pz = 0.0
        if isinstance(pos, list) and len(pos) >= 3:
            try:
                px, py, pz = float(pos[0]), float(pos[1]), float(pos[2])
            except (TypeError, ValueError):
                pass
        info.entities.append({"id": ent_id, "x": px, "y": py, "z": pz})


def _process_section(section: Any, info: ChunkInfo, fast: bool) -> None:
    if not isinstance(section, dict):
        return
    try:
        sy = int(section.get("Y", section.get("y", 0)))
    except (TypeError, ValueError):
        return
    info.section_ys.append(sy)
    base_y = sy * 16

    block_states = section.get("block_states") or section.get("BlockStates")
    if isinstance(block_states, dict):
        palette = _palette_names(block_states.get("palette", block_states.get("Palette", [])))
        for n in palette:
            if n:
                info.palette_names.add(n)
        if fast:
            # Palette presence only: count each palette entry once.
            # Much faster on huge worlds; scoring caps make this safe.
            for n in palette:
                if n and n != "air" and n != "cave_air" and n != "void_air":
                    info.block_counts[n] += 1
            return
        indices = _decode_packed(block_states.get("data", block_states.get("Data", [])),
                                 len(palette))
        for idx in indices:
            if 0 <= idx < len(palette):
                name = palette[idx]
                if name and name not in ("air", "cave_air", "void_air"):
                    info.block_counts[name] += 1
                    if base_y + 15 > info.surface_y:
                        info.surface_y = base_y + 15
        return

    # Pre-1.13 numeric Blocks array (4096 bytes, index = y*256 + z*16 + x).
    blocks = section.get("Blocks")
    if isinstance(blocks, (bytes, bytearray)) and blocks:
        for b in blocks:
            name = LEGACY_IDS.get(int(b))
            if name and name not in ("stone", "dirt", "sand", "gravel"):
                info.block_counts[name] += 1
                info.palette_names.add(name)
        return


def extract_chunk_info(nbt: Any, chunk_x: int, chunk_z: int,
                       dimension: str = "overworld", fast: bool = False) -> ChunkInfo:
    info = ChunkInfo(chunk_x=chunk_x, chunk_z=chunk_z, dimension=dimension)
    if not isinstance(nbt, dict):
        return info
    try:
        info.data_version = int(nbt.get("DataVersion", 0) or 0)
    except (TypeError, ValueError):
        info.data_version = 0
    if isinstance(nbt.get("Status"), str):
        info.status = nbt["Status"]

    level = nbt.get("Level") if isinstance(nbt.get("Level"), dict) else nbt
    # Coordinates: trust the region slot over possibly-stale NBT values,
    # but keep NBT values when they look sane (helps hand-made fixtures).
    try:
        info.chunk_x = int(level.get("xPos", nbt.get("xPos", chunk_x)))
        info.chunk_z = int(level.get("zPos", nbt.get("zPos", chunk_z)))
    except (TypeError, ValueError):
        info.chunk_x, info.chunk_z = chunk_x, chunk_z

    sections = level.get("sections") or level.get("Sections") or []
    if isinstance(sections, list):
        for section in sections:
            _process_section(section, info, fast)

    _extract_block_entities(level, info)
    _extract_entities(level, info)
    return info
