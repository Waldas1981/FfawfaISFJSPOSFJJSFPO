"""Chunk scoring + whole-world scan. Streaming: one chunk at a time.

LessLag rule: never hold the whole world in memory.  Chunks below the
requested minimum score are dropped immediately, so a 10 GB world uses
roughly the same RAM as a 10 MB one.
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional

from . import config
from .anvil import discover_regions
from .chunk import ChunkInfo, extract_chunk_info


@dataclass
class ChunkScore:
    chunk_x: int
    chunk_z: int
    dimension: str
    score: int
    confidence: int
    verdict: str
    categories: dict
    reasons: list
    signs: list
    farm_blocks: int
    containers: int
    ores: dict
    is_stash: bool = False
    is_hidden_bedrock: bool = False
    center_x: int = 0
    center_z: int = 0

    def to_dict(self) -> dict:
        return {
            "chunk_x": self.chunk_x, "chunk_z": self.chunk_z,
            "dimension": self.dimension, "score": self.score,
            "confidence": self.confidence, "verdict": self.verdict,
            "categories": self.categories, "reasons": self.reasons,
            "signs": self.signs, "farm_blocks": self.farm_blocks,
            "containers": self.containers, "ores": self.ores,
            "is_stash": self.is_stash,
            "is_hidden_bedrock": self.is_hidden_bedrock,
            "center_x": self.center_x, "center_z": self.center_z,
        }


def _is_building(name: str) -> bool:
    return name in config.UNNATURAL_BUILDING or name.endswith(config.BUILDING_SUFFIXES)


def _fast_presence_score(info: ChunkInfo) -> Optional[int]:
    """Score a chunk from palette presence alone (--fast mode).

    Full scans count every block, so a 300-block farm and a 3-block farm look
    different. --fast only knows a block type is *present*. Give each distinct
    player-made block type a small fixed value so busy chunks still rise, then
    let the normal caps verdict logic do the rest.

    Returns None when the chunk has no palette to work with, so the caller
    falls back to the usual (empty) category scoring.
    """
    names = {n for n in (getattr(info, "palette_names", ()) or ()) if n}
    if not names:
        return None
    counts = Counter()
    for cat, table in (("sign", config.SIGNS), ("container", config.CONTAINERS),
                       ("workstation", config.WORKSTATIONS),
                       ("marker", config.MARKERS), ("farm", config.FARM_BLOCKS),
                       ("shaft", config.SHAFT_BLOCKS),
                       ("light", config.LIGHT_BLOCKS)):
        hits = names & table
        if hits:
            keep = min(len(hits), config.FAST_PRESENCE_CAP) - 1
            counts[cat] = config.FAST_PRESENCE_COUNT[cat] + keep
    building = sum(1 for n in names if _is_building(n))
    if building:
        keep = min(building, config.FAST_PRESENCE_CAP) - 1
        counts["building"] = config.FAST_PRESENCE_COUNT["building"] + keep
    return counts


def score_chunk(info: ChunkInfo, fast: bool = False) -> ChunkScore:
    counts: Counter = Counter()
    reasons: list[str] = []
    signs_out: list[dict] = []
    ores: Counter = Counter()
    farm_blocks = 0
    containers = 0
    building_blocks = 0
    hidden_evidence_y: Optional[int] = None

    def note_y(y: int) -> None:
        nonlocal hidden_evidence_y
        if y <= config.HIDDEN_BEDROCK_Y:
            if hidden_evidence_y is None or y < hidden_evidence_y:
                hidden_evidence_y = y

    # Signs from block entities (the "obvious" base marker).
    for s in info.signs:
        counts["sign"] += 1
        note_y(s.y)
        label = f"Sign at {s.x},{s.y},{s.z}"
        if s.text:
            label += f": {s.text!r}"
        reasons.append(label)
        signs_out.append({"x": s.x, "y": s.y, "z": s.z, "text": s.text})

    # Block-entity containers/workstations also count even in fast mode
    # (they are cheap: a handful per chunk, not 4096 blocks).
    be_containers = 0
    for be in info.block_entities:
        if be.id in config.CONTAINERS:
            be_containers += 1
            note_y(be.y)
        elif be.id in config.WORKSTATIONS:
            counts["workstation"] += 1
            note_y(be.y)

    for name, n in info.block_counts.items():
        if name in config.SIGNS:
            counts["sign"] += n
        elif name in config.CONTAINERS:
            counts["container"] += n
            containers += n
        elif name in config.WORKSTATIONS:
            counts["workstation"] += n
        elif name in config.FARM_BLOCKS:
            counts["farm"] += n
            farm_blocks += n
        elif name in config.MARKERS:
            counts["marker"] += n
        elif name in config.SHAFT_BLOCKS:
            counts["shaft"] += n
        elif name in config.LIGHT_BLOCKS:
            counts["light"] += n
        elif name in config.ORES:
            counts["ore"] += n
            ores[name] += n
        elif _is_building(name):
            counts["building"] += n
            building_blocks += n

    containers += be_containers
    if be_containers:
        counts["container"] += be_containers

    if fast:
        presence = _fast_presence_score(info)
        if presence is not None:
            for cat, n in presence.items():
                counts[cat] = max(counts.get(cat, 0), n)
            # Fast mode cannot count farm blocks; treat farm presence as a
            # small plot so a farm-only chunk still gets noticed.
            if not farm_blocks and counts.get("farm"):
                farm_blocks = config.FARM_CLUSTER_MIN // 2
            building_blocks = max(building_blocks, counts.get("building", 0))

    # Weighted, capped category scores.
    categories: dict[str, int] = {}
    total = 0
    for cat, raw in counts.items():
        pts = min(raw * config.WEIGHTS.get(cat, 1), config.CAPS.get(cat, 999))
        if pts:
            categories[cat] = pts
            total += pts

    if farm_blocks >= config.FARM_CLUSTER_MIN:
        total += config.FARM_CLUSTER_BONUS
        categories["farm_cluster"] = config.FARM_CLUSTER_BONUS
        reasons.append(f"Farm cluster ({farm_blocks} farm blocks)")

    is_hidden = hidden_evidence_y is not None and (
        counts.get("container", 0) or counts.get("sign", 0) or counts.get("workstation", 0))
    if is_hidden:
        total += config.HIDDEN_BEDROCK_BONUS
        categories["hidden_bedrock"] = config.HIDDEN_BEDROCK_BONUS
        reasons.append(f"Hidden near bedrock (evidence at y={hidden_evidence_y})")

    is_stash = (containers >= config.STASH_MIN_CONTAINERS
                and building_blocks <= config.STASH_MAX_BUILDING)
    if is_stash and containers:
        reasons.append(f"Stash-like: {containers} containers, little building")

    # Human-readable category reasons (only when present).
    pretty = {
        "sign": "signs", "container": "containers", "workstation": "workstations",
        "marker": "markers", "farm": "farm blocks", "shaft": "shaft blocks",
        "building": "building blocks", "light": "light sources", "ore": "ores",
    }
    for cat in ("container", "workstation", "marker", "farm", "shaft",
                "building", "light", "ore"):
        if counts.get(cat):
            label = pretty[cat]
            if cat in config.NATURAL_CATEGORIES:
                label += " (natural possible)"
            reasons.append(f"{counts[cat]}x {label}")

    # Evidence tiers. Points alone are not proof: a torch-lit ravine full of
    # exposed ore and lava can pile up a big number without a player ever
    # placing a block. Require real player-made evidence before calling
    # anything a base, so cave noise never drowns the real finds.
    # In --fast mode counts are palette hits, not real block counts, so the
    # "how many did the player place" thresholds do not apply; one present
    # player-made block type is the strongest evidence fast mode can offer.
    strong = sum(counts.get(c, 0) for c in config.STRONG_CATEGORIES)
    # Crafted = things a player must have placed. shaft/light/ore are excluded
    # here even when present: lava, torches and exposed ore occur naturally,
    # so they can add points but can never prove a base on their own.
    crafted = sum(counts.get(c, 0) for c in config.CRAFTED_CATEGORIES)
    player_made = strong + crafted
    fast_hint = False
    if fast and player_made:
        # Fast counts are palette hits, not block counts; one present type is
        # the strongest evidence fast mode can give. It cannot tell one chest
        # from thirty, so cap the verdict at "possible base".
        player_made = max(player_made, config.LIKELY_MIN_PLAYER)
        strong = max(strong, 1)
        fast_hint = True

    confidence = max(0, min(100, total))
    if player_made < config.POSSIBLE_MIN_PLAYER:
        if total >= config.POSSIBLE_BASE:
            # Big score, zero player blocks: natural cave loot, not a base.
            verdict = "natural/terrain"
            reasons.insert(0, "No player-made blocks - cave/terrain noise")
        elif total > 0:
            verdict = "weak hint"
        else:
            verdict = "nothing"
    elif (not fast_hint and total >= config.LIKELY_BASE and (
            player_made >= config.LIKELY_MIN_PLAYER
            or strong >= config.POSSIBLE_MIN_PLAYER
            or (crafted >= 2 and total >= config.LIKELY_BASE + 15))):
        verdict = "likely base"
    elif total >= config.POSSIBLE_BASE:
        verdict = "possible base"
    else:
        verdict = "weak hint"

    # A lone container far underground is still a genuine find: flag it so it
    # surfaces near the top of the list instead of being buried by noise.
    if (verdict in ("possible base", "weak hint")
            and (is_stash or is_hidden) and containers >= 1):
        verdict = "possible base"

    return ChunkScore(
        chunk_x=info.chunk_x, chunk_z=info.chunk_z, dimension=info.dimension,
        score=total, confidence=confidence, verdict=verdict,
        categories=categories, reasons=reasons[:12], signs=signs_out,
        farm_blocks=farm_blocks, containers=containers, ores=dict(ores),
        is_stash=bool(is_stash), is_hidden_bedrock=bool(is_hidden),
        center_x=info.chunk_x * 16 + 8, center_z=info.chunk_z * 16 + 8,
    )


@dataclass
class ScanResult:
    world: str
    chunks_scanned: int = 0
    chunks_with_data: int = 0
    regions_scanned: int = 0
    errors: list = field(default_factory=list)
    scores: list = field(default_factory=list)
    players: list = field(default_factory=list)
    duration_s: float = 0.0
    fast: bool = False

    def sorted_scores(self) -> list:
        # Chunks with actual player-made evidence always outrank cave noise,
        # even when the noise chunk happens to carry a bigger raw score.
        order = {"likely base": 4, "possible base": 3, "weak hint": 2,
                 "natural/terrain": 1, "nothing": 0}
        return sorted(self.scores, key=lambda s: (
            -order.get(s.verdict, 0), -s.score, s.chunk_x, s.chunk_z))

    def to_dict(self) -> dict:
        return {
            "tool": "LessLag", "world": self.world,
            "chunks_scanned": self.chunks_scanned,
            "chunks_with_data": self.chunks_with_data,
            "regions_scanned": self.regions_scanned,
            "duration_s": round(self.duration_s, 3),
            "fast": self.fast,
            "errors": self.errors[:50],
            "players": self.players,
            "findings": [s.to_dict() for s in self.sorted_scores()],
        }


def scan_world(world_path: str, min_score: int = 0, fast: bool = False,
               players: Optional[list] = None, verbose: bool = False) -> ScanResult:
    """Scan a world folder. Never raises on bad world data."""
    started = time.time()
    result = ScanResult(world=world_path, fast=fast, players=players or [])
    regions = discover_regions(world_path)
    result.regions_scanned = len(regions)
    if not regions:
        result.errors.append("no .mca region files found under world folder")
        result.duration_s = time.time() - started
        return result

    for region in regions:
        if region.error:
            result.errors.append(f"{region.path}: {region.error}")
            continue
        for _lx, _lz, cx, cz, nbt, err in region.iter_chunks():
            result.chunks_scanned += 1
            if err or nbt is None:
                if err:
                    result.errors.append(f"{region.path} chunk {cx},{cz}: {err}")
                continue
            result.chunks_with_data += 1
            try:
                info = extract_chunk_info(nbt, cx, cz, region.dimension, fast=fast)
                scored = score_chunk(info, fast=fast)
            except Exception as exc:  # one bad chunk must not kill the scan
                result.errors.append(f"chunk {cx},{cz}: {exc}")
                continue
            if scored.score >= min_score and scored.score > 0:
                result.scores.append(scored)
            if verbose and result.chunks_scanned % 256 == 0:
                print(f"  scanned {result.chunks_scanned} chunks, "
                      f"{len(result.scores)} findings so far", flush=True)
    result.duration_s = time.time() - started
    return result
