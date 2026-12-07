#!/usr/bin/env python3
"""vramdiff.py run:frame ... : original vs patched VRAM tile diff / name-table / CRAM / pixel / SAT diff for temp/qa8/F_<run>_{orig,kor}."""
import sys, os
import numpy as np
from PIL import Image
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../temp/qa8")
def rng(ts):
    ts = sorted(ts); out = []
    for t in ts:
        if out and t == out[-1][1] + 1: out[-1][1] = t
        else: out.append([t, t])
    return ",".join(f"{a:#x}" if a == b else f"{a:#x}-{b:#x}" for a, b in out)
for s in sys.argv[1:]:
    run, fr = s.split(":"); P = lambda suf, n: f"{base}/F_{run}_{suf}/cap{int(fr):05d}_{n}"
    v = [open(P(x, "vram.bin"), "rb").read() for x in ("orig", "kor")]
    tiles = [t for t in range(0x3800 // 32) if v[0][32 * t:32 * t + 32] != v[1][32 * t:32 * t + 32]]
    nt = [open(P(x, "nt.bin"), "rb").read() for x in ("orig", "kor")]
    ntd = sum(1 for i in range(0, len(nt[0]), 2) if nt[0][i:i + 2] != nt[1][i:i + 2])
    cr = [open(P(x, "cram.bin"), "rb").read() for x in ("orig", "kor")]
    a, b = (np.array(Image.open(P(x, "screen.png")).convert("RGB")).astype(int) for x in ("orig", "kor"))
    d = (a != b).any(axis=2)
    sat = [v[i][0x3F00:0x3F40] + v[i][0x3F80:0x4000] for i in (0, 1)]
    print(f"{s}: tiles_diff={len(tiles)} [{rng(tiles)}] nt_words_diff={ntd} cram_diff={sum(x!=y for x,y in zip(*cr))} px_diff={int(d.sum())} sat_same={sat[0]==sat[1]}")
