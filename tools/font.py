#!/usr/bin/env python3
"""BDF -> 8x16 1bpp dialogue glyphs (plan 2.3, addendum C1).

One glyph = 16 bytes, one per pixel row, MSB = leftmost pixel. The BDF baseline sits
on row 15 (the bottom row, same as the ASCII font tiles). Rows 0-1 must stay empty:
on line 1 they become the window's top border (addendum C1). A missing glyph, an
empty glyph, or ink outside columns 0-7 / rows 2-15 raises ValueError.
"""
from bdf import read_glyphs

BASELINE_ROW = 15
FIRST_INK_ROW = 2


def render_one(glyph, ch):
    (w, h, xoff, yoff), rows = glyph
    width_bits = 8 * ((w + 7) // 8)
    cell = [0] * 16
    for j, bits in enumerate(rows):
        y = BASELINE_ROW - (yoff + h - 1 - j)
        for x in range(w):
            if not bits >> (width_bits - 1 - x) & 1:
                continue
            col = xoff + x
            if not (FIRST_INK_ROW <= y <= 15 and 0 <= col <= 7):
                raise ValueError(f"{ch!r}: ink at row {y}, column {col} is outside rows 2-15 / columns 0-7")
            cell[y] |= 0x80 >> col
    if not any(cell):
        raise ValueError(f"{ch!r}: empty glyph")
    return bytes(cell)


def render(bdf_path, chars):
    """Return one 16-byte glyph per character, in the given order."""
    glyphs = read_glyphs(bdf_path)
    out = []
    for ch in chars:
        if ord(ch) not in glyphs:
            raise ValueError(f"{ch!r}: missing in {bdf_path}")
        out.append(render_one(glyphs[ord(ch)], ch))
    return out
