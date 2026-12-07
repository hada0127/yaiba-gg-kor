#!/usr/bin/env python3
"""Staff roll: for each patched frame (temp/qa8/S48f_kor) find the original frame (+-20f, S48f_orig) with the smallest
whole-screen pixel diff (nothing masked, F6/F7 rows included); report frames whose best diff > 0."""
import glob, os, sys
import numpy as np
from PIL import Image
b = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../temp/qa8")
def load(run):
    return {int(os.path.basename(f)[3:8]): np.array(Image.open(f).convert("RGB")).astype(np.int16)
            for f in glob.glob(f"{b}/{run}/cap*_screen.png")}
O, K = load("S48f_orig"), load("S48f_kor")
worst = []
bad = 0; n = 0; exact = 0
for fk in sorted(K):
    best = None
    for fo in range(fk - 20, fk + 21, 2):
        if fo not in O: continue
        c = int((O[fo] != K[fk]).any(axis=2).sum())
        if best is None or c < best[0]: best = (c, fo)
    n += 1
    if best[0] == 0: exact += 1
    else: worst.append((fk, best[1], best[0]))
print("frames", n, "exact-match", exact, "with-diff", len(worst))
for fk, fo, c in worst[:400:1]:
    print(fk, fo, c)
