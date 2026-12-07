#!/usr/bin/env python3
"""Graphics text replacement (plan v6 §2.10, §4; addendum §C "그래픽 코덱").

One job: ROM -> decode the asset -> regenerate the baseline -> composite the Korean
layer -> re-tile -> re-encode. All item facts come from data/gfx_catalog.csv (read only).

Layers (tracked, authored, no original pixels), all in the item's tilemap canvas
(tilemap width*8 x height*8 pixels):
  gfx/<gid>.mask.png  mode 1/L, nonzero = editable pixel (the lettering area)
  gfx/<gid>.ko.png    mode P, palette index per pixel, TRANSPARENT = not lettering
  gfx/<gid>.fill.png  optional, mode P, hand-drawn fill pixels for the baseline
Hash = sha256 of the canvas as one palette-index byte per pixel, row-major.
Intermediates (base/out previews, streams) go to temp/gfx/ only.

  gfx.py <rom> <gid>...   -> temp/gfx/<asset>.bin per stream, prints sizes and hashes
"""
import csv
import hashlib
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rle_planar import decode, encode

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "data" / "gfx_catalog.csv"
GFX_DIR = ROOT / "gfx"
FROZEN_DIR = ROOT / "original" / "gfx-frozen"
OUT_DIR = ROOT / "temp" / "gfx"
STORAGE = "rle_planar@0x3a0f"
TRANSPARENT = 16


class GfxError(ValueError):
    pass


def load_catalog(path=CATALOG):
    return {row["gid"]: row for row in csv.DictReader(open(path, encoding="utf-8"))}


# --- catalog fields -----------------------------------------------------------

def asset_offset(row):
    if not re.fullmatch(r"0x[0-9a-fA-F]+", row["asset_offset"]):
        raise GfxError(f"{row['gid']}: unsupported asset {row['asset_offset']!r}")
    if row["storage"] != STORAGE:
        raise GfxError(f"{row['gid']}: unsupported storage {row['storage']!r}")
    return int(row["asset_offset"], 16)


def tilemap(row):
    """(file offset or None, width, height, kind) of the item's canvas layout.
    kind "byte": 1-byte map, tile = 0x100 | byte (flags=01); "word": 2-byte map, low byte + attribute
    (bit 0 = tile bit 8, bit 1 = h-flip, bit 2 = v-flip) (flags=80); "order": no map (sprites),
    the asset's tiles in order, width per row (height from the asset size)."""
    text = row["tilemap_offset"]
    m = re.match(r"(0x[0-9a-fA-F]+) \((\d+)x(\d+) flags=(01|80)\b", text)
    if m:
        return int(m[1], 16), int(m[2]), int(m[3]), "byte" if m[4] == "01" else "word"
    m = re.match(r"asset order \((\d+) per row\)", text)
    if m:
        return None, int(m[1]), None, "order"
    raise GfxError(f"{row['gid']}: unsupported tilemap {text!r}")


def vram_base_tile(row):
    m = re.search(r"VRAM (0x[0-9a-fA-F]+)", row["consumer"])
    if not m:
        raise GfxError(f"{row['gid']}: consumer has no VRAM destination")
    return int(m[1], 16) // 32


def allowed_tiles(row):
    """VRAM tile numbers the item may change."""
    text = row["tiles"]
    if not re.fullmatch(r"0x[0-9a-fA-F]+(-0x[0-9a-fA-F]+)?(,0x[0-9a-fA-F]+(-0x[0-9a-fA-F]+)?)*", text):
        raise GfxError(f"{row['gid']}: tile list not confirmed: {text!r}")
    tiles = set()
    for part in text.split(","):
        lo, _, hi = part.partition("-")
        tiles.update(range(int(lo, 16), int(hi or lo, 16) + 1))
    return tiles


def palette_ok(row):
    if not re.fullmatch(r"\d+(;\d+)*", row["palette_ok"]):
        raise GfxError(f"{row['gid']}: palette not confirmed: {row['palette_ok']!r}")
    return {int(v) for v in row["palette_ok"].split(";")}


# --- pixels -------------------------------------------------------------------

def tile_pixels(data, t):
    """64 palette indices of tile t (4bpp planar, 32 bytes)."""
    if t < 0 or (t + 1) * 32 > len(data):
        raise GfxError(f"tile {t} outside the decoded asset ({len(data) // 32} tiles)")
    out = []
    for y in range(8):
        p = data[t * 32 + y * 4: t * 32 + y * 4 + 4]
        out += [sum(((p[b] >> (7 - x)) & 1) << b for b in range(4)) for x in range(8)]
    return out


