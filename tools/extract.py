#!/usr/bin/env python3
"""Extract the text of Kenyuu Densetsu Yaiba (GG) into data/script.csv (plan T2).

Dialogue: pointer table file 0x26d0f (bank 9, 225 words) -> 195 unique strings in
[0x26ed1, 0x27e4e), decoded with data/charmap.json (0x0a -> two chars "\\n",
undefined codes -> "<hh>").
Font text outside the table (G-scope F1-F4, F6-F7, docs/text-engine.md section 5):
raw nametable words, decoded with the font tile map below.

  extract.py [rom] [csv]   defaults: original/Kenyuu Densetsu Yaiba (Japan).gg, data/script.csv
"""
import csv
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM = ROOT / "original" / "Kenyuu Densetsu Yaiba (Japan).gg"
CSV_OUT = ROOT / "data" / "script.csv"
CHARMAP = ROOT / "data" / "charmap.json"
CONTEXT = ROOT / "qa" / "context" / "index.csv"

ROM_SHA1 = "21b08c5c4b086e169d5f780cafc22c041e19807b"
PTR_TABLE = 0x26D0F
PTR_COUNT = 225
TEXT_END = 0x27E4E
BANK9 = 9 * 0x4000 - 0x8000  # file offset = logical address + BANK9
HEADER = ["sid", "offset", "ptr_ids", "jp", "ko", "speaker", "scene", "note"]

# Font tiles 0x95-0x107 (docs/text-engine.md section 2) and the marks drawn on the row above.
FONT_KANA = ("を" "ぁぃぅぇぉゃゅょっ" "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわん"
             "。「」、・ヲ" "ァィゥェォャュョッ" "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン")
FONT_FIRST = 0x95
SPACE_TILE = 0x55
MARK_TILES = {0x108: "゙", 0x109: "゚"}  # combining dakuten / handakuten
STAFF_BASE = 0xE0  # staff-roll tile = 0xE0 + index in the hiragana stream (font tile 0x95)

# (sid, file offset, cols, rows, kind, scene, note). kind: card = dakuten row + glyph row,
# staff = one glyph row, no dakuten row.
F_ITEMS = [
    (195, 0x5F85D, 7, 2, "card", "script 18", "card:F1 7x2 words @0x5F85D; max cells 7"),
    (196, 0x5F879, 11, 2, "card", "script 1f", "card:F2 11x2 words @0x5F879; max cells 11"),
    (197, 0x5F8A5, 7, 2, "card", "script 27", "card:F3 7x2 words @0x5F8A5; max cells 7"),
    (198, 0x5F8C1, 10, 2, "card", "script 2b", "card:F4 10x2 words @0x5F8C1; max cells 10"),
    (199, 0x72A09, 5, 1, "staff", "script 30",
     "staff:F6 5x1 words @0x72A09 (tile=0xE0+hiragana idx, no dakuten row); max cells 5"),
    (200, 0x72A13, 5, 1, "staff", "script 30",
     "staff:F7 5x1 words @0x72A13 (tile=0xE0+hiragana idx, no dakuten row); max cells 5"),
]


def load_rom(path):
    rom = Path(path).read_bytes()
    sha1 = hashlib.sha1(rom).hexdigest()
    if sha1 != ROM_SHA1:
        sys.exit(f"ROM SHA1 mismatch: {sha1}")
    return rom


def pointers(rom):
    """Return the 225 pointer-table entries as file offsets."""
    return [rom[PTR_TABLE + 2 * i] + 256 * rom[PTR_TABLE + 2 * i + 1] + BANK9 for i in range(PTR_COUNT)]


def decode_string(rom, off, codes):
    """Decode one 0x00-terminated dialogue string."""
    out = []
    while rom[off]:
        b = rom[off]
        out.append("\\n" if b == 0x0A else codes.get(f"{b:02x}", f"<{b:02x}>"))
        off += 1
    return "".join(out)


def tile_char(tile):
    if tile == SPACE_TILE:
        return " "
    return FONT_KANA[tile - FONT_FIRST]


def decode_font_item(rom, off, cols, rows, kind):
    """Decode a raw nametable word map; the dakuten row (card only) is merged into the kana."""
    words = [rom[off + 2 * i] | rom[off + 2 * i + 1] << 8 for i in range(cols * rows)]
    tiles = [w & 0x1FF for w in words]
    if kind == "staff":
        return "".join(FONT_KANA[t - STAFF_BASE] for t in tiles)
    marks, glyphs = tiles[:cols], tiles[cols:]
    text = "".join(tile_char(g) + MARK_TILES.get(m, "") for m, g in zip(marks, glyphs))
    return unicodedata.normalize("NFC", text)


def speaker(guess):
    """'ヤイバ(추정)' -> '추정:ヤイバ'."""
    return "추정:" + guess[: -len("(추정)")] if guess.endswith("(추정)") else guess


def owner_rows(rom, codes):
    """The extractor-owned columns [sid, offset, ptr_ids, jp] of every row (dialogue, then font text)."""
    by_off = {}
    for i, off in enumerate(pointers(rom)):
        by_off.setdefault(off, []).append(i)
    rows = [[sid, f"{off:x}", ";".join(f"{i:02x}" for i in by_off[off]), decode_string(rom, off, codes)]
            for sid, off in enumerate(sorted(by_off))]
    rows += [[sid, f"{off:x}", "", decode_font_item(rom, off, cols, nrows, kind)]
             for sid, off, cols, nrows, kind, _, _ in F_ITEMS]
    return rows


def dialogue_rows(rom, codes, context):
    rows = []
    for sid, off, ptr_ids, jp in owner_rows(rom, codes)[:-len(F_ITEMS)]:
        ctx = context[sid]
        if int(ctx["offset"], 16) != int(off, 16):
            sys.exit(f"context offset mismatch at sid {sid}")
        rows.append([sid, off, ptr_ids, jp, "", speaker(ctx["speaker_guess"]), ctx["scene"], ""])
    return rows


def main():
    rom = load_rom(sys.argv[1] if len(sys.argv) > 1 else ROM)
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else CSV_OUT
    codes = json.loads(CHARMAP.read_text(encoding="utf-8"))["codes"]
    with open(CONTEXT, encoding="utf-8", newline="") as f:
        context = list(csv.DictReader(f))
    rows = dialogue_rows(rom, codes, context)
    for (sid, off, _, jp), (_, _, _, _, _, scene, note) in zip(owner_rows(rom, codes)[-len(F_ITEMS):], F_ITEMS):
        rows.append([sid, off, "", jp, "", "", scene, note])
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(HEADER)
        w.writerows(rows)
    print(f"{len(rows)} rows ({len(rows) - len(F_ITEMS)} dialogue, {len(F_ITEMS)} font text) -> {out}")


if __name__ == "__main__":
    main()
