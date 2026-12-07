#!/usr/bin/env python3
"""pairsheet.py out.png run:frame [run:frame...]  -> rows of original | patched | diff(red) from temp/qa8/<run>_orig|_kor/cap<frame>_screen.png"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../temp/qa8")
out, specs = sys.argv[1], sys.argv[2:]
Z = 2
sheet = Image.new("RGB", (3 * 160 * Z + 8, len(specs) * (144 * Z + 12)), (30, 30, 30))
dr = ImageDraw.Draw(sheet)
for i, s in enumerate(specs):
    run, fr = s.split(":"); y = i * (144 * Z + 12)
    ims = []
    for suf in ("orig", "kor"):
        ims.append(Image.open(f"{base}/{run}_{suf}/cap{int(fr):05d}_screen.png").convert("RGB"))
    a, b = (np.array(x).astype(int) for x in ims)
    d = (a != b).any(axis=2)
    dimg = np.zeros(a.shape, dtype=np.uint8); dimg[..., 0] = d * 255; dimg[..., 1] = (~d) * 40
    for j, im in enumerate(ims + [Image.fromarray(dimg)]):
        sheet.paste(im.resize((160 * Z, 144 * Z), Image.NEAREST), (j * (160 * Z + 4), y + 12))
    dr.text((2, y), f"{s}  orig | kor | diff({int(d.sum())}px)", fill=(255, 255, 0))
sheet.save(out)
