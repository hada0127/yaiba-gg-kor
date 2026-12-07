#!/usr/bin/env python3
"""Contact sheets of the dialogue-window strip of every qa/evidence/<sha>/sid_*.png (for visual review)."""
import sys, glob, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(d, "sid_*.png")), key=lambda p: int(os.path.basename(p).split("_id")[1][:2], 16))
os.makedirs(out, exist_ok=True)
Z, W, H, LAB, PER = 3, 160, 40, 12, 20
for n in range(0, len(files), PER):
    chunk = files[n:n + PER]
    sheet = Image.new("RGB", (2 * W * Z + 6, 10 * (H * Z + LAB)), (40, 40, 40))
    dr = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        im = Image.open(f).convert("RGB").crop((0, 0, W, H)).resize((W * Z, H * Z), Image.NEAREST)
        x, y = (i % 2) * (W * Z + 6), (i // 2) * (H * Z + LAB)
        sheet.paste(im, (x, y + LAB))
        dr.text((x + 2, y), os.path.basename(f)[:-4], fill=(255, 255, 0))
    sheet.save(os.path.join(out, f"sheet_{n // PER:02d}.png"))
print(len(files), "->", out)