def tile_bytes(pixels):
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            v = pixels[y * 8 + x]
            for b in range(4):
                out[y * 4 + b] |= ((v >> b) & 1) << (7 - x)
    return bytes(out)


def cells(rom, row, ntiles):
    """(w, h, [(cx, cy, asset tile index, hflip, vflip)]) for every canvas cell of the item."""
    off, w, h, kind = tilemap(row)
    base = vram_base_tile(row)
    if kind == "order":
        h = -(-ntiles // w)
        return w, h, [(i % w, i // w, i, False, False) for i in range(ntiles)]
    out = []
    for cy in range(h):
        for cx in range(w):
            if kind == "byte":
                t, attr = 0x100 | rom[off + cy * w + cx], 0
            else:
                lo, attr = rom[off + (cy * w + cx) * 2], rom[off + (cy * w + cx) * 2 + 1]
                t = (attr & 1) << 8 | lo
            out.append((cx, cy, t - base, bool(attr & 2), bool(attr & 4)))
    return w, h, out


def cell_index(cx, cy, w, x, y, hf, vf):
    """Canvas index of tile pixel (x, y) shown in cell (cx, cy) with the cell's flips."""
    return (cy * 8 + (7 - y if vf else y)) * w * 8 + cx * 8 + (7 - x if hf else x)


def render(data, cell_list, w, h):
    canvas = bytearray(w * 8 * h * 8)
    for cx, cy, t, hf, vf in cell_list:
        px = tile_pixels(data, t)
        for i in range(64):
            canvas[cell_index(cx, cy, w, i % 8, i // 8, hf, vf)] = px[i]
    return canvas


def sha(canvas):
    return hashlib.sha256(bytes(canvas)).hexdigest()


# --- layers -------------------------------------------------------------------

def load_layer(path, size, mode):
    im = Image.open(path)
    if im.size != size:
        raise GfxError(f"{path.name}: size {im.size} != canvas {size}")
    if mode == "mask":
        return [1 if v else 0 for v in im.convert("L").tobytes()]
    if im.mode != "P":
        raise GfxError(f"{path.name}: must be palette-indexed (mode P), got {im.mode}")
    return list(im.tobytes())


def baseline(row, canvas, mask, size, layer_dir):
    """Lettering-free background: fill rule over the mask, then the optional fill layer."""
    gid, rule = row["gid"], row["baseline"]
    if rule == "frozen":
        path = FROZEN_DIR / f"{gid}.base.png"
        if not path.exists() or not row["base_sha256"]:
            raise GfxError(f"{gid}: frozen baseline missing ({path}) or hash not recorded")
        base = bytearray(load_layer(path, size, "layer"))
    elif re.fullmatch(r"fill:\d+", rule):
        index = int(rule[5:])
        base = bytearray(index if m else v for v, m in zip(canvas, mask))
    else:
        raise GfxError(f"{gid}: unsupported baseline rule {rule!r}")
    fill_path = layer_dir / f"{gid}.fill.png"
    if fill_path.exists():
        for i, v in enumerate(load_layer(fill_path, size, "layer")):
            if v != TRANSPARENT:
                base[i] = v
    return base


def check_layer(name, layer, mask, allowed):
    for i, v in enumerate(layer):
        if v == TRANSPARENT:
            continue
        if not mask[i]:
            raise GfxError(f"{name}: pixel {i} outside the mask (protected area)")
        if v not in allowed:
            raise GfxError(f"{name}: palette index {v} not in {sorted(allowed)}")


# --- build --------------------------------------------------------------------

def compose_item(rom, row, data, new_tiles, owner, layer_dir):
    """Phase 1: baseline + Korean layer, cut into tiles (asset tile index -> 64 pixels) in new_tiles."""
    gid = row["gid"]
    w, h, cell_list = cells(rom, row, len(data) // 32)
    size = (w * 8, h * 8)
    allowed = palette_ok(row)
    base_tile = vram_base_tile(row)
    editable = {t - base_tile for t in allowed_tiles(row)}
    paths = {k: layer_dir / f"{gid}.{k}.png" for k in ("mask", "ko")}
    for p in paths.values():
        if not p.exists():
            raise GfxError(f"{gid}: missing layer {p}")
    mask = load_layer(paths["mask"], size, "mask")
    ko = load_layer(paths["ko"], size, "layer")
    canvas = render(data, cell_list, w, h)

    base = baseline(row, canvas, mask, size, layer_dir)
    check_layer(f"{gid} baseline", [b if b != c else TRANSPARENT for b, c in zip(base, canvas)], mask, allowed)
    check_layer(f"{gid}.ko", ko, mask, allowed)
    out = bytearray(v if v != TRANSPARENT else b for v, b in zip(ko, base))
    for field, value in (("base_sha256", sha(base)), ("out_sha256", sha(out))):
        if row[field] and row[field] != value:
            raise GfxError(f"{gid}: {field} {value} != catalog {row[field]}")

    for cx, cy, t, hf, vf in cell_list:
        where = [cell_index(cx, cy, w, i % 8, i // 8, hf, vf) for i in range(64)]
        if not any(mask[i] for i in where):
            continue
        if t not in editable:
            raise GfxError(f"{gid}: mask covers tile {t + base_tile:#x}, not in the item's tiles (protected)")
        block = [out[i] for i in where]
        if new_tiles.setdefault(t, block) != block:
            raise GfxError(f"{gid}: tile {t + base_tile:#x} needs two different images")
        owner.setdefault(t, gid)
    write_preview(OUT_DIR / f"{gid}.base.png", base, size)
    write_preview(OUT_DIR / f"{gid}.out.png", out, size)
    return dict(gid=gid, w=w, h=h, cells=cell_list, canvas=canvas, base=base, out=out, ko=ko, mask=mask)


def verify_item(item, pixels, owner):
    """Phase 2: render with the final tiles. Outside the mask = original (except tiles another
    target item owns), lettering = ko, rest of the mask = baseline."""
    gid = item["gid"]
    shown = render(pixels, item["cells"], item["w"], item["h"])
    foreign = bytearray(len(shown))
    for cx, cy, t, hf, vf in item["cells"]:
        if owner.get(t, gid) != gid:
            for i in range(64):
                foreign[cell_index(cx, cy, item["w"], i % 8, i // 8, hf, vf)] = 1
    for i, (s, c, b, k, m) in enumerate(zip(shown, item["canvas"], item["base"], item["ko"], item["mask"])):
        if not m and not foreign[i] and s != c:
            raise GfxError(f"{gid}: protected pixel {i} changed")
        if m and k == TRANSPARENT and s != b:
            raise GfxError(f"{gid}: non-lettering pixel {i} differs from the baseline")
        if m and k != TRANSPARENT and s != k:
            raise GfxError(f"{gid}: lettering pixel {i} not shown as drawn")


def build_stream(rom, rows, layer_dir=GFX_DIR):
    """Apply the given items (all on one asset). Returns (stream, new pixels, original stream size, hashes)."""
    offsets = {asset_offset(r) for r in rows}
    if len(offsets) != 1:
        raise GfxError(f"items span several assets: {sorted(map(hex, offsets))}")
    data, used, _ = decode(rom, offsets.pop())
    new_tiles, owner = {}, {}
    items = [compose_item(rom, row, data, new_tiles, owner, layer_dir) for row in rows]
    pixels = bytearray(data)
    for t, px in new_tiles.items():
        pixels[t * 32:(t + 1) * 32] = tile_bytes(px)
    for item in items:
        verify_item(item, pixels, owner)
    stream = encode(bytes(pixels))
    check_stream(stream, pixels)
    hashes = {i["gid"]: (sha(i["base"]), sha(i["out"])) for i in items}
    return stream, bytes(pixels), used, hashes


def check_stream(stream, pixels):
    """Consumer limits: 4 lanes, each 0x00-terminated, whole stream consumed, output size = original."""
    back, used, _ = decode(stream, 0, expected_size=len(pixels))
    if used != len(stream):
        raise GfxError(f"stream has {len(stream) - used} trailing bytes")
    if back != bytes(pixels):
        raise GfxError("re-encoded stream does not decode to the intended pixels")


def write_preview(path, canvas, size):
    path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("P", size)
    im.putpalette([c for i in range(16) for c in (i * 17, i * 17, i * 17)])
    im.putdata(bytes(canvas))
    im.save(path)


def main():
    rom = open(sys.argv[1], "rb").read()
    catalog = load_catalog()
    groups = {}
    for gid in sys.argv[2:]:
        if gid not in catalog or catalog[gid]["class"] != "target":
            raise GfxError(f"{gid}: not a target item in the catalog")
        groups.setdefault(asset_offset(catalog[gid]), []).append(catalog[gid])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for off, rows in groups.items():
        stream, _, used, hashes = build_stream(rom, rows)
        (OUT_DIR / f"{off:#07x}.bin").write_bytes(stream)
        fits = "fits in place" if len(stream) <= used else f"GROWS by {len(stream) - used} (relocation needed)"
        print(f"stream {off:#07x}: original {used} B, new {len(stream)} B ({fits})")
        for gid, (b, o) in hashes.items():
            print(f"  {gid}: base_sha256={b} out_sha256={o}")


if __name__ == "__main__":
    main()
