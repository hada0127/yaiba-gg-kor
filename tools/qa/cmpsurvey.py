#!/usr/bin/env python3
"""cmpsurvey.py <name_prefix> : compare temp/qa8/<p>_orig vs <p>_kor screenshots frame by frame."""
import sys, glob, os
import numpy as np
from PIL import Image
p = sys.argv[1]; base = os.path.join(os.path.dirname(__file__), "../../temp/qa8")
fs = sorted(glob.glob(f"{base}/{p}_orig/cap*_screen.png"))
rows = []
for f in fs:
    g = f.replace("_orig/", "_kor/")
    if not os.path.exists(g): continue
    a = np.array(Image.open(f).convert("RGB")).astype(int); b = np.array(Image.open(g).convert("RGB")).astype(int)
    d = (a != b).any(axis=2)
    fr = int(os.path.basename(f)[3:8])
    rows.append((fr, int(d.sum()), int(d[40:].sum())))
print(p, "frames", len(rows), "identical", sum(1 for r in rows if r[1] == 0))
print(" ".join(f"{fr}:{t}/{lo}" for fr, t, lo in rows if t))
