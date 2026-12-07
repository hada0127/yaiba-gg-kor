#!/usr/bin/env python3
"""Temporary P1/G1 PoC builder: original ROM -> patched ROM with the Hangul hook and a fixture.

  poc_build.py --zero [--out temp/poc/zero.gg]            G1-1: no patch applied
  poc_build.py [--fixture temp/poc/fixture.csv] [--out temp/poc/poc.gg]

Steps: check the ROM SHA1; assemble asm/bridge.asm + asm/draw.asm (sdasz80/sdldz80);
encode every dialogue `ko` of the fixture (tools/encode.py) and repack bank 9
[0x26ed1, 0x28000) + the 225 pointers; render the glyphs (tools/font.py) into bank 0x1D;
copy rows 0-1 of font tile 0x10B (border) next to the body. Every patch point is checked
against its expected original bytes first; any byte outside the declared windows fails.
Writes the ROM and <out>.json (glyph list, encoded strings, sizes) for the G1 checks.
Font-text items (card:/staff: rows) are not applied.
"""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import encode
import font
import rle_planar
from extract import BANK9, PTR_COUNT, PTR_TABLE, ROM, ROM_SHA1, TEXT_END, load_rom

ROOT = Path(__file__).resolve().parent.parent
ASM = ROOT / "asm"
FONT = ROOT / "reference" / "fonts" / "Galmuri11-Condensed.bdf"
TEXT_START, TEXT_LIMIT = 0x26ED1, 0x28000
BODY_FILE = 0x74000            # bank 0x1D, mapped at $8000
BODY_CODE_END = 0x83F8         # code must stay below the border bytes
BORDER_ADDR = 0x83F8           # 8 B, see asm/draw.asm
GLYPH_ADDR = 0x8400
GLYPH_END = 0xC000
BORDER_STREAM, BORDER_FIRST_TILE, BORDER_TILE = 0x18CE1, 0xCC, 0x10B
# Bridge windows in bank 1 (file offset = logical address) with their original bytes.
HOOK_WINDOWS = {
    0x6E1B: "feb03004d611182fd612182b",
    0x6E2F: "fe653004c66b181bfe703004c66b1813fe953004c66a180bfea03005d6960c1802c62b",
    0x6E5C: "5769",
}


def assemble(work):
    """Assemble both sources; return {logical address: byte} from the linked Intel HEX."""
    work.mkdir(parents=True, exist_ok=True)
    for name in ("bridge", "draw"):
        shutil.copy2(ASM / f"{name}.asm", work / f"{name}.asm")
        subprocess.run(["sdasz80", "-l", "-o", "-s", f"{name}.asm"], cwd=work, check=True)
    subprocess.run(["sdldz80", "-i", "hook.ihx", "bridge.rel", "draw.rel"], cwd=work, check=True,
                   stdout=subprocess.DEVNULL)
    image = {}
    for line in (work / "hook.ihx").read_text().split():
        raw = bytes.fromhex(line[1:])
        n, addr, kind = raw[0], raw[1] << 8 | raw[2], raw[3]
        if kind == 0:
            for i in range(n):
                image[addr + i] = raw[4 + i]
    return image


def hook_patches(image):
    """Split the assembled image into (file offset, bytes) patches inside the allowed windows."""
    windows = [(a, a + len(bytes.fromhex(h))) for a, h in HOOK_WINDOWS.items()] + [(0x8000, BODY_CODE_END)]
    patches = []
    for lo, hi in windows:
        addrs = sorted(a for a in image if lo <= a < hi)
        if addrs and addrs != list(range(addrs[0], addrs[-1] + 1)):
            sys.exit(f"assembled bytes in {lo:#x}-{hi:#x} are not contiguous")
        if addrs:
            data = bytes(image[a] for a in addrs)
            off = addrs[0] if lo < 0x8000 else BODY_FILE + addrs[0] - 0x8000
            patches.append((off, data))
    stray = [a for a in image if not any(lo <= a < hi for lo, hi in windows)]
    if stray:
        sys.exit(f"assembled bytes outside the patch windows: {min(stray):#x}..{max(stray):#x}")
    return patches


def check_expected(rom, off, data, expected):
    if rom[off:off + len(data)] != expected[:len(data)]:
        sys.exit(f"patch at {off:#x}: original bytes {rom[off:off + len(data)].hex()} != expected")


def load_fixture(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if not r["note"].startswith(("card:", "staff:"))]
    if any(not r["ko"] for r in rows):
        sys.exit("fixture has empty ko rows")
    return rows


def glyph_list(rows):
    """Distinct non-ASCII characters of all `ko`, code point order (plan 2.4)."""
    ascii_map = encode.ascii_codes()
    chars = {ch for r in rows for ch in r["ko"].replace(encode.NEWLINE, "") if ch not in ascii_map}
    return sorted(chars)


