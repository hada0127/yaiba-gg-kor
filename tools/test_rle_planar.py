#!/usr/bin/env python3
"""Round-trip and rejection tests for tools/rle_planar.py (plan T1c).

For every target stream (data/gfx_catalog.csv + dialogue font streams): decode the original,
re-encode, decode again and compare pixels. Prints original vs re-encoded size.
Exit 0 only if all checks pass.

  test_rle_planar.py [rom]
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from rle_planar import decode, encode

ROM = ROOT / "original" / "Kenyuu Densetsu Yaiba (Japan).gg"
FONT_STREAMS = [0x185AA, 0x18962, 0x18CE1]


def catalog_streams():
    offs = set()
    for row in csv.DictReader(open(ROOT / "data" / "gfx_catalog.csv", encoding="utf-8")):
        offs.update(int(h, 16) for h in re.findall(r"0x[0-9a-fA-F]+", row["asset_offset"]))
    return sorted(offs)


def expect_error(name, fn):
    try:
        fn()
    except ValueError as e:
        print(f"ok   reject {name}: {e}")
        return True
    print(f"FAIL reject {name}: no error")
    return False


def main():
    rom = open(sys.argv[1] if len(sys.argv) > 1 else ROM, "rb").read()
    ok = True
    print(f"{'stream':>9} {'orig':>6} {'reenc':>6} {'delta':>6} {'pixels':>6}")
    for off in catalog_streams() + FONT_STREAMS:
        pixels, used, _ = decode(rom, off)
        stream = encode(pixels)
        back, used2, _ = decode(stream, 0, expected_size=len(pixels))
        good = back == pixels and used2 == len(stream)
        ok &= good
        flag = "" if len(stream) <= used else "  GROWS"
        print(f"{off:#9x} {used:6} {len(stream):6} {len(stream) - used:+6} {len(pixels):6} "
              f"{'ok' if good else 'FAIL'}{flag}")

    sample = encode(bytes(range(256)) * 2 + bytes(300))
    ok &= expect_error("truncated input", lambda: decode(bytes([4, 0x85, 1, 2]), 0))
    ok &= expect_error("missing terminator", lambda: decode(sample[:-1], 0))
    ok &= expect_error("wrong size", lambda: decode(sample, 0, expected_size=len(sample) + 4))
    ok &= expect_error("unsupported variant", lambda: decode(bytes([2]) + sample[1:], 0))
    ok &= expect_error("uneven lanes", lambda: decode(bytes([4, 0x81, 1, 0, 0, 0, 0]), 0))
    ok &= expect_error("encode size not multiple of 4", lambda: encode(bytes(6)))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
