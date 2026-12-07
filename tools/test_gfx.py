#!/usr/bin/env python3
"""Tests for tools/gfx.py (plan v6 §4 `tools/test_gfx.py`, addendum §C).

Uses the real ROM and the tracked layers; negative cases work on copies of the layers
in temp/gfx/test/. Exit 0 only if every check passes.

  test_gfx.py <rom> [catalog.csv]     (default data/gfx_catalog.csv)
"""
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx
from rle_planar import decode, encode

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "temp" / "gfx" / "test"
TITLE = "title_kanji"
TITLE_TILES = set(range(0x102, 0x10A)) | set(range(0x10B, 0x113))


def check(name, good):
    print(f"{'ok  ' if good else 'FAIL'} {name}")
    return good


def rejects(name, fn):
    try:
        fn()
    except ValueError as e:
        return check(f"reject {name}: {e}", True)
    return check(f"reject {name}: no error", False)


def layer_copy(tag, edit=None):
    """Copy the title layers into WORK/<tag>/, optionally editing (mask, ko) images in place."""
    d = WORK / tag
    d.mkdir(parents=True, exist_ok=True)
    for k in ("mask", "ko"):
        shutil.copy2(gfx.GFX_DIR / f"{TITLE}.{k}.png", d / f"{TITLE}.{k}.png")
    if edit:
        mask, ko = Image.open(d / f"{TITLE}.mask.png"), Image.open(d / f"{TITLE}.ko.png")
        edit(mask, ko)
        mask.save(d / f"{TITLE}.mask.png")
        ko.save(d / f"{TITLE}.ko.png", transparency=gfx.TRANSPARENT)
    return d


def empty_layers(mask, ko):
    mask.paste(0, (0, 0, *mask.size))
    ko.paste(gfx.TRANSPARENT, (0, 0, *ko.size))


def confirmed(row):
    """True if every catalog field the build reads is confirmed and the layers exist."""
    try:
        gfx.asset_offset(row), gfx.tilemap(row), gfx.vram_base_tile(row), gfx.allowed_tiles(row), gfx.palette_ok(row)
    except ValueError:
        return False
    return all((gfx.GFX_DIR / f"{row['gid']}.{k}.png").exists() for k in ("mask", "ko"))


