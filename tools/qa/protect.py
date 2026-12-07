#!/usr/bin/env python3
"""protect.py run:frame ... : every differing screen pixel (original vs patched, temp/qa8/F_<run>_*) must sit in an 8x8 cell whose name-table tile
(either ROM) is a VRAM tile that differs between the ROMs (a planned graphic/font-sheet tile). Reports pixels outside such cells (= protected content changed)."""
import sys, os
import numpy as np
from PIL import Image
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../temp/qa8")
for s in sys.argv[1:]:
    run, fr = s.split(":"); P = lambda suf, n: f"{base}/F_{run}_{suf}/cap{int(fr):05d}_{n}"
    v = [open(P(x, "vram.bin"), "rb").read() for x in ("orig", "kor")]
    dt = {t for t in range(0x3800 // 32) if v[0][32 * t:32 * t + 32] != v[1][32 * t:32 * t + 32]}
    nt = [open(P(x, "nt.bin"), "rb").read() for x in ("orig", "kor")]
    st = [dict(l.split("=") for l in open(P(x, "state.txt")).read().split()) for x in ("orig", "kor")]
    a, b = (np.array(Image.open(P(x, "screen.png")).convert("RGB")).astype(int) for x in ("orig", "kor"))
    d = (a != b).any(axis=2); ys, xs = np.nonzero(d)
    boxes = []                         # sprites whose pattern tile is a changed tile (GG viewport = sprite x-48, y+1-24)
    for k in (0, 1):
        for i in range(64):
            yy = v[k][0x3F00 + i]
            if yy == 0xD0: break
            if yy < 0xC0 and v[k][0x3F80 + 2 * i + 1] in dt: boxes.append((v[k][0x3F80 + 2 * i] - 48, yy + 1 - 24))
    def inbox(x, y): return any(bx <= x < bx + 8 and by <= y < by + 8 for bx, by in boxes)
    best = None
    for c0 in range(0, 32):           # GG viewport start in the name table: the scroll is unknown, so take the alignment that explains the most
        for r0 in range(0, 28):
            out = 0; cells = set()
            for y, x in zip(ys, xs):
                c, r = (x // 8 + c0) % 32, (y // 8 + r0) % 28
                ok = any((nt[k][2 * (32 * r + c)] | (nt[k][2 * (32 * r + c) + 1] & 1) << 8) in dt for k in (0, 1))
                if inbox(x, y): ok = True
                if ok: cells.add((c, r))
                else: out += 1
            if best is None or out < best[0]: best = (out, len(cells), c0, r0)
    print(f"{s}: diff_px={int(d.sum())} outside_planned_tiles={best[0]} planned_cells={best[1]} (viewport col0={best[2]} row0={best[3]})")