def pack_text(rows, glyphs):
    """Return (text bytes from TEXT_START, pointer table bytes, {sid: encoded})."""
    ascii_map = encode.ascii_codes()
    index = {ch: g for g, ch in enumerate(glyphs)}
    ptrs = [None] * PTR_COUNT
    text = bytearray()
    encoded = {}
    for r in rows:
        data = encode.encode(r["ko"], index, ascii_map)
        encoded[int(r["sid"])] = data
        addr = TEXT_START + len(text) - BANK9
        for p in r["ptr_ids"].split(";"):
            ptrs[int(p, 16)] = addr
        text += data
    if None in ptrs:
        sys.exit("pointer without a string")
    if TEXT_START + len(text) > TEXT_LIMIT:
        sys.exit(f"bank 9 text {len(text)} B > {TEXT_LIMIT - TEXT_START} B")
    table = b"".join(p.to_bytes(2, "little") for p in ptrs)
    return bytes(text), table, encoded


def border_rows(rom):
    tiles, _, _ = rle_planar.decode(rom, BORDER_STREAM)
    i = BORDER_TILE - BORDER_FIRST_TILE
    return tiles[i * 32:i * 32 + 8]


def build(rom, fixture, work):
    out = bytearray(rom)
    patches = []  # (name, file offset, new bytes, expected original bytes)
    for off, data in hook_patches(assemble(work)):
        exp = bytes.fromhex(HOOK_WINDOWS[off]) if off in HOOK_WINDOWS else b"\xff" * len(data)
        patches.append(("hook" if off < 0x8000 else "body", off, data, exp))
    rows = load_fixture(fixture)
    glyphs = glyph_list(rows)
    if len(glyphs) > encode.MAX_GLYPHS:
        sys.exit(f"{len(glyphs)} glyphs > {encode.MAX_GLYPHS}")
    text, table, encoded = pack_text(rows, glyphs)
    old_ptrs = [rom[PTR_TABLE + 2 * i] | rom[PTR_TABLE + 2 * i + 1] << 8 for i in range(PTR_COUNT)]
    if any(not TEXT_START <= p + BANK9 < TEXT_END for p in old_ptrs) or set(rom[TEXT_END:TEXT_LIMIT]) != {0xFF}:
        sys.exit("bank 9 text layout differs from the expected original")
    patches.append(("pointers", PTR_TABLE, table, rom[PTR_TABLE:PTR_TABLE + len(table)]))
    patches.append(("text", TEXT_START, text + b"\xff" * (TEXT_LIMIT - TEXT_START - len(text)),
                    rom[TEXT_START:TEXT_LIMIT]))
    patches.append(("border", BODY_FILE + BORDER_ADDR - 0x8000, border_rows(rom), b"\xff" * 8))
    glyph_bytes = b"".join(font.render(FONT, glyphs))
    if GLYPH_ADDR + len(glyph_bytes) > GLYPH_END:
        sys.exit("glyph area overflow")
    patches.append(("glyphs", BODY_FILE + GLYPH_ADDR - 0x8000, glyph_bytes, b"\xff" * len(glyph_bytes)))
    for name, off, data, exp in patches:
        check_expected(rom, off, data, exp)
        out[off:off + len(data)] = data
    verify_text(out, rows, glyphs)
    return bytes(out), patches, glyphs, encoded


def verify_text(rom, rows, glyphs):
    """Re-extract every string through the new pointer table and compare with the fixture."""
    ascii_map = encode.ascii_codes()
    for r in rows:
        p = int(r["ptr_ids"].split(";")[0], 16)
        off = (rom[PTR_TABLE + 2 * p] | rom[PTR_TABLE + 2 * p + 1] << 8) + BANK9
        text, _ = encode.decode(rom, off, glyphs, ascii_map)
        if text != r["ko"]:
            sys.exit(f"sid {r['sid']}: re-extracted {text!r} != {r['ko']!r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zero", action="store_true", help="apply no patch (G1-1)")
    ap.add_argument("--fixture", default=str(ROOT / "temp/poc/fixture.csv"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rom = load_rom(ROM)
    out_path = Path(a.out or ROOT / ("temp/poc/zero.gg" if a.zero else "temp/poc/poc.gg"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if a.zero:
        out_path.write_bytes(rom)
        print(f"zero-patch sha1={hashlib.sha1(rom).hexdigest()} (original {ROM_SHA1})")
        return 0
    out, patches, glyphs, encoded = build(rom, a.fixture, out_path.parent / "asm")
    out_path.write_bytes(out)
    sizes = {name: sum(len(d) for n, _, d, _ in patches if n == name) for name, *_ in patches}
    manifest = {
        "rom_sha1": hashlib.sha1(out).hexdigest(),
        "glyphs": "".join(glyphs),
        "sizes": sizes,
        "text_used": sum(len(d) for d in encoded.values()),
        "patches": [[name, f"{off:#x}", len(d)] for name, off, d, _ in patches],
        "strings": {sid: data.hex() for sid, data in encoded.items()},
    }
    out_path.with_suffix(".json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"wrote {out_path} sha1={manifest['rom_sha1']} glyphs={len(glyphs)} sizes={sizes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
