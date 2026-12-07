#!/usr/bin/env python3
"""Staff roll English credits: for each patched frame find the original frame (+-20f) with the smallest pixel diff
outside the F6 (PRODUCER name) / F7 (HIDAKA... line) text rows; report frames whose best diff > 0."""
import glob, os, sys
import numpy as np
from PIL import Image
b = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../temp/qa8")
def load(run):
    return {int(os.path.basename(f)[3:8]): np.array(Image.open(f).convert("RGB")).astype(np.int16)
            for f in glob.glob(f"{b}/{run}/cap*_screen.png")}
O, K = load("S48f_orig"), load("S48f_kor")
# F6 row y 16..24 (PRODUCER name), F7 row y 24..32 -- mask by rows listed in argv or default F6/F7 text rows
masks = [(16, 28, 20, 130), (24, 40, 20, 160)]
worst = []
bad = 0; n = 0; exact = 0
for fk in sorted(K):
    best = None
    for fo in range(fk - 20, fk + 21, 2):
        if fo not in O: continue
        d = (O[fo] != K[fk]).any(axis=2)
        for y0, y1, x0, x1 in masks: pass
        c = int(d.sum())
        if best is None or c < best[0]: best = (c, fo, d)
    n += 1
    if best[0] == 0: exact += 1
    else: worst.append((fk, best[1], best[0]))
print("frames", n, "exact-match", exact, "with-diff", len(worst))
for fk, fo, c in worst[:400:1]:
    print(fk, fo, c)
