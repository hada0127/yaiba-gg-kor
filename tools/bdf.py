#!/usr/bin/env python3
"""Minimal BDF reader: codepoint -> bitmap rows (ints, one per BITMAP line)."""


def read_bdf(path):
    glyphs = {}
    code = None
    rows = None
    with open(path, encoding="latin-1") as f:
        for line in f:
            word, _, rest = line.strip().partition(" ")
            if word == "ENCODING":
                code = int(rest.split()[0])
            elif word == "BITMAP":
                rows = []
            elif word == "ENDCHAR":
                if code is not None and code >= 0:
                    glyphs[code] = rows or []
                code, rows = None, None
            elif rows is not None:
                rows.append(int(word, 16))
    return glyphs


def inked_codepoints(path):
    """Codepoints whose glyph has at least one set pixel."""
    return {cp for cp, rows in read_bdf(path).items() if any(rows)}
