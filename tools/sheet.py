#!/usr/bin/env python3
"""Fixed Hangul tile sheet for the font text outside the renderer (addendum section B, D3).

The hiragana stream 0x18962 (tiles 0x95-0xCB, 55 tiles) is rebuilt as a Hangul sheet and the
same-size word maps of F1-F4 (round cards) and F6-F7 (staff roll) are rewritten to use it.
  sheet index layout: card syllables (code point order) take 2 tiles each (upper, lower 8x8
  half of an 8x16 Galmuri11-Condensed glyph), then staff syllables 1 tile each (8x8, hand-drawn
  in reference/fonts/staff8x8.txt);
  unused indexes are blank tiles. Tiles are 2-colour planar like the original font:
  plane 0 = ink, plane 2 = inverted ink, planes 1/3 = 0.
  card map:  row 0 = upper tiles, row 1 = lower tiles, tile = 0x95 + index, blank cell 0x55.
  staff map: one row, tile = 0xE0 + index (the staff roll's copy of the stream),
             blank cell 0xA0 (the staff roll's own space tile, used by the English credits).
  Every word keeps the original attribute bits except bit 0, which is bit 8 of the tile number.
  Text shorter than the map is centred (extra cell on the right).
"""
import font

CARD_FONT = "Galmuri11-Condensed.bdf"
STAFF_FONT = "staff8x8.txt"
STREAM = 0x18962          # file offset of the hiragana stream (bank 6)
STREAM_LIMIT = 895        # original stream length; a longer re-encode would need relocation
FIRST_TILE = 0x95
TILES = 55                # D3: every tile 0x95-0xCB may hold a glyph
SIZE = TILES * 32
CARD_BLANK = 0x55
STAFF_BASE = 0xE0
STAFF_BLANK = 0xA0


def syllables(items, kind):
    """Distinct non-space characters of the items of one kind, code point order."""
    return sorted({ch for it in items if it["kind"] == kind for ch in it["ko"] if ch != " "})


def planar(rows8):
    return b"".join(bytes([b, 0, b ^ 0xFF, 0]) for b in rows8)


def sheet_bytes(fonts_dir, cards, staff):
    """The 55-tile sheet (1,760 B) for the given card and staff syllables."""
    tiles = []
    for g in font.render(f"{fonts_dir}/{CARD_FONT}", cards):
        tiles += [planar(g[:8]), planar(g[8:])]
    tiles += [planar(g) for g in font.read_8x8(f"{fonts_dir}/{STAFF_FONT}", staff)]
    if len(tiles) > TILES:
        raise ValueError(f"font-text sheet needs {len(tiles)} tiles > {TILES}")
    return b"".join(tiles) + planar(bytes(8)) * (TILES - len(tiles))


def cells(ko, cols):
    """The text padded to the map width (centred, extra cell on the right)."""
    if len(ko) > cols:
        raise ValueError(f"{ko!r} is wider than {cols} cells")
    left = (cols - len(ko)) // 2
    return " " * left + ko + " " * (cols - len(ko) - left)


def word(tile, orig_word):
    return bytes([tile & 0xFF, (orig_word >> 8) & 0xFE | tile >> 8])


def map_bytes(item, orig_words, cards, staff):
    """New word map (same size as the original) for one font-text item."""
    text = cells(item["ko"], item["cols"])
    if item["kind"] == "card":
        upper = [CARD_BLANK if ch == " " else FIRST_TILE + 2 * cards.index(ch) for ch in text]
        lower = [CARD_BLANK if ch == " " else FIRST_TILE + 2 * cards.index(ch) + 1 for ch in text]
        tiles = upper + lower
    else:
        tiles = [STAFF_BLANK if ch == " " else STAFF_BASE + 2 * len(cards) + staff.index(ch) for ch in text]
    return b"".join(word(t, w) for t, w in zip(tiles, orig_words))


def decode_map(data, item, cards, staff):
    """Text drawn by a word map (inverse of map_bytes); raises ValueError on a foreign tile."""
    tiles = [(data[2 * i] | data[2 * i + 1] << 8) & 0x1FF for i in range(len(data) // 2)]
    cols = item["cols"]
    out = []
    for c in range(cols):
        if item["kind"] == "card":
            up, low = tiles[c], tiles[cols + c]
            if (up, low) == (CARD_BLANK, CARD_BLANK):
                out.append(" ")
            elif (up - FIRST_TILE) % 2 == 0 and low == up + 1 and 0 <= (up - FIRST_TILE) // 2 < len(cards):
                out.append(cards[(up - FIRST_TILE) // 2])
            else:
                raise ValueError(f"card map cell {c}: tiles {up:#x}/{low:#x}")
        else:
            k = tiles[c] - STAFF_BASE - 2 * len(cards)
            if tiles[c] == STAFF_BLANK:
                out.append(" ")
            elif 0 <= k < len(staff):
                out.append(staff[k])
            else:
                raise ValueError(f"staff map cell {c}: tile {tiles[c]:#x}")
    return "".join(out)
