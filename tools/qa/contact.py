#!/usr/bin/env python3
"""contact.py out.png dir [--from F --to F --step N --cols C --scale S]: labeled contact sheet of dir/cap<frame>_screen.png"""
import sys, re, glob, os, argparse
from PIL import Image, ImageDraw
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("dir")
ap.add_argument("--from", dest="a", type=int, default=0); ap.add_argument("--to", type=int, default=10**9)
ap.add_argument("--step", type=int, default=1); ap.add_argument("--cols", type=int, default=8); ap.add_argument("--scale", type=float, default=1)
ap.add_argument("--frames", default=""); ap.add_argument("--pat", default="cap{f:05d}_screen.png", help="file pattern; glob with {f}->* ; also scr_f{f}.png")
a = ap.parse_args()
rx = re.compile(re.escape(a.pat).replace(re.escape("{f:05d}"), r"(\d+)").replace(re.escape("{f}"), r"(\d+)"))
fs = sorted(int(m.group(1)) for m in (rx.fullmatch(n) for n in os.listdir(a.dir)) if m)
if a.frames: fs = [int(x) for x in a.frames.split(",")]
else: fs = [f for f in fs if a.a <= f <= a.to][::a.step]
W, H = int(160 * a.scale), int(144 * a.scale)
rows = (len(fs) + a.cols - 1) // a.cols
S = Image.new("RGB", (a.cols * (W + 2), rows * (H + 12)), (30, 30, 30)); d = ImageDraw.Draw(S)
for i, f in enumerate(fs):
    x, y = (i % a.cols) * (W + 2), (i // a.cols) * (H + 12)
    im = Image.open(os.path.join(a.dir, a.pat.format(f=f))).convert("RGB").resize((W, H), Image.NEAREST)
    S.paste(im, (x, y + 12)); d.text((x + 2, y), str(f), fill=(255, 255, 0))
S.save(a.out); print(len(fs), "frames", S.size)
