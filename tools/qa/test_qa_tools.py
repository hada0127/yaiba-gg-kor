#!/usr/bin/env python3
"""Failure-path tests for the QA tools (T11 review B2-B4). Exit 0 when all pass. Needs the original ROM; no emulator runs.

  gfxcheck.py         approved-mask boundary: a changed protected pixel (VRAM or screen) fails, scroll is used,
                      state mismatch / pre-T11 captures are rejected
  runcap.py           the capture dir is emptied before the run; a failed run exits nonzero
  speedcheck.py       a failed emulator run stops the check; any NG exits 1
  run_rounds.sh       every child's status is collected
  report writers      dump_all_strings.py and sheet_check.py keep each other's report and index.json
"""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

QA = Path(__file__).resolve().parent
sys.path.insert(0, str(QA))
sys.path.insert(0, str(QA.parent))
import dump_all_strings  # noqa: E402
import gfx  # noqa: E402
import gfxcheck  # noqa: E402
import rle_planar  # noqa: E402
import runcap  # noqa: E402
import sheet_check  # noqa: E402
import speedcheck  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = QA.parent.parent
ROM = gfxcheck.ROM
failures = []


def check(name, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{': ' + detail if detail and not ok else ''}")
    if not ok:
        failures.append(name)


def quiet(fn, *args):
    """(return value or SystemExit code, printed text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            return fn(*args), buf.getvalue()
        except SystemExit as e:
            return e.code, buf.getvalue() + str(e.code)


# --- gfxcheck (B2) -----------------------------------------------------------------------------
rom = ROM.read_bytes()
GIDS = ["title_kanji", "title_yaiba_kana"]
catalog = gfx.load_catalog()
title, _, _ = rle_planar.decode(rom, 0x24040)
_, built, _, _ = gfx.build_stream(rom, [catalog[g] for g in GIDS])
PROTECTED = 7 * 8 + 0   # tile 0x10b pixel (0,7): logo colour, excluded from the title_kanji mask (catalog note)
CELL_COL, CELL_ROW = 8, 5          # name-table cell showing tile 0x10b; LCD origin of that cell at scroll 0:
CELL_X, CELL_Y = 8 * CELL_COL - gfxcheck.GG_X, 8 * CELL_ROW - gfxcheck.GG_Y


def vram_with(pixels):
    v = bytearray(0x4000)
    v[0x2000:0x2000 + len(pixels)] = pixels
    cell = 0x3800 + 2 * (32 * CELL_ROW + CELL_COL)
    v[cell:cell + 2] = bytes([0x0B, 0x01])                                   # tile 0x10b
    v[0x3F00] = 0xD0                                                         # no sprites
    return v


def state(hscroll=0):
    return (f"frame=1 nt=14336 sat=16128 spsel=6144 large=false dbl=false hscroll={hscroll} vscroll=0 "
            "hlock=false vlock=false shiftleft=false lineirq=false\n")


def write_cap(d, vram, lit=(), st=None):
    d.mkdir(parents=True, exist_ok=True)
    (d / "cap00001_vram.bin").write_bytes(bytes(vram))
    (d / "cap00001_nt.bin").write_bytes(bytes(vram[0x3800:0x3800 + 32 * 28 * 2]))
    (d / "cap00001_cram.bin").write_bytes(bytes(range(64)))
    (d / "cap00001_state.txt").write_text(st or state())
    screen = np.zeros((144, 160, 3), np.uint8)
    for x, y in lit:
        screen[y, x] = 255
    Image.fromarray(screen).save(d / "cap00001_screen.png")


def at(p, dx=0):
    """LCD position of tile pixel p of the 0x10b cell, shifted right by dx."""
    return CELL_X + p % 8 + dx, CELL_Y + p // 8


def gfxrun(kor_vram, lit=(), kor_state=None, orig_state=None):
    with tempfile.TemporaryDirectory() as tmp:
        o, k = Path(tmp) / "o", Path(tmp) / "k"
        write_cap(o, vram_with(title), st=orig_state)
        write_cap(k, kor_vram, lit, kor_state)
        return quiet(gfxcheck.main, [str(o), str(k), "1", "--rom", str(ROM)])


allowed, resident = gfxcheck.allowed_pixels(gfxcheck.mask_tiles(rom), vram_with(title))
check("catalog fact: tile 0x10b (0,7) is protected", 0x10B in allowed and PROTECTED not in allowed[0x10B])
check("resident targets come from the original VRAM", set(GIDS) <= resident, str(resident))
check("nothing is allowed when the asset is not resident", gfxcheck.allowed_pixels(gfxcheck.mask_tiles(rom), bytes(0x4000))[0] == {})
OK_PX = min(allowed[0x10B])
good = vram_with(built)
code, log = gfxrun(good, [at(OK_PX)])
check("gfxcheck: built title pixels + screen change on a mask pixel pass", code == 0 and "PASS" in log, log)

bad = bytearray(good)
row = 0x2000 + 32 * (0x10B - 0x100) + 4 * (PROTECTED // 8)
bad[row] ^= 0x80 >> (PROTECTED % 8)                                    # flip bit plane 0 of pixel (0,7)
code, log = gfxrun(bad, [at(OK_PX)])
check("gfxcheck: protected VRAM pixel in a translated tile fails", code == 1 and "tile 0x10b: 1 protected" in log, log)

bad = bytearray(good)
bad[32 * 0x150] ^= 0x01                                                # tile 0x150 is outside both masks
code, log = gfxrun(bad)
check("gfxcheck: pixel of an untouched tile fails", code == 1 and "tile 0x150" in log, log)

code, log = gfxrun(good, [at(PROTECTED)])
check("gfxcheck: screen change on a protected pixel fails", code == 1 and "screen pixel" in log, log)

code, log = gfxrun(good, [at(OK_PX)], kor_state=state(8), orig_state=state(8))
check("gfxcheck: scroll moves the allowed area (unscrolled position fails)", code == 1 and "screen pixel" in log, log)
code, log = gfxrun(good, [at(OK_PX, 8)], kor_state=state(8), orig_state=state(8))
check("gfxcheck: scroll moves the allowed area (scrolled position passes)", code == 0, log)

code, log = gfxrun(good, kor_state=state(8))
check("gfxcheck: different scroll is not comparable", code == 1 and "NOT COMPARABLE state hscroll" in log, log)
code, log = gfxrun(good, kor_state="frame=1 nt=14336 sat=16128 spsel=6144 large=false dbl=false\n")
check("gfxcheck: capture without scroll state is rejected", code != 0 and "recapture" in log, log)

# --- runcap: invocation-owned capture dir (B3) ----------------------------------------------------
name = "t11_selftest"
stale = runcap.QA8 / name / "cap00100_vram.bin"
stale.parent.mkdir(parents=True, exist_ok=True)
stale.write_bytes(b"stale")
code, log = quiet(runcap.main, ["--rom", str(ROM), "--name", name, "--frames", "10", "--input", str(runcap.QA8 / "no_such_input.txt")])
check("runcap: failed run exits nonzero", code not in (0, None), log)
check("runcap: stale capture removed before the run", not stale.exists())
code, log = quiet(runcap.fresh_out, "../escape")
check("runcap: --name with a path is rejected", code not in (0, None) and "plain directory name" in str(code))
shutil.rmtree(runcap.QA8 / name, ignore_errors=True)

# --- speedcheck (B3) --------------------------------------------------------------------------------
real_run, real_check = speedcheck.run_flow, speedcheck.check_flow
speedcheck.run_flow = lambda *a: 1
speedcheck.check_flow = lambda *a: failures.append("speedcheck read captures after a failed run") or []
code, log = quiet(speedcheck.main, ["--rom", str(ROM)])
check("speedcheck: failed emulator run stops with exit 1", code == 1 and "stopped" in log, log)
speedcheck.run_flow = lambda *a: 0
speedcheck.check_flow = lambda rom_, out, caps: [(c, 0, "OK", "") for c in caps[1:]] + [(caps[0], 0, "NG", "differs")]
code, log = quiet(speedcheck.main, ["--rom", str(ROM)])
check("speedcheck: any NG exits 1", code == 1 and "NG" in log, log)
speedcheck.run_flow, speedcheck.check_flow = real_run, real_check
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "events.txt").write_text("f=500 text end\n")
    res = speedcheck.check_flow(rom, Path(tmp), [100])
    check("speedcheck: capture without a renderer entry is NG", res == [(100, None, "NG", "no renderer entry before this frame")])

# --- run_rounds.sh collects every child's status (B3) -------------------------------------------------
r = subprocess.run(["bash", str(QA / "run_rounds.sh"), "t11selftest"], capture_output=True, text=True)
check("run_rounds: failed children give exit 1 and are listed", r.returncode == 1
      and "FAILED runs: rt11selftest_orig rt11selftest_kor" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
for n in ("rt11selftest_orig", "rt11selftest_kor"):
    shutil.rmtree(runcap.QA8 / n, ignore_errors=True)

# --- report writers do not overwrite each other (B4) --------------------------------------------------
for order in (("strings", "sheet"), ("sheet", "strings")):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "index.json").write_text('{"items": ["manual"]}\n')
        for who in order:
            if who == "strings":
                dump_all_strings.write_report(d, {"ok": 225})
            else:
                sheet_check.write_report(d, {"pass": True})
        files = {p.name: json.loads(p.read_text()) for p in d.glob("*.json")}
        check(f"reports kept in order {order}", files == {"index.json": {"items": ["manual"]},
                                                          "strings.json": {"ok": 225}, "font_sheet.json": {"pass": True}}, str(files))

print(f"{len(failures)} failure(s)" if failures else "PASS")
sys.exit(1 if failures else 0)
