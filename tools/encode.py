#!/usr/bin/env python3
"""Dialogue text <-> bytes for the Hangul renderer hook (plan 2.4 encoding contract).

Tokens at a character boundary: 0x00 end, 0x0A newline, 0x20-0x5A ASCII (one byte),
or a 2-byte glyph pair L S with L in 0xE0-0xFF, S in 0x10-0xFF:
glyph g = (L - 0xE0) * 240 + (S - 0x10). Text uses the two characters "\\n" for 0x0A.
"""
import json
from pathlib import Path

CHARMAP = Path(__file__).resolve().parent.parent / "data" / "charmap.json"
NEWLINE = "\\n"
LEAD = 0xE0
SECOND = 0x10
PER_LEAD = 240
MAX_GLYPHS = 960  # leads E0-E3, bank 0x1D glyph area (plan 2.4)


def ascii_codes():
    """Character -> code for the ASCII range 0x20-0x5A of data/charmap.json."""
    codes = json.loads(CHARMAP.read_text(encoding="utf-8"))["codes"]
    return {ch: int(h, 16) for h, ch in codes.items() if 0x20 <= int(h, 16) <= 0x5A}


def glyph_pair(g):
    if not 0 <= g < MAX_GLYPHS:
        raise ValueError(f"glyph {g} outside 0-{MAX_GLYPHS - 1}")
    return bytes([LEAD + g // PER_LEAD, SECOND + g % PER_LEAD])


def encode(text, glyph_index, ascii_map):
    """Encode one string; glyph_index maps character -> glyph number. Appends 0x00."""
    out = bytearray()
    i = 0
    while i < len(text):
        if text.startswith(NEWLINE, i):
            out.append(0x0A)
            i += len(NEWLINE)
            continue
        ch = text[i]
        if ch in glyph_index:
            out += glyph_pair(glyph_index[ch])
        elif ch in ascii_map:
            out.append(ascii_map[ch])
        else:
            raise ValueError(f"no code for {ch!r} in {text!r}")
        i += 1
    out.append(0x00)
    return bytes(out)


def decode(data, off, glyphs, ascii_map):
    """Decode one string at data[off]; glyphs = list of characters by glyph number.
    Returns (text, offset after the 0x00). Raises ValueError on a forbidden token."""
    by_code = {c: ch for ch, c in ascii_map.items()}
    out = []
    while True:
        b = data[off]
        if b == 0x00:
            return "".join(out), off + 1
        if b == 0x0A:
            out.append(NEWLINE)
            off += 1
        elif b >= LEAD:
            s = data[off + 1]
            g = (b - LEAD) * PER_LEAD + (s - SECOND)
            if s < SECOND or g >= len(glyphs):
                raise ValueError(f"bad pair {b:02x} {s:02x} at {off:#x}")
            out.append(glyphs[g])
            off += 2
        elif b in by_code:
            out.append(by_code[b])
            off += 1
        else:
            raise ValueError(f"forbidden token {b:02x} at {off:#x}")
