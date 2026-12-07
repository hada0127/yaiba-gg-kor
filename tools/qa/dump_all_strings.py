#!/usr/bin/env python3
"""Display every dialogue pointer by forced call (plan T8: string id injection) and check each screen.

  dump_all_strings.py --rom output/yaiba-kor.gg [--csv data/script.csv]

Boots the ROM in Mesen (tools/emu/run.py + tools/qa/dump_all_strings.lua), presses Start on the title,
and at the first dialogue (script 18) replays the renderer with A = 0..224. For each id the window's
name-table words and slot tiles (VRAM at HOLD frames after the string end) are compared with what the
string bytes in the ROM must draw (bank 0x1F table, bank 0x1D glyphs, docs/text-engine.md sections 1-3).
Screenshots go to qa/evidence/<rom sha1>/sid_<sid>_id<id>.png (git-ignored), the verdicts to strings.json
there (this tool owns only that file; index.json and font_sheet.json belong to others); emulator outputs
to temp/qa_dump/<rom sha1[:8]>/. Exit 1 if any id is NG.
"""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import build  # noqa: E402

ROOT = TOOLS.parent
COUNT = 225
TITLE_START = "1400 5 start\n"          # title -> card 1 -> script 18, first text ~f1656 (docs/success.md G1)
NT = 0x3800                             # name table
TEMPLATE = 0x5F775                      # window template, 15 x 5 words (docs/text-engine.md section 3)
ROWS, COLS, CELLS = range(0, 4), range(11, 25), 14
FIRST_SLOT = 0xC8                       # slot tiles 0xC8.. (2 per cell, line 2 from +0x1C)


def planar(rows):
    return b"".join(bytes([b, 0, b ^ 0xFF, 0]) for b in rows)


def expected(rom, sid_id):
    """(name-table words {(row, col): word}, slot tiles {tile: 32 B}) the renderer must draw for this id."""
    ptr = rom[build.OUT_PTR_TABLE + 2 * sid_id] | rom[build.OUT_PTR_TABLE + 2 * sid_id + 1] << 8
    off = ptr + build.BANK1F
    words = {(r, c): rom[TEMPLATE + 2 * (r * 15 + c - 11)] | rom[TEMPLATE + 2 * (r * 15 + c - 11) + 1] << 8
             for r in ROWS for c in COLS}
    border = rom[build.BODY_FILE + build.BORDER_ADDR - 0x8000:][:8]
    glyphs = build.BODY_FILE + build.GLYPH_ADDR - 0x8000
    tiles, line, col = {}, 0, 0
    while rom[off]:
        b = rom[off]
        if b == 0x0A:
            if line:
                raise ValueError("third line (would overwrite line 2)")
            line, col, off = 1, 0, off + 1
            continue
        if col >= CELLS:
            raise ValueError(f"line {line + 1} wider than {CELLS} cells")
        if b >= 0xE0:
            g = (b - 0xE0) * 240 + rom[off + 1] - 0x10
            glyph = rom[glyphs + 16 * g:glyphs + 16 * g + 16]
            t = FIRST_SLOT + 2 * (line * CELLS + col)
            upper = planar(glyph[:8])
            tiles[t] = border + upper[8:] if line == 0 else upper
            tiles[t + 1] = planar(glyph[8:])
            words[(2 * line, 11 + col)] = t | 0x0800
            words[(2 * line + 1, 11 + col)] = (t + 1) | 0x0800
            off += 2
        else:
            words[(2 * line + 1, 11 + col)] = (b + 0x35) | 0x0800
            off += 1
        col += 1
    return words, tiles


def verdict(rom, vram, sid_id):
    try:
        words, tiles = expected(rom, sid_id)
    except ValueError as e:
        return "NG", str(e)
    bad = [f"({r},{c}) {vram[NT + 2 * (32 * r + c)] | vram[NT + 2 * (32 * r + c) + 1] << 8:04x}!={w:04x}"
           for (r, c), w in words.items() if vram[NT + 2 * (32 * r + c)] | vram[NT + 2 * (32 * r + c) + 1] << 8 != w]
    bad += [f"tile {t:#x}" for t, d in tiles.items() if vram[32 * t:32 * t + 32] != d]
    return ("OK", f"{len(words)} window words, {len(tiles)} slot tiles as intended") if not bad \
        else ("NG", "differs: " + ", ".join(bad[:8]))


def ptr_sids(csv_path):
    with open(csv_path, encoding="utf-8", newline="") as f:
        return {int(p, 16): int(r["sid"]) for r in csv.DictReader(f) if r["ptr_ids"] for p in r["ptr_ids"].split(";")}


REPORT = "strings.json"


def write_report(evid, report):
    """Write this tool's report; no other evidence file is touched."""
    (evid / REPORT).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rom", required=True)
    ap.add_argument("--csv", default=str(ROOT / "data" / "script.csv"))
    a = ap.parse_args()
    rom = Path(a.rom).read_bytes()
    sha = hashlib.sha1(rom).hexdigest()
    work = ROOT / "temp" / "qa_dump" / sha[:8]
    evid = ROOT / "qa" / "evidence" / sha
    work.mkdir(parents=True, exist_ok=True)
    evid.mkdir(parents=True, exist_ok=True)
    (work / "input.txt").write_text(TITLE_START)
    run = subprocess.run([sys.executable, str(TOOLS / "emu" / "run.py"), a.rom, "--frames", "200000",
                          "--input", str(work / "input.txt"), "--probe", str(Path(__file__).with_suffix(".lua")),
                          "--out", str(work), "--timeout", "1800"],
                         env={**os.environ, "DUMP_COUNT": str(COUNT)})
    if run.returncode:
        sys.exit(f"emulator run failed ({run.returncode})")
    runs = {int(kv["id"]): kv for kv in (dict(x.split("=") for x in line.split())
                                         for line in (work / "dump.txt").read_text().splitlines())}
    sids = ptr_sids(a.csv)
    entries = []
    for i in range(COUNT):
        r = runs.get(i)
        if r is None or r["result"] != "end":
            v, why = "NG", "not drawn" if r is None else "string end not reached"
        else:
            v, why = verdict(rom, (work / f"cap_{i:03d}.vram").read_bytes(), i)
        name = f"sid_{sids[i]:03d}_id{i:02x}.png"
        if r is not None:
            (evid / name).write_bytes((work / f"cap_{i:03d}.png").read_bytes())
        entries.append({"id": f"{i:02x}", "sid": sids[i], "file": name, "coverage": "display",
                        "reach": "forced call: string id injected into A at renderer entry 0x6dda (scene script 18)",
                        "speed": r["speed"] if r else None, "frames": int(r["frames"]) if r else None,
                        "verdict": v, "detail": why})
    ng = [e for e in entries if e["verdict"] != "OK"]
    write_report(evid, {
        "rom_sha1": sha, "emulator": "Mesen 2.2.1 --testrunner (NtscJapan)",
        "command": f"python3 tools/qa/dump_all_strings.py --rom {a.rom}",
        "ok": COUNT - len(ng), "ng": len(ng), "strings": entries})
    for e in ng:
        print(f"NG id {e['id']} sid {e['sid']}: {e['detail']}")
    print(f"{COUNT - len(ng)}/{COUNT} OK -> {evid}")
    return 1 if ng else 0


if __name__ == "__main__":
    sys.exit(main())
