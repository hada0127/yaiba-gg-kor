#!/usr/bin/env python3
"""1bpp glyph cells for the Hangul patch (plan 2.3, addendum C1 / section B).

One cell = one byte per pixel row, MSB = leftmost pixel.
  render()   8x16 dialogue / round-card glyphs from a BDF (Galmuri11-Condensed): 16 rows,
             baseline on row 15 (same as the ASCII font tiles). Rows 0-1 must stay empty: on
             dialogue line 1 they become the window's top border (addendum C1).
  read_8x8() 8x8 staff-roll glyphs hand-drawn in a text file (reference/fonts/staff8x8.txt).
A missing glyph, an empty glyph, or ink outside the cell raises ValueError.
"""
from bdf import read_glyphs


def render_one(glyph, ch, height, first_ink_row):
    """Place one BDF glyph in a `height`-row cell with the baseline on the last row."""
    (w, h, xoff, yoff), rows = glyph
    width_bits = 8 * ((w + 7) // 8)
    baseline = height - 1
    cell = [0] * height
    for j, bits in enumerate(rows):
        y = baseline - (yoff + h - 1 - j)
        for x in range(w):
            if not bits >> (width_bits - 1 - x) & 1:
                continue
            col = xoff + x
            if not (first_ink_row <= y < height and 0 <= col <= 7):
                raise ValueError(f"{ch!r}: ink at row {y}, column {col} is outside rows "
                                 f"{first_ink_row}-{height - 1} / columns 0-7")
            cell[y] |= 0x80 >> col
    if not any(cell):
        raise ValueError(f"{ch!r}: empty glyph")
    return bytes(cell)


def render_cells(bdf_path, chars, height, first_ink_row):
    glyphs = read_glyphs(bdf_path)
    out = []
    for ch in chars:
        if ord(ch) not in glyphs:
            raise ValueError(f"{ch!r}: missing in {bdf_path}")
        out.append(render_one(glyphs[ord(ch)], ch, height, first_ink_row))
    return out


def render(bdf_path, chars):
    """One 16-byte 8x16 glyph per character, in the given order (ink rows 2-15)."""
    return render_cells(bdf_path, chars, 16, 2)


def read_8x8(path, chars):
    """One 8-byte 8x8 glyph per character, in the given order, from the authored text file:
    lines starting with ';' are comments; a glyph is a line with the character, then 8 rows of
    8 columns ('#' = ink, '.' = blank)."""
    lines = [ln.rstrip("\n") for ln in open(path, encoding="utf-8") if ln.strip() and not ln.startswith(";")]
    glyphs = {}
    for i in range(0, len(lines), 9):
        ch, rows = lines[i], lines[i + 1:i + 9]
        if len(ch) != 1 or len(rows) != 8 or any(len(r) != 8 or set(r) - set(".#") for r in rows):
            raise ValueError(f"{path}: bad glyph block at line {ch!r}")
        if ch in glyphs:
            raise ValueError(f"{ch!r}: drawn twice in {path}")
        cell = bytes(int(r.replace(".", "0").replace("#", "1"), 2) for r in rows)
        if not any(cell):
            raise ValueError(f"{ch!r}: empty glyph")
        glyphs[ch] = cell
    missing = [ch for ch in chars if ch not in glyphs]
    if missing:
        raise ValueError(f"{missing}: no authored 8x8 glyph in {path}")
    return [glyphs[ch] for ch in chars]
