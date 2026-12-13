# LessLag — offline Minecraft base finder

**LessLag** scans Minecraft **world files** (the `.mca` region files on disk)
and scores every chunk for signs of a player base: **signs, storage, farms,
workstations, markers, shaft blocks, building blocks, ores and players**.
It writes a ranked list plus an interactive **freecam-style map** (pan /
zoom / click) you can open in any browser.

- **Zero dependencies** — pure Python 3.8+, nothing to `pip install`, nothing to break.
- **Streaming / low lag** — one chunk at a time, low-score chunks dropped immediately. A huge world uses about the same RAM as a tiny one.
- **Can't break** — corrupt chunks, truncated files, weird NBT, missing folders: each bad file is skipped with a note, the scan keeps going. The CLI never dumps a traceback on bad input.
- **Offline by design** — it reads files on disk and never talks to any server. There is no client mod, no packets, no position to spoof. That is the whole "undetectable / no lag" trick: there is nothing in-game to detect.

> **What LessLag is not:** it is not an in-game ESP / freecam cheat client for
> DonutSMP (or any live server), and it does not fake your position to a
> server. Live-server ESP/freecam and position spoofing break server rules
> and get accounts banned — DonutSMP's anti-ESP also withholds underground
> blocks from clients, so a client-side scanner only ever sees a thin slice.
> LessLag instead scans the **full world on disk**, which is more complete
> and works on singleplayer worlds, your own server, backups, and any world
> you have permission to analyse. **Use it only on worlds you own or have
> permission to analyse.**

## Quick start

```bash
# Try it with a built-in demo world (no Minecraft needed):
python3 -m lesslag demo

# Scan a real world folder (the folder containing region/ and level.dat):
python3 -m lesslag /path/to/world -o report.html --json report.json --png minimap.png

# Faster, coarser scan (palette presence only):
python3 -m lesslag /path/to/world --fast --min-score 25

# Verbose progress:
python3 -m lesslag /path/to/world --verbose
```

Then open `report.html` in a browser: drag to pan, scroll to zoom, click a
marker for details. Filters toggle bases, signs, farms, ores, players,
stashes and bedrock-hidden bases.

No install needed. Optional install:

```bash
pip install -e .   # provides the `lesslag` command
```

## What is in a base? (the research)

Public DonutSMP base-finder write-ups (ChunkFinder / ClusterFinder /
StorageESP style) all use the same idea: **one block proves nothing, several
player-made things together in one chunk is a strong hint.** LessLag scores
exactly those categories, with explainable weights (`lesslag/config.py`):

| Category | Examples | Weight |
|---|---|---|
| **Signs** (the obvious marker) | any sign / hanging sign, text read from the sign | +25 each (cap 75) |
| **Storage** | chests, trapped chests, barrels, shulkers, ender chests, hoppers, dispensers | +10 each (cap 60) |
| **Workstations** | furnaces, blast furnaces, smokers, crafting / enchanting / anvil / brewing, beacons | +8 each (cap 48) |
| **Markers** | item frames, beds, banners, flower pots, armour stands | +7 each (cap 35) |
| **Farms** | farmland, wheat, carrots, potatoes, beetroots, sugar cane, nether wart, stems, berry bushes, hay, amethyst clusters | +6 each (cap 48) +15 cluster bonus at ≥10 |
| **Shaft blocks** | ladders, scaffolding, vines, obsidian, iron bars, chains, honey/slime, water/lava | +5 each (cap 30) |
| **Building blocks** | planks, glass, bricks, slabs/stairs/doors/fences, obsidian, wool, concrete… | +3 each (cap 45) |
| **Light** | torches, lanterns, glowstone, sea lanterns, campfires… | +2 each (cap 20) |
| **Ores** (block-ESP list) | diamond / ancient debris / gold / iron / emerald / lapis / redstone… | +1 each (cap 20) |

Plus two special flags:

- **Stash-like** — ≥3 containers but ≤5 building blocks in the chunk (a hidden
  loot hole, not a full base).
- **Hidden near bedrock** — storage / sign / workstation evidence at
  `y ≤ -40` (the bedrock layer is `y = -64`; Donut-style bases hide down
  there). +20 bonus. LessLag *detects* bedrock-hidden bases in world files;
  it does not need to disguise anything because it never connects to a server.

**Verdicts — score alone is not enough.** A torch-lit ravine with exposed ore
and a lava lake can hit 70 points without a player ever placing a block, so
LessLag requires real player-made evidence before calling anything a base:

