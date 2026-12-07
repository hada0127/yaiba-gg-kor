#!/usr/bin/env python3
"""Round-trip check for data/script.csv (plan T2).

Dialogue rows: re-encode jp with data/charmap.json, rebuild pointer table + strings
(sid order, ptr_ids sharing) and compare with the original [0x26d0f, 0x27e4e).
Font-text rows (F1-F4, F6-F7): re-encode jp into word maps and compare with the
original bytes at their offsets. Exit 0 only on full match.

  test_roundtrip.py [rom] [csv]
"""
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract import (BANK9, CHARMAP, CSV_OUT, F_ITEMS, FONT_FIRST, FONT_KANA, MARK_TILES, PTR_COUNT,
                     PTR_TABLE, ROM, SPACE_TILE, STAFF_BASE, TEXT_END, load_rom)

TOKEN = re.compile(r"\\n|<[0-9a-f]{2}>|.", re.S)


def encode_string(text, codes_inv):
    out = bytearray()
    for tok in TOKEN.findall(text):
        if tok == "\\n":
            out.append(0x0A)
        elif len(tok) == 4:
            out.append(int(tok[1:3], 16))
        else:
            out.append(codes_inv[tok])
    return bytes(out) + b"\x00"


def build_dialogue(rows, codes_inv):
    """Pointer table + strings for [PTR_TABLE, TEXT_END)."""
    table = [None] * PTR_COUNT
    blob = bytearray()
    pos = PTR_TABLE + 2 * PTR_COUNT
    for r in rows:
        for pid in r["ptr_ids"].split(";"):
            table[int(pid, 16)] = pos - BANK9
        data = encode_string(r["jp"], codes_inv)
        blob += data
        pos += len(data)
    return b"".join(p.to_bytes(2, "little") for p in table) + bytes(blob)


def encode_font_item(text, cols, kind):
    """jp -> word map bytes (card: dakuten row then glyph row; staff: glyph row)."""
    marks, glyphs = [], []
    for ch in text:
        base = unicodedata.normalize("NFD", ch)
        tile = SPACE_TILE if base[0] == " " else FONT_FIRST + FONT_KANA.index(base[0])
        mark = next(t for t, m in MARK_TILES.items() if m == base[1]) if len(base) > 1 else SPACE_TILE
        glyphs.append(tile)
        marks.append(mark)
    if len(glyphs) != cols:
        raise ValueError(f"{len(glyphs)} cells, expected {cols}")
    if kind == "staff":
        if any(m != SPACE_TILE for m in marks):
            raise ValueError("staff row has no dakuten row")
        tiles = [STAFF_BASE + t - FONT_FIRST for t in glyphs]
    else:
        tiles = marks + glyphs
    return b"".join((0x0800 | t).to_bytes(2, "little") for t in tiles)


def main():
    rom = load_rom(sys.argv[1] if len(sys.argv) > 1 else ROM)
    path = sys.argv[2] if len(sys.argv) > 2 else CSV_OUT
    codes = json.loads(Path(CHARMAP).read_text(encoding="utf-8"))["codes"]
    codes_inv = {v: int(k, 16) for k, v in codes.items()}
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    f_sids = {str(item[0]): item for item in F_ITEMS}
    dialogue = [r for r in rows if r["sid"] not in f_sids]
    fails = 0

    built = build_dialogue(dialogue, codes_inv)
    orig = rom[PTR_TABLE:TEXT_END]
    if built == orig:
        print(f"dialogue: OK {len(dialogue)} strings, {PTR_COUNT} pointers, {len(orig)} bytes identical")
    else:
        fails += 1
        diff = next((i for i in range(min(len(built), len(orig))) if built[i] != orig[i]), None)
        print(f"dialogue: FAIL built {len(built)} B vs orig {len(orig)} B, first diff at file {PTR_TABLE + (diff or 0):x}")

    for r in rows:
        if r["sid"] not in f_sids:
            continue
        sid, off, cols, nrows, kind, _, _ = f_sids[r["sid"]]
        try:
            ok = encode_font_item(r["jp"], cols, kind) == rom[off:off + 2 * cols * nrows]
        except (ValueError, StopIteration) as e:
            ok, r["jp"] = False, f"{r['jp']} ({e})"
        fails += not ok
        print(f"font sid {sid} @{off:x} {r['jp']}: {'OK' if ok else 'FAIL'}")
    if len(f_sids) != sum(r["sid"] in f_sids for r in rows):
        fails += 1
        print("font: FAIL missing F rows")

    print("PASS" if not fails else f"FAIL ({fails})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
