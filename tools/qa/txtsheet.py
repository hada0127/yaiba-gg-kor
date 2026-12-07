#!/usr/bin/env python3
"""txtsheet.py OUTPREFIX GLOBDIR... : sheets (6 per row x 3 rows, 2x) of the first txt_<id>_f*.png per (id) across given shot dirs, labeled run/id."""
import sys, glob, os
from PIL import Image, ImageDraw
pre, dirs = sys.argv[1], sys.argv[2:]
seen, items = set(), []
for d in dirs:
    for f in sorted(glob.glob(os.path.join(d, "txt_*.png"))):
        i = os.path.basename(f).split("_")[1]
        if i in seen: continue
        seen.add(i); items.append((f, os.path.basename(os.path.dirname(os.path.dirname(f))) + " id=" + i))
items.sort(key=lambda x: x[1].split("id=")[1])
C, R, Z = 4, 3, 2
for s in range(0, len(items), C * R):
    S = Image.new("RGB", (C * 320, R * 300), (30, 30, 30)); dr = ImageDraw.Draw(S)
    for k, (f, lab) in enumerate(items[s:s + C * R]):
        x, y = (k % C) * 320, (k // C) * 300
        S.paste(Image.open(f).convert("RGB").resize((320, 288), Image.NEAREST), (x, y + 12)); dr.text((x + 2, y), lab, fill=(255, 255, 0))
    S.save(f"{pre}_{s // (C * R):02d}.png")
print(len(items), "ids ->", (len(items) + C * R - 1) // (C * R), "sheets")
