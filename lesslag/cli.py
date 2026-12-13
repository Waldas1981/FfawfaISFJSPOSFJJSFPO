"""LessLag command line. Friendly errors, never a traceback on bad input."""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .players import find_players, world_spawn
from .report import write_html, write_json, write_png_minimap
from .scanner import scan_world


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="lesslag",
        description="LessLag: offline Minecraft base finder. Scans world files "
                    "(signs, storage, farms, workstations, ores, players) and "
                    "scores chunks. Zero dependencies, streaming, fault-tolerant.",
    )
    p.add_argument("world", nargs="?", help="Path to a Minecraft world folder "
                    "(the folder containing region/, level.dat, ...). "
                    "Use 'demo' to generate + scan a tiny demo world.")
    p.add_argument("-o", "--output", default="lesslag-report.html",
                   help="HTML freecam-style map output (default: lesslag-report.html)")
    p.add_argument("--json", default=None, help="Also write a JSON report here")
    p.add_argument("--png", default=None, help="Also write a PNG minimap here")
    p.add_argument("--min-score", type=int, default=0,
                   help="Only keep chunks scoring at least this (default: 0 = all hints)")
    p.add_argument("--fast", action="store_true",
                   help="Fast mode: palette presence only (much less CPU, "
                        "slightly coarser scores). Default is deep counting.")
    p.add_argument("--verbose", action="store_true", help="Print progress")
    p.add_argument("--version", action="version", version=f"LessLag {__version__}")
    return p


def _run_demo(args) -> int:
    from .demo import build_demo_world
    world = build_demo_world("lesslag-demo-world")
    print(f"Demo world built at: {world}")
    print("Scanning it...")
    return _scan(world, args)


def _scan(world: str, args) -> int:
    if not os.path.isdir(world):
        print(f"error: world folder not found: {world}", file=sys.stderr)
        print("Pass the folder that contains region/ and level.dat, "
              "or run: python -m lesslag demo", file=sys.stderr)
        return 2
    players = find_players(world)
    spawn = world_spawn(world)
    if spawn:
        print(f"Spawn: {spawn}")
    if players:
        print(f"Players found offline: {len(players)}")
        for pl in players:
            print(f"  {pl['name']}: {pl['x']}, {pl['y']}, {pl['z']}")
    else:
        print("No playerdata found (fine -- chunk scan still works).")

    result = scan_world(world, min_score=args.min_score, fast=args.fast,
                        players=players, verbose=args.verbose)
    print(f"Scanned {result.chunks_scanned} chunks "
          f"({result.chunks_with_data} with data) in {result.duration_s:.1f}s")
    if result.errors:
        print(f"Skipped {len(result.errors)} bad file(s)/chunk(s) without crashing:")
        for e in result.errors[:10]:
            print(f"  - {e}")
        if len(result.errors) > 10:
            print(f"  ... and {len(result.errors) - 10} more (see JSON report)")

    ranked = result.sorted_scores()
    # Cave/terrain noise is not a finding: keep it out of the headline list.
    top = [s for s in ranked if s.verdict not in ("natural/terrain",)][:20]
    noise = sum(1 for s in ranked if s.verdict == "natural/terrain")
    if not top:
        print("No bases found above the threshold. Try --min-score 0, "
              "or check the world path.")
    else:
        print(f"\nTop {len(top)} finding(s):")
        for s in top:
            print(f"  score {s.score:3d}  {s.verdict:14s}  "
                  f"chunk {s.chunk_x},{s.chunk_z} [{s.dimension}]  "
                  f"center {s.center_x},{s.center_z}")
            for r in s.reasons[:3]:
                print(f"      - {r}")
    if noise:
        print(f"\n({noise} natural/cave chunk(s) scored but not a base - "
              f"see the JSON report if you want them)")

    try:
        write_html(result, args.output, title=os.path.basename(os.path.abspath(world)))
        print(f"\nMap written: {args.output}")
        if args.json:
            write_json(result, args.json)
            print(f"JSON written: {args.json}")
        if args.png:
            write_png_minimap(result, args.png)
            print(f"PNG minimap written: {args.png}")
    except OSError as exc:
        print(f"error: could not write report: {exc}", file=sys.stderr)
        return 2
    return 0


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.world:
        _build_parser().print_help()
        return 2
    if args.world == "demo":
        return _run_demo(args)
    return _scan(args.world, args)


if __name__ == "__main__":
    raise SystemExit(main())
