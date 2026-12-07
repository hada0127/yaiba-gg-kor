#!/usr/bin/env python3
"""Render a Game Gear VRAM dump (from tools/emu/run.py) to PNG for inspection.

  vramview.py <capture_dir>          -> <dir>/tiles.png (512 tiles, palette 0 and 1)
                                        <dir>/nametable.png (32x28 map, tile numbers in tilemap.txt)
Inputs: vram.bin (16KB), cram.bin (64B), nametable.bin (32x28 words). Output stays in the capture dir.
"""
import sys
from pathlib import Path

from PIL import Image


def palette(cram, n):
    out = []
    for i in range(16):
        lo, hi = cram[(n * 16 + i) * 2], cram[(n * 16 + i) * 2 + 1]
        out.append(((lo & 15) * 17, (lo >> 4) * 17, (hi & 15) * 17))
    return out


def tile_pixels(vram, t):
    rows = []
    for y in range(8):
        p = vram[t * 32 + y * 4: t * 32 + y * 4 + 4]
        rows.append([sum(((p[b] >> (7 - x)) & 1) << b for b in range(4)) for x in range(8)])
    return rows


def draw_tile(img, vram, pal, t, ox, oy, hflip=False, vflip=False):
    px = tile_pixels(vram, t)
    for y in range(8):
        for x in range(8):
            c = px[7 - y if vflip else y][7 - x if hflip else x]
            img.putpixel((ox + x, oy + y), pal[c])


def main():
    d = Path(sys.argv[1])
    vram, cram = (d / "vram.bin").read_bytes(), (d / "cram.bin").read_bytes()
    pals = [palette(cram, 0), palette(cram, 1)]
    sheet = Image.new("RGB", (32 * 9, 16 * 9 * 2))
    for p in range(2):
        for t in range(512):
            draw_tile(sheet, vram, pals[p], t, (t % 32) * 9, (p * 16 + t // 32) * 9)
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(d / "tiles.png")

    nt = (d / "nametable.bin").read_bytes()
    img = Image.new("RGB", (256, 224))
    lines = []
    for r in range(28):
        row = []
        for c in range(32):
            w = nt[(r * 32 + c) * 2] | nt[(r * 32 + c) * 2 + 1] << 8
            draw_tile(img, vram, pals[(w >> 11) & 1], w & 0x1ff, c * 8, r * 8, bool(w & 0x200), bool(w & 0x400))
            row.append(f"{w & 0x1ff:03x}{'p' if w & 0x800 else ' '}")
        lines.append(f"{r:2d}: " + " ".join(row))
    img.resize((768, 672), Image.NEAREST).save(d / "nametable.png")
    (d / "tilemap.txt").write_text("\n".join(lines) + "\n")
    print(f"wrote {d}/tiles.png nametable.png tilemap.txt")


if __name__ == "__main__":
    main()