def all_streams(rom, cat):
    """Every target stream whose rows are all confirmed: build (recorded hashes enforced), self round trip,
    and pixels changed only inside the items' tiles (excluded content: GAME OVER, digits, logo untouched)."""
    groups, ok = {}, True
    for row in cat.values():
        if row["class"] == "target":
            groups.setdefault(row["asset_offset"], []).append(row)
    for rows in groups.values():
        gids = " ".join(r["gid"] for r in rows)
        if not all(confirmed(r) for r in rows):
            print(f"skip stream {rows[0]['asset_offset']} ({gids}): catalog fields or layers not confirmed")
            continue
        off = gfx.asset_offset(rows[0])
        stream, px, used, _ = gfx.build_stream(rom, rows)
        gfx.check_stream(stream, px)
        orig = decode(rom, off)[0]
        base = gfx.vram_base_tile(rows[0])
        changed = {base + i // 32 for i in range(len(px)) if px[i] != orig[i]}
        allowed = set().union(*(gfx.allowed_tiles(r) for r in rows))
        hashes = all(r["base_sha256"] and r["out_sha256"] for r in rows)
        fits = "fits" if len(stream) <= used else f"GROWS by {len(stream) - used}"
        ok &= check(f"stream {off:#07x} ({gids}): built, round trip, {len(changed)} tiles changed, all inside the items' "
                    f"tiles; {len(stream)}/{used} B {fits}; hashes {'recorded' if hashes else 'NOT recorded'}",
                    changed <= allowed)
    return ok


def layouts(rom):
    """Word tilemap with flips and the sprite 'asset order' layout: every cell shows its tile's pixels."""
    ok = True
    for name, off, row in (
            ("word map 0x26790 (flags=80)", 0x2500A,
             dict(gid="t", tilemap_offset="0x26790 (12x18 flags=80)", consumer="VRAM 0x14c0")),
            ("asset order (3 per row)", 0x5C020,
             dict(gid="t", tilemap_offset="asset order (3 per row)", consumer="VRAM 0x0000"))):
        data = decode(rom, off)[0]
        w, h, cl = gfx.cells(rom, row, len(data) // 32)
        canvas = gfx.render(data, cl, w, h)
        flipped = sum(1 for c in cl if c[3] or c[4])
        good = all([canvas[gfx.cell_index(cx, cy, w, i % 8, i // 8, hf, vf)] for i in range(64)] == gfx.tile_pixels(data, t)
                   for cx, cy, t, hf, vf in cl)
        ok &= check(f"layout {name}: {len(cl)} cells ({flipped} flipped) read back as their tiles", good)
    return ok


def main():
    rom = open(sys.argv[1], "rb").read()
    cat = gfx.load_catalog(*sys.argv[2:3])
    row = cat[TITLE]
    free = dict(row, base_sha256="", out_sha256="")  # for edited layers: recorded hashes don't apply
    ok = True

    # Unchanged round trip, every catalogued stream: decoded pixels identical.
    offs = sorted({int(h, 16) for r in cat.values() for h in re.findall(r"0x[0-9a-fA-F]+", r["asset_offset"])})
    for off in offs:
        px, used, _ = decode(rom, off)
        stream = encode(px)
        gfx.check_stream(stream, px)
        ok &= check(f"unchanged round trip {off:#07x}: {used} -> {len(stream)} B, pixels identical", True)

    # Unchanged build through gfx (empty layers): pixels and protected metadata identical.
    d = layer_copy("empty", empty_layers)
    stream, px, used, _ = gfx.build_stream(rom, [dict(free, baseline="fill:10")], d)
    off = gfx.asset_offset(row)
    patched = bytearray(rom)
    patched[off:off + len(stream)] = stream
    diff = [i for i in range(len(rom)) if patched[i] != rom[i]]
    tm_off, w, h, _ = gfx.tilemap(row)
    ok &= check("empty layers: decoded pixels identical", px == decode(rom, off)[0])
    ok &= check("empty layers: ROM changes only inside the stream slot (tilemap, palette untouched)",
                all(off <= i < off + used for i in diff) and patched[tm_off:tm_off + w * h] == rom[tm_off:tm_off + w * h])

    # Real build: baseline determinism + catalog hash check (positive and negative).
    s1, px1, _, hashes = gfx.build_stream(rom, [row])
    s2, _, _, hashes2 = gfx.build_stream(rom, [row])
    base_hash, out_hash = hashes[TITLE]
    ok &= check(f"baseline deterministic {base_hash[:12]} / out {out_hash[:12]}", hashes == hashes2 and s1 == s2)
    gfx.build_stream(rom, [dict(row, base_sha256=base_hash, out_sha256=out_hash)])
    ok &= check("recorded hashes accepted", True)
    ok &= rejects("baseline hash mismatch", lambda: gfx.build_stream(rom, [dict(row, base_sha256="0" * 64)]))
    ok &= rejects("out hash mismatch", lambda: gfx.build_stream(rom, [dict(row, out_sha256="0" * 64)]))

    # Changed stream: self round trip, consumer limits.
    gfx.check_stream(s1, px1)
    ok &= check(f"changed stream round trip ({len(s1)} B vs original {used} B)", True)
    ok &= rejects("truncated stream", lambda: gfx.check_stream(s1[:-1], px1))
    ok &= rejects("lane count != 4", lambda: gfx.check_stream(bytes([2]) + s1[1:], px1))
    ok &= rejects("output size != original", lambda: gfx.check_stream(encode(px1 + bytes(4)), px1))
    ok &= rejects("trailing bytes", lambda: gfx.check_stream(s1 + b"\0", px1))
    ok &= rejects("wrong pixels", lambda: gfx.check_stream(encode(bytes(len(px1))), px1))

    # Residual = baseline: tamper a non-lettering pixel inside the mask after composing.
    data = decode(rom, off)[0]
    tiles, owner = {}, {}
    item = gfx.compose_item(rom, row, data, tiles, owner, gfx.GFX_DIR)
    good = bytearray(data)
    for t, p in tiles.items():
        good[t * 32:(t + 1) * 32] = gfx.tile_bytes(p)
    gfx.verify_item(item, good, owner)
    ok &= check("residual == baseline on the real build", True)
    i = next(i for i, (m, k) in enumerate(zip(item["mask"], item["ko"])) if m and k == gfx.TRANSPARENT)
    cx, cy = (i % (item["w"] * 8)) // 8, (i // (item["w"] * 8)) // 8
    tile = next(t for x, y, t, _, _ in item["cells"] if (x, y) == (cx, cy))
    px_t = list(tiles[tile])
    px_t[(i // (item["w"] * 8)) % 8 * 8 + i % 8] ^= 1
    bad = bytearray(good)
    bad[tile * 32:(tile + 1) * 32] = gfx.tile_bytes(px_t)
    ok &= rejects("residual != baseline", lambda: gfx.verify_item(item, bad, owner))

    # Violations.
    def ko_outside(mask, ko): ko.putpixel((0, 40), 1)
    def bad_index(mask, ko): ko.putpixel((30, 5), 2)
    def logo_tile(mask, ko): mask.putpixel((100, 10), 1)  # map col 12 row 1 = tile 0x114 (logo balls)
    ok &= rejects("ko pixel outside mask", lambda: gfx.build_stream(rom, [free], layer_copy("outside", ko_outside)))
    ok &= rejects("palette index not allowed", lambda: gfx.build_stream(rom, [free], layer_copy("index", bad_index)))
    ok &= rejects("mask over protected tile", lambda: gfx.build_stream(rom, [free], layer_copy("logo", logo_tile)))
    small = layer_copy("size")
    Image.new("1", (8, 8)).save(small / f"{TITLE}.mask.png")
    ok &= rejects("layer size != canvas", lambda: gfx.build_stream(rom, [free], small))
    ok &= rejects("unsupported storage", lambda: gfx.build_stream(rom, [dict(row, storage="lz@0x1234")]))
    ok &= rejects("unconfirmed tile list", lambda: gfx.build_stream(rom, [dict(row, tiles="0x113-0x119 (approx)")]))
    ok &= rejects("unsupported tilemap flags", lambda: gfx.build_stream(rom, [dict(row, tilemap_offset="0x24ef2 (18x12 flags=40)")]))
    ok &= rejects("missing layer", lambda: gfx.build_stream(rom, [row], WORK / "nowhere"))
    ok &= rejects("frozen baseline missing", lambda: gfx.build_stream(rom, [dict(row, baseline="frozen")]))
    ok &= rejects("items on different assets", lambda: gfx.build_stream(rom, [row, dict(row, gid="x", asset_offset="0x5f298")]))

    # Shared tiles between two target items: same intended image passes, different image rejected.
    def only_first(mask, ko):
        mask.paste(0, (40, 0, 144, 96))
        ko.paste(gfx.TRANSPARENT, (40, 0, 144, 96))
    twin = layer_copy("twin", only_first)
    for k in ("mask", "ko"):
        shutil.copy2(twin / f"{TITLE}.{k}.png", twin / f"twin.{k}.png")
    for k in ("mask", "ko"):
        shutil.copy2(gfx.GFX_DIR / f"{TITLE}.{k}.png", twin / f"{TITLE}.{k}.png")
    s_twin, _, _, _ = gfx.build_stream(rom, [row, dict(free, gid="twin")], twin)
    ok &= check("shared tile, same intended image: accepted, same stream as single build", s_twin == s1)
    def other_glyph(mask, ko): ko.putpixel((30, 10), 1)
    clash = layer_copy("clash")
    shutil.copy2(layer_copy("clash_b", other_glyph) / f"{TITLE}.ko.png", clash / "twin.ko.png")
    shutil.copy2(clash / f"{TITLE}.mask.png", clash / "twin.mask.png")
    ok &= rejects("shared tile, two different images", lambda: gfx.build_stream(rom, [row, dict(free, gid="twin")], clash))

    # Beta: title screen with title_kanji included and title_yaiba_kana skipped.
    changed = {0x100 + i // 32 for i in range(len(px1)) if px1[i] != data[i]}
    ok &= check(f"beta: only title_kanji tiles changed ({len(changed)} tiles); yaiba_kana / logo tiles untouched",
                changed <= TITLE_TILES)

    ok &= layouts(rom)
    ok &= all_streams(rom, cat)

    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as e:
        print(f"FAIL unexpected error: {e}")
        sys.exit(1)
