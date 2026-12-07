#!/usr/bin/env python3
"""Runtime check of the font-text sheet (addendum section B consumer checks 1, 2, 4 and decision D3).

  sheet_check.py --rom output/yaiba-kor.gg [--csv data/script.csv]

Runs the original and the patched ROM through the same debug-menu entries (Mesen, tools/emu/run.py
+ tools/qa/sheet_probe.lua) and checks:
  D3      the dialogue renderer never runs (and, patched, never writes slot tiles 0xC8-0xCB) while a
          round-card subtitle (F1-F4) or a staff-roll item (F6/F7) is in the name table.
  loader  every font load (loader table -> 0x3a0f) leaves tiles 0x95-0xCB = the intended sheet.
  staff   lz_ram decodes the intended sheet into RAM 0xCA00, and the staff roll's VRAM copy at tile
          0xE0 equals that RAM image (the original ROM shows the same RAM -> VRAM relation).
  shots   screenshots of the four cards and F6/F7; the English DIRECTOR credit screen is pixel-equal
          to the original.
Run outputs go to temp/qa_sheet/<rom sha1[:8]>/; evidence (bins/pngs git-ignored) and the report
font_sheet.json to qa/evidence/<rom sha1>/ (this tool owns only that file; index.json and strings.json
belong to others). Exit 1 if any check fails.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import build  # noqa: E402
import rle_planar  # noqa: E402
import sheet  # noqa: E402

ROOT = TOOLS.parent
ORIG = ROOT / "original" / "Kenyuu Densetsu Yaiba (Japan).gg"
# Debug menu input on the title (docs/research.md T0), then ROUND = n (docs/text-engine.md 9).
DEBUG = [1260, 1272, 1284, 1296, 1308], [1320, 1332], [1344, 1356, 1368, 1380, 1392], [1404]
DIRECTOR = bytes(b for t in (0xC4, 0xC9, 0xD2, 0xC5, 0xC3, 0xD4, 0xCF, 0xD2) for b in (t, 0x08))
# name, debug ROUND, frames after the game start, watched maps (sid, name-table address or None)
SCENARIOS = [
    ("card1", 0, 1500, [(195, 0x3A5A)]),
    ("card2", 11, 1500, [(196, 0x3A54)]),
    ("card3", 29, 1500, [(197, 0x3A5A)]),
    ("card4", 37, 1500, [(198, 0x3A56)]),
    ("dialogue", 2, 1500, []),
    ("staff", 48, 6000, [(199, None), (200, None)]),
]
BODY_OUT = bytes.fromhex("d3bedde5dde1c9")   # out_slow in asm/draw.asm: OUT ($BE),A / PUSH IX / POP IX / RET


def round_inputs(n, frames_after):
    """Input script for debug ROUND n; returns (text, total frames)."""
    lines = [f"{f} 4 two" for f in DEBUG[0]] + [f"{f} 4 one" for f in DEBUG[1]]
    lines += [f"{f} 4 two" for f in DEBUG[2]] + [f"{DEBUG[3][0]} 4 one", "1416 4 one+two", "1500 4 down"]
    f = 1512
    for _ in range(n):
        lines.append(f"{f} 4 one")
        f += 10
    f += 10
    lines.append(f"{f} 4 start")
    f += 230
    lines.append(f"{f} 4 start")
    lines += [f"{t} 3 one" for t in range(f + 300, f + 3600, 45)]
    return "\n".join(lines) + "\n", f + frames_after


def watch_spec(rom, watches):
    items = {it[0]: it for it in build.F_ITEMS}
    out = []
    for sid, addr in watches:
        _, off, cols, rows, _, _, _ = items[sid]
        for r in range(rows):
            data = rom[off + 2 * cols * r:off + 2 * cols * (r + 1)]
            where = "*" if addr is None else f"{addr + 0x40 * r:x}"
            out.append(f"F{sid}|{where}|{data.hex()}")
    return out


def run_rom(rom_path, out_dir):
    """Run every scenario for one ROM; returns {scenario: run dir}."""
    rom = Path(rom_path).read_bytes()
    body = rom.find(BODY_OUT, 0x74000, 0x78000)
    dirs = {}
    for name, n, after, watches in SCENARIOS:
        d = out_dir / name
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        text, frames = round_inputs(n, after)
        (d / "input.txt").write_text(text)
        spec = watch_spec(rom, watches) + ([f"DIRECTOR|*|{DIRECTOR.hex()}"] if name == "staff" else [])
        env = {"PROBE_WATCH": ";".join(spec), "PROBE_FROM": "1400",
               "PROBE_BODY_OUT": f"{body - 0x74000 + 0x8000:x}" if body >= 0 else "0"}
        cmd = ["nice", "-n", "15", sys.executable, str(ROOT / "tools/emu/run.py"), str(rom_path),
               "--frames", str(frames), "--input", str(d / "input.txt"),
               "--probe", str(TOOLS / "qa/sheet_probe.lua"), "--out", str(d), "--timeout", "900"]
        r = subprocess.run(cmd, env={**os.environ, **env}, capture_output=True, text=True)
        print(f"{rom_path} {name}: exit {r.returncode}")
        if r.returncode:
            raise SystemExit(f"emulator run failed: {' '.join(cmd)}\n{r.stdout}{r.stderr}")
        dirs[name] = d
    return dirs


def events(d):
    out = []
    for line in (d / "events.txt").read_text().splitlines():
        kind, *rest = line.split()
        out.append((kind, int(rest[0]), rest[1:]))
    return out


def d3_check(d):
    """Overlap of renderer activity / slot writes with frames where a watched map is present."""
    ev = events(d)
    present, start = {}, {}
    active, slots = [], [f for k, f, _ in ev if k == "slot"]
    t0 = None
    for kind, f, rest in ev:
        if kind == "present" and rest[0] != "DIRECTOR":
            if rest[1] == "1":
                start[rest[0]] = f
            else:
                present.setdefault(rest[0], []).append((start.pop(rest[0]), f - 1))
        elif kind == "text":
            t0 = f
        elif kind == "end" and t0 is not None:
            active.append((t0, f))
            t0 = None
    last = max(f for _, f, _ in ev) if ev else 0
    for name, f in start.items():
        present.setdefault(name, []).append((f, None))
    if t0 is not None:
        active.append((t0, None))
    conflicts = []
    for name, spans in present.items():
        for a, b in spans:
            hi = b if b is not None else 10 ** 9
            conflicts += [f"{name} [{a},{b}] vs text [{x},{y}]" for x, y in active
                          if x <= hi and (y if y is not None else 10 ** 9) >= a]
            conflicts += [f"{name} [{a},{b}] vs slot write @{s}" for s in slots if a <= s <= hi]
    return {"present": {k: v for k, v in present.items()}, "text_spans": active[:6], "slot_writes": len(slots),
            "conflicts": conflicts, "last_event_frame": last}


def captures(d, prefix):
    return sorted(d.glob(f"{prefix}_*.bin"))


def same_png(a, b):
    with Image.open(a) as x, Image.open(b) as y:
        return x.size == y.size and ImageChops.difference(x.convert("RGB"), y.convert("RGB")).getbbox() is None


REPORT = "font_sheet.json"


def write_report(ev_dir, result):
    """Write this tool's report; no other evidence file is touched."""
    (ev_dir / REPORT).write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rom", required=True)
    ap.add_argument("--csv", default=str(ROOT / "data/script.csv"))
    a = ap.parse_args()
    patched = Path(a.rom).read_bytes()
    sha = hashlib.sha1(patched).hexdigest()
    orig = ORIG.read_bytes()
    _, items = build.split_rows(build.load_rows(a.csv))
    cards, staff = sheet.syllables(items, "card"), sheet.syllables(items, "staff")
    intended = sheet.sheet_bytes(build.FONTS, cards, staff)
    orig_sheet, _, _ = rle_planar.decode(orig, sheet.STREAM, sheet.SIZE)

    base = ROOT / "temp/qa_sheet" / sha[:8]
    runs = {"orig": run_rom(ORIG, base / "orig"), "patched": run_rom(a.rom, base / "patched")}
    ev_dir = ROOT / "qa/evidence" / sha
    ev_dir.mkdir(parents=True, exist_ok=True)
    result = {"rom_sha1": sha, "orig_sha1": build.ROM_SHA1, "emulator": "Mesen 2.2.1 --testrunner (NtscJapan)",
              "command": f"python3 tools/qa/sheet_check.py --rom {a.rom}", "relocated": False,
              "sheet_stream": f"{sheet.STREAM:#x} in place", "checks": {}}
    checks = result["checks"]

    # D3 on both ROMs
    for rom_name, dirs in runs.items():
        for name, d in dirs.items():
            if name != "dialogue":
                r = d3_check(d)
                checks[f"d3.{rom_name}.{name}"] = {"pass": not r["conflicts"], **r}

    # consumer 1: loader path (card and dialogue scenes)
    for rom_name, want in (("orig", orig_sheet), ("patched", intended)):
        loads = [p for d in runs[rom_name].values() for p in captures(d, "load")]
        bad = [str(p.relative_to(base)) for p in loads if p.read_bytes() != want]
        checks[f"loader.{rom_name}"] = {"pass": bool(loads) and not bad, "loads": len(loads), "mismatch": bad}
    first_load = captures(runs["patched"]["card1"], "load")[-1]
    shutil.copy2(first_load, ev_dir / "font_sheet.vram.bin")

    # consumer 2: staff roll path (RAM decode, then the VRAM copy at tile 0xE0)
    staff_vram = {}
    for rom_name, want in (("orig", orig_sheet), ("patched", intended)):
        d = runs[rom_name]["staff"]
        ram = captures(d, "staffram")
        shot = d / "F199_shot.vram"
        vram = shot.read_bytes()[0x1C00:0x1C00 + sheet.SIZE] if shot.exists() else b""
        staff_vram[rom_name] = vram
        checks[f"staff.{rom_name}"] = {
            "pass": len(ram) == 1 and ram[0].read_bytes() == want and vram == ram[0].read_bytes(),
            "ram_equals_sheet": bool(ram) and ram[0].read_bytes() == want,
            "vram_equals_ram": bool(ram) and vram == ram[0].read_bytes(),
            "transform": "identity copy (RAM 0xCA00 -> VRAM 0x1C00, tile 0xE0+)"}
        if rom_name == "patched" and ram:
            shutil.copy2(ram[0], ev_dir / "staff.ram.bin")
            (ev_dir / "staff.vram.bin").write_bytes(vram)

    # consumer 4: screenshots + English credit screen vs original
    shots = {}
    for name, sid in (("card1", 195), ("card2", 196), ("card3", 197), ("card4", 198), ("staff", 199), ("staff", 200)):
        src = runs["patched"][name] / f"F{sid}_shot.png"
        if src.exists():
            dst = ev_dir / f"font_sid_{sid}.png"
            shutil.copy2(src, dst)
            shots[sid] = str(dst.relative_to(ROOT))
    checks["screenshots"] = {"pass": len(shots) == 6, "files": shots}
    od, pd = runs["orig"]["staff"] / "DIRECTOR_shot.png", runs["patched"]["staff"] / "DIRECTOR_shot.png"
    equal = od.exists() and pd.exists() and same_png(od, pd)
    if pd.exists():
        shutil.copy2(pd, ev_dir / "staff_director.png")
        shutil.copy2(od, ev_dir / "staff_director.orig.png")
    checks["staff_english_vs_orig"] = {"pass": equal, "files": ["staff_director.png", "staff_director.orig.png"]}

    result["pass"] = all(c["pass"] for c in checks.values())
    write_report(ev_dir, result)
    for k, c in checks.items():
        print(f"{'PASS' if c['pass'] else 'FAIL'} {k}")
    print(f"evidence: {ev_dir}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
