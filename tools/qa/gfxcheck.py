#!/usr/bin/env python3
"""Graphics protection check for one screen (plan section 6, replaces the T8 protect.py heuristic).

  gfxcheck.py ORIG_DIR KOR_DIR FRAME [--font-map SID ...] [--rom ORIGINAL_ROM]

ORIG_DIR / KOR_DIR are tools/qa/runcap.py capture dirs of the original and the patched ROM with the
same input; FRAME selects cap<FRAME>_{vram.bin,nt.bin,cram.bin,state.txt,screen.png} (tools/qa/cap.lua,
state with scroll, written since T11).

The permission boundary comes only from approved data, never from the observed difference:
  allowed pixels  the approved masks gfx/<gid>.mask.png of the catalog targets, mapped to VRAM tile
                  pixels through the catalog tilemap / VRAM destination (tools/gfx.py cells), for each
                  target tile that is resident in the ORIGINAL capture (its VRAM tile bytes equal the
                  asset's original tile; assets of earlier scenes stay in VRAM). The patched capture
                  never widens the boundary.
  font sheet      tiles 0x95-0xCB (addendum B: the font-text sheet, dialogue slots 0xC8-0xCB) may differ
                  in VRAM where the original capture holds the original sheet tile (same residency rule);
                  tools/qa/sheet_check.py checks their content. On screen they count only with --font-map.
  --font-map SID  a round-card subtitle (sid 195-198) is shown: the sheet tiles and the map's name-table
                  words at its known placement are allowed on screen
Checks (each must hold, else exit 1):
  state   scroll, scroll locks, sprite table / pattern base / size, CRAM and the SAT equal in both runs
          (else NOT COMPARABLE: the two runs are not at the same point)
  nt      name-table words equal, except the --font-map words
  vram    every differing pattern pixel is an allowed pixel or a font-sheet tile pixel
  screen  every differing screen pixel maps, through the captured scroll / name table / SAT, to an
          allowed tile pixel (background or a covering sprite) or a --font-map cell
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import gfx  # noqa: E402
import rle_planar  # noqa: E402
import sheet  # noqa: E402
from extract import F_ITEMS  # noqa: E402

ROM = TOOLS.parent / "original" / "Kenyuu Densetsu Yaiba (Japan).gg"
SHEET_TILE = 0x95            # first VRAM tile of the font-text sheet
CARD_NT = {195: 0x3A5A, 196: 0x3A54, 197: 0x3A5A, 198: 0x3A56}   # sheet_check.SCENARIOS, docs/text-engine.md F1-F4
STATE_KEYS = ("nt", "sat", "spsel", "large", "dbl", "hscroll", "vscroll", "hlock", "vlock", "shiftleft")
GG_X, GG_Y = 48, 24          # Game Gear LCD = SMS screen x 48-207, y 24-167
NT_SIZE = 32 * 28 * 2


def sat_base(state):
    """Sprite attribute table address: mode 4 ignores bit 7 (Mesen reports e.g. 0x3F80 for 0x3F00)."""
    return int(state["sat"]) & 0x3F00


def load_capture(d, frame):
    p = Path(d) / f"cap{frame:05d}_"
    state = dict(kv.split("=") for kv in Path(f"{p}state.txt").read_text().split())
    missing = [k for k in STATE_KEYS if k not in state]
    if missing:
        raise SystemExit(f"{p}state.txt has no {missing} (captured before T11 cap.lua): recapture")
    return {"vram": Path(f"{p}vram.bin").read_bytes(), "nt": Path(f"{p}nt.bin").read_bytes(),
            "cram": Path(f"{p}cram.bin").read_bytes(), "state": state,
            "screen": np.array(Image.open(f"{p}screen.png").convert("RGB"))}


def mask_tiles(rom):
    """[(gid, VRAM tile, original tile bytes, mask pixel indices y*8+x)] of every catalog target tile under a mask."""
    out = []
    for row in gfx.load_catalog().values():
        if row["class"] != "target":
            continue
        data, _, _ = rle_planar.decode(rom, gfx.asset_offset(row))
        w, h, cells = gfx.cells(rom, row, len(data) // 32)
        mask = gfx.load_layer(gfx.GFX_DIR / f"{row['gid']}.mask.png", (w * 8, h * 8), "mask")
        pixels = {}
        for cx, cy, t, hf, vf in cells:
            pixels.setdefault(t, set()).update(i for i in range(64) if mask[gfx.cell_index(cx, cy, w, i % 8, i // 8, hf, vf)])
        base = gfx.vram_base_tile(row)
        out += [(row["gid"], base + t, data[32 * t:32 * t + 32], px) for t, px in pixels.items() if px]
    return out


def sheet_tiles(rom):
    """Mask-tile entries for the original font-text sheet: every pixel of a resident sheet tile may change."""
    data, _, _ = rle_planar.decode(rom, sheet.STREAM, sheet.SIZE)
    return [("font-sheet", SHEET_TILE + i, data[32 * i:32 * i + 32], set(range(64))) for i in range(sheet.TILES)]


def allowed_pixels(tiles, orig_vram):
    """({VRAM tile: allowed pixel indices}, resident gids) for the mask tiles resident in the original VRAM."""
    allowed, gids = {}, set()
    for gid, t, original, px in tiles:
        if orig_vram[32 * t:32 * t + 32] == original:
            allowed.setdefault(t, set()).update(px)
            gids.add(gid)
    return allowed, gids


def font_map_words(sids, nt_base):
    """Name-table byte offsets (from nt_base) of the given round-card maps."""
    geometry = {sid: (cols, nrows) for sid, _, cols, nrows, *_ in F_ITEMS}
    words = set()
    for sid in sids:
        cols, nrows = geometry[sid]
        words |= {CARD_NT[sid] - nt_base + 0x40 * r + 2 * c for r in range(nrows) for c in range(cols)}
    return words


def state_problems(o, k):
    out = [f"state {key}: {o['state'][key]} != {k['state'][key]}" for key in STATE_KEYS
           if o["state"][key] != k["state"][key]]
    if o["state"].get("lineirq") == "true" or k["state"].get("lineirq") == "true":
        out.append("line interrupt enabled: per-line scroll is not captured")
    if o["state"]["dbl"] == "true":
        out.append("zoomed sprites are not supported")
    if o["cram"] != k["cram"]:
        out.append("CRAM differs")
    sat = sat_base(o["state"])
    if o["vram"][sat:sat + 0x40] != k["vram"][sat:sat + 0x40] or o["vram"][sat + 0x80:sat + 0x100] != k["vram"][sat + 0x80:sat + 0x100]:
        out.append("sprite attribute table differs")
    return out


def nt_problems(o, k, font_words):
    return [f"name-table word {i:#05x}: {o['nt'][i:i + 2].hex()} != {k['nt'][i:i + 2].hex()}"
            for i in range(0, NT_SIZE, 2) if o["nt"][i:i + 2] != k["nt"][i:i + 2] and i not in font_words]


def vram_problems(o, k, allowed):
    """Differing pattern pixels outside the allowed set (name table and SAT excluded)."""
    st = o["state"]
    skip = set(range(int(st["nt"]) // 32, (int(st["nt"]) + NT_SIZE + 31) // 32)) | set(range(sat_base(st) // 32, sat_base(st) // 32 + 8))
    out = []
    for t in range(0x200):
        if t in skip or o["vram"][32 * t:32 * t + 32] == k["vram"][32 * t:32 * t + 32]:
            continue
        a, b = gfx.tile_pixels(o["vram"], t), gfx.tile_pixels(k["vram"], t)
        bad = [i for i in range(64) if a[i] != b[i] and i not in allowed.get(t, ())]
        if bad:
            out.append(f"tile {t:#x}: {len(bad)} protected pixel(s) changed, first (x={bad[0] % 8}, y={bad[0] // 8})")
    return out


def bg_source(cap, sx, sy):
    """(name-table byte offset, tile, tile pixel index) shown by the background at LCD pixel (sx, sy)."""
    st, nt = cap["state"], cap["nt"]
    x, y = sx + GG_X, sy + GG_Y
    h = 0 if st["hlock"] == "true" and y < 16 else int(st["hscroll"])
    v = 0 if st["vlock"] == "true" and x >= 192 else int(st["vscroll"])
    bx, by = (x - h) % 256, (y + v) % 224
    off = 2 * (32 * (by // 8) + bx // 8)
    lo, hi = nt[off], nt[off + 1]
    px, py = bx % 8, by % 8
    px, py = (7 - px if hi & 2 else px), (7 - py if hi & 4 else py)
    return off, (hi & 1) << 8 | lo, py * 8 + px


def sprite_sources(cap, sx, sy):
    """[(tile, tile pixel index)] of every sprite covering LCD pixel (sx, sy)."""
    st, vram = cap["state"], cap["vram"]
    sat, base = sat_base(st), (int(st["spsel"]) & 0x2000) // 32
    height = 16 if st["large"] == "true" else 8
    x, y = sx + GG_X, sy + GG_Y
    out = []
    for i in range(64):
        top = vram[sat + i]
        if top == 0xD0:
            break
        top = (top + 1) % 256
        left = vram[sat + 0x80 + 2 * i] - (8 if st["shiftleft"] == "true" else 0)
        n = vram[sat + 0x81 + 2 * i] & (0xFE if height == 16 else 0xFF)
        dy, dx = (y - top) % 256, x - left
        if dy < height and 0 <= dx < 8:
            out.append((base + n + dy // 8, (dy % 8) * 8 + dx))
    return out


def explained(cap, sx, sy, allowed, font_words):
    """True if LCD pixel (sx, sy) of this capture shows an allowed tile pixel or a --font-map cell."""
    off, t, p = bg_source(cap, sx, sy)
    if off in font_words:
        return True
    return any(p in allowed.get(t, ()) for t, p in [(t, p)] + sprite_sources(cap, sx, sy))


def screen_problems(o, k, allowed, font_words, skip=frozenset()):
    diff = (o["screen"] != k["screen"]).any(axis=2)
    out = [f"screen pixel (x={sx}, y={sy}) changed outside the allowed pixels"
           for sy, sx in zip(*np.nonzero(diff))
           if (sx, sy) not in skip and not any(explained(cap, sx, sy, allowed, font_words) for cap in (o, k))]
    return out, int(diff.sum())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("orig_dir")
    ap.add_argument("kor_dir")
    ap.add_argument("frame", type=int)
    ap.add_argument("--font-map", type=int, action="append", default=[], choices=sorted(CARD_NT))
    ap.add_argument("--rom", default=str(ROM), help="original ROM (catalog tilemaps)")
    a = ap.parse_args(argv)
    o, k = load_capture(a.orig_dir, a.frame), load_capture(a.kor_dir, a.frame)
    rom = Path(a.rom).read_bytes()
    tiles = mask_tiles(rom)
    allowed, gids = allowed_pixels(tiles, o["vram"])
    with_sheet, _ = allowed_pixels(tiles + sheet_tiles(rom), o["vram"])
    font_words = font_map_words(a.font_map, int(o["state"]["nt"]))
    problems = state_problems(o, k)
    if problems:
        print("\n".join(f"NOT COMPARABLE {p}" for p in problems))
        return 1
    problems = nt_problems(o, k, font_words) + vram_problems(o, k, with_sheet)
    screen, ndiff = screen_problems(o, k, with_sheet if a.font_map else allowed, font_words)
    problems += screen[:20] + ([f"... {len(screen) - 20} more screen pixels"] if len(screen) > 20 else [])
    for p in problems:
        print(f"FAIL {p}")
    print(f"frame {a.frame}: resident targets {','.join(sorted(gids)) or '-'}; screen diff {ndiff} px, mask pixels "
          f"{sum(map(len, allowed.values()))} in {len(allowed)} tiles -> {'FAIL' if problems else 'PASS'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
