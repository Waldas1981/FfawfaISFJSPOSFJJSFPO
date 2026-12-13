"""Offline "player ESP": read player positions from world files.

This is the offline equivalent of player ESP -- it uses
``playerdata/*.dat`` (last known position), ``usercache.json``
(UUID -> name) and ``level.dat`` (spawn).  It never talks to a server.
"""

from __future__ import annotations

import json
import os
from typing import Any

from .nbt import load_nbt_file


def _load_usercache(world_path: str) -> dict[str, str]:
    path = os.path.join(world_path, "usercache.json")
    out: dict[str, str] = {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list):
            for entry in data:
                if isinstance(entry, dict) and entry.get("uuid") and entry.get("name"):
                    out[str(entry["uuid"]).lower()] = str(entry["name"])
    except (OSError, ValueError):
        pass
    return out


def find_players(world_path: str) -> list[dict[str, Any]]:
    players: list[dict[str, Any]] = []
    if not world_path or not os.path.isdir(world_path):
        return players
    cache = _load_usercache(world_path)
    pdir = os.path.join(world_path, "playerdata")
    if os.path.isdir(pdir):
        for name in sorted(os.listdir(pdir)):
            if not name.lower().endswith(".dat"):
                continue
            uuid = name[:-4]
            try:
                data = load_nbt_file(os.path.join(pdir, name))
            except Exception:
                continue
            pos = data.get("Pos")
            px = py = pz = 0.0
            if isinstance(pos, list) and len(pos) >= 3:
                try:
                    px, py, pz = float(pos[0]), float(pos[1]), float(pos[2])
                except (TypeError, ValueError):
                    pass
            health = data.get("Health", 20)
            try:
                health = float(health)
            except (TypeError, ValueError):
                health = 20.0
            players.append({
                "uuid": uuid,
                "name": cache.get(uuid.lower(), uuid[:8] + "..."),
                "x": round(px, 1), "y": round(py, 1), "z": round(pz, 1),
                "health": health,
                "dimension": str(data.get("Dimension", "overworld")),
            })
    players.sort(key=lambda p: p["name"])
    return players


def world_spawn(world_path: str) -> dict[str, Any]:
    """Best-effort spawn from level.dat. {} if unavailable."""
    path = os.path.join(world_path, "level.dat")
    if not os.path.isfile(path):
        return {}
    try:
        data = load_nbt_file(path)
    except Exception:
        return {}
    inner = data.get("Data") if isinstance(data.get("Data"), dict) else data
    out: dict[str, Any] = {}
    for key in ("SpawnX", "SpawnY", "SpawnZ"):
        if key in inner:
            out[key.lower()] = inner[key]
    if "LevelName" in inner:
        out["level_name"] = str(inner["LevelName"])
    return out
