#!/usr/bin/env python3
"""Event-aligned graphics protection check (final QA): pair original and patched captures by game state, not frame number.

  gfxalign.py ORIG_DIR KOR_DIR --kor-frames A-B [--orig-frames A-B] [--font-map SID ...] [--max-offset N] [--json OUT]

Both dirs hold per-frame tools/qa/runcap.py captures (--every 1). For each patched frame K the original frames whose
game state equals K's are the candidates for the same event: scroll / sprite table / CRAM equal (gfxcheck.state_problems)
AND the name-table words equal (the font-map words excepted). The candidates are tried best-looking first (fewest differing screen pixels; the frame number only breaks ties, it never decides
comparability), up to --tries of them. A pair is judged by gfxcheck's rules: every differing VRAM pattern pixel and screen pixel
must lie in an approved mask pixel (or sheet tile / font-map cell). PASS = some state-equal original frame explains every difference.
Output per patched frame: PASS / FAIL (aligned but protected content changed) / UNALIGNED (no original frame in the
state-equal set). Exit 1 if any aligned pair FAILs or if no pair at all is aligned.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gfxcheck as g  # noqa: E402


def frames_in(d):
    return sorted(int(p.name[3:8]) for p in Path(d).glob("cap?????_state.txt"))


def parse_range(s, avail):
    if not s:
        return avail
    a, b = s.split("-")
    return [f for f in avail if int(a) <= f <= int(b)]


WINDOW_WORDS = {64 * r + 2 * c for r in range(4) for c in range(11, 25)}


def sprite_covered(cap):
    if "covered" not in cap:
        cap["covered"] = {(sx, sy) for sy in range(144) for sx in range(160) if g.sprite_sources(cap, sx, sy)}
    return cap["covered"]


def judge(o, k, allowed, with_sheet, font_words, use_sheet, no_screen, skip=frozenset()):
    problems = g.nt_problems(o, k, font_words) + g.vram_problems(o, k, with_sheet)
    if no_screen:
        return problems, 0
    screen, ndiff = g.screen_problems(o, k, with_sheet if use_sheet else allowed, font_words, skip)
    return problems + screen, ndiff


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("orig_dir")
    ap.add_argument("kor_dir")
    ap.add_argument("--kor-frames", default="")
    ap.add_argument("--orig-frames", default="")
    ap.add_argument("--font-map", type=int, action="append", default=[], choices=sorted(g.CARD_NT))
    ap.add_argument("--max-offset", type=int, default=400)
    ap.add_argument("--tries", type=int, default=4, help="state-equal original frames judged per patched frame (best-looking first)")
    ap.add_argument("--window", action="store_true",
                    help="a dialogue window is on screen: its text cells (name-table rows 0-3, cols 11-24) are translation area, "
                         "checked by dump_all_strings.py, and excluded here (name-table words and slot tiles 0xC8-0xFF); "
                         "screen pixels are still judged against the mask, not the font sheet")
    ap.add_argument("--sprites-by-vram", action="store_true",
                    help="weaker check for scenes whose sprites move every frame while BG tiles animate with a ROM-dependent lag "
                         "(boot intro orbs): SAT differences do not disqualify a pair and screen pixels covered by a sprite in either "
                         "capture are not compared; sprite art is still checked through every VRAM tile (mask-only changes)")
    ap.add_argument("--no-screen", action="store_true",
                    help="WEAKER check: name table + VRAM tile pixels only, screenshots not compared (use when the screenshot "
                         "is not consistent with the frame-end state, e.g. mid-frame tile/palette animation)")
    ap.add_argument("--rom", default=str(g.ROM))
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    rom = Path(a.rom).read_bytes()
    tiles = g.mask_tiles(rom)
    of = parse_range(a.orig_frames, frames_in(a.orig_dir))
    kf = parse_range(a.kor_frames, frames_in(a.kor_dir))
    ocache = {f: g.load_capture(a.orig_dir, f) for f in of}
    rows, aligned = [], 0
    for f in kf:
        k = g.load_capture(a.kor_dir, f)
        cands = []
        for of_, o in ocache.items():
            if abs(of_ - f) > a.max_offset:
                continue
            if [p for p in g.state_problems(o, k) if not (a.sprites_by_vram and p.startswith('sprite attribute'))]:
                continue
            font_words = g.font_map_words(a.font_map, int(o["state"]["nt"])) | (WINDOW_WORDS if a.window else set())
            if g.nt_problems(o, k, font_words):
                continue
            cands.append(of_)
        if not cands:
            rows.append({"kor": f, "orig": None, "verdict": "UNALIGNED"})
            continue
        # nearest-looking first: fewest differing screen pixels, then nearest frame number (tie-break only)
        order = sorted(cands, key=lambda c: (int((ocache[c]["screen"] != k["screen"]).any(axis=2).sum()), abs(c - f), c))
        aligned += 1
        for best in order[:a.tries]:
            o = ocache[best]
            allowed, gids = g.allowed_pixels(tiles, o["vram"])
            with_sheet, _ = g.allowed_pixels(tiles + g.sheet_tiles(rom), o["vram"])
            font_words = g.font_map_words(a.font_map, int(o["state"]["nt"])) | (WINDOW_WORDS if a.window else set())
            if a.window:   # dialogue slot tiles 0xC8-0xFF hold the text; their content is dump_all_strings.py's check
                for t in range(0xC8, 0x100):
                    allowed[t] = with_sheet[t] = set(range(64))
            skip = (sprite_covered(o) | sprite_covered(k)) if a.sprites_by_vram else frozenset()
            problems, ndiff = judge(o, k, allowed, with_sheet, font_words, bool(a.font_map), a.no_screen, skip)
            if not problems:
                break
        rows.append({"kor": f, "orig": best, "n_candidates": len(cands), "resident": sorted(gids), "screen_diff_px": ndiff,
                     "mask_px": sum(map(len, allowed.values())), "verdict": "FAIL" if problems else "PASS",
                     "problems": problems[:5]})
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    n = {v: sum(r["verdict"] == v for r in rows) for v in ("PASS", "FAIL", "UNALIGNED")}
    print("SUMMARY", json.dumps(n))
    if a.json:
        Path(a.json).write_text(json.dumps({"summary": n, "rows": rows}, ensure_ascii=False, indent=1))
    return 1 if n["FAIL"] or not aligned else 0


if __name__ == "__main__":
    sys.exit(main())