| Verdict | Requires |
|---|---|
| **likely base** | score ≥ 50 **and** ≥4 player-made blocks (or any sign / container / workstation), **or** score ≥ 65 with ≥2 crafted categories |
| **possible base** | score ≥ 25 with ≥1 player-made block, or any hidden/stash container |
| **weak hint** | some evidence, score < 25 |
| **natural/terrain** | big score, **zero** player-made blocks — cave/geyser/lava noise. Never reported as a base |

"Player-made" = signs, containers, workstations, building blocks, farm blocks,
markers. Shaft blocks, light and ore add points but occur naturally, so they
can never make a base on their own (they are labelled `(natural possible)` in
the reasons). Ranking puts real evidence above raw score, and the CLI list and
HTML map hide `natural/terrain` chunks unless you ask for ores.

Scores are **hints, not guarantees** — old or raided bases still score. Always
go and look, and trust chunks where several categories come together over one
big number.

**`--fast`** only knows a block *type* is present, not how many, so it can
never say *likely base*: it caps at *possible base* and is ~9× faster. Useful
for a first pass over a big world; re-scan candidates without `--fast`.

## Features mapped to the request

- **Base finder** → chunk scoring + ranked list (above).
- **Block ESP (offline)** → ore + container lists per chunk in the JSON report.
- **Player ESP (offline)** → `playerdata/*.dat` positions + `usercache.json`
  names + `level.dat` spawn, shown on the map and in the report.
- **Freecam** → the HTML map: free pan/zoom camera over the whole world,
  click any chunk. Plus a PNG minimap (`--png`).
- **Signs / farms** → sign text is extracted and quoted in the report;
  farm clusters get a bonus and a marker on the map.
- **Bedrock** → bedrock-hidden detection (above). No server spoofing — offline
  means the server is never involved.
- **LessLag** → zero deps, streaming, `--fast` mode, no per-frame cost
  (it is not running in your game at all).
- **Can't break** → see *Robustness* below + 35 tests, including corrupt-file,
  cave-noise and fuzz-style tests.

## Outputs

- **HTML map** (`-o`, default `lesslag-report.html`) — single file, no network.
- **JSON** (`--json`) — full machine-readable report: findings with reasons,
  signs, ores, players, errors.
- **PNG minimap** (`--png`) — pure-Python PNG, one cell per chunk, green→red by score.

## Robustness ("can't break")

- Pure-Python NBT + Anvil readers with depth/size limits; malformed data
  raises a caught `NBTError`, never a crash.
- Every chunk is parsed in isolation: one corrupt chunk is logged and skipped.
- Missing world, empty folder, no regions, bad flags → friendly message + exit code 2, no traceback.
- Supports modern (1.18+, `block_states` palettes) and 1.13–1.17 chunk
  layouts, plus pre-1.13 numeric blocks for known scoring blocks; unknown
  blocks are ignored.
- Overworld + Nether (`DIM-1`) + End (`DIM1`) region folders.
- Tests: `python3 -m unittest discover -s tests -v` (35 tests).

## Limitations

- Needs **world files on disk**. It cannot see a live server's hidden blocks
  (no server sends you its full world — that is the point).
- Scores are heuristics. Natural structures still score points; they are
  reported as `natural/terrain` rather than a base, and the reasons always
  show *why* a chunk scored.
- `--fast` cannot count blocks, so it under-rates small stashes and never
  claims *likely base*. Deep scan when you want certainty.
- Pre-1.13 worlds are counted only for known block ids; sign/container
  block-entities still work.

## Project layout

```
lesslag/
  cli.py       command line (friendly errors, exit codes)
  nbt.py       dependency-free NBT reader (+ writer for tests/demo)
  anvil.py     .mca region reader, streaming, fault-tolerant
  chunk.py     palette decoding, signs, block entities, entities
  scanner.py   chunk scoring + whole-world streaming scan
  players.py   offline player positions (playerdata / usercache / level.dat)
  report.py    JSON + HTML freecam map + PNG minimap
  png.py       tiny pure-Python PNG writer
  config.py    block sets + weights (the research, in code)
  demo.py      builds a tiny synthetic world for `lesslag demo`
tests/         unittest suite (NBT, chunks, scoring, world scan, CLI)
```

## License

MIT. Use only on worlds you own or have permission to analyse. Not affiliated
with Mojang, Microsoft, or DonutSMP.
