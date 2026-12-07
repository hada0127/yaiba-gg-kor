#!/usr/bin/env python3
"""Write the P1/G1 development fixture: data/script.csv with every `ko` filled (plan 4 "dev fixture").

Gate strings (G1-2..5) are fixed below; every other row gets a short Hangul placeholder
per original line, so the control structure (\\n count) matches `jp`. Placeholder syllables
are chosen so the dialogue glyph list has >= 208 distinct glyphs and glyphs 206 / 207
(pairs E0 DE / E0 DF) are the two highest syllables of sid 0.

  poc_fixture.py [out.csv]   default temp/poc/fixture.csv
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "script.csv"
OUT = ROOT / "temp" / "poc" / "fixture.csv"
NL = "\\n"
GATE = {
    0: "젠장! 왜 못 이기지?" + NL + "오니마루한테 3번째야!",     # G1-2: batchim, 왜, ! ? digit, space
    2: "최대 길이 시험! 14칸?" + NL + "둘째 줄도 꽉 찬 OK문장",   # G1-3/4: 14x2, scene 18, fast path
    64: "오오오! 이번에야말로 0!" + NL + "가자, 나의 검 4자루!!",  # G1-4: 14x2, scene 04, speed 0
    121: "굉장해!" + NL + "좋아, 가 볼까？",                     # G1-5: scene 0c, full-width ？
    127: "호호호, 덜 익은 놈들!!" + NL + "내 힘을 받아 보아라 9!",  # 14x2, scene 0e, speed 0
}
MAX_CELLS = {2: 14, 64: 14, 127: 14}
GLYPH_A, GLYPH_B = 206, 207
PLACEHOLDER_LEN = 3
FONT_TEXT_KO = "가나"  # F1-F7 rows: not applied by the PoC, filled only so lint runs in full mode
GLOSSARY_EXEMPT = "glossary-ok: dev fixture"  # lint's existing per-row exemption; fixture text is not a translation


def is_hangul(ch):
    return 0xAC00 <= ord(ch) <= 0xD7A3


def syllables(text):
    return {ch for ch in text if is_hangul(ch)}


def filler(gate_syl):
    """Open syllables (no final) below sid 0's two highest, so exactly GLYPH_A glyphs sort below them."""
    a, b = sorted(syllables(GATE[0]))[-2:]
    clash = [ch for ch in gate_syl if a < ch < b]
    if clash:
        sys.exit(f"gate syllables {clash} sort between {a} and {b}")
    below = {ch for ch in gate_syl if ch < a}
    out = []
    cp = 0xAC00
    while len(below) + len(out) < GLYPH_A:
        ch = chr(cp)
        if ch >= a:
            sys.exit("not enough filler syllables")
        if ch not in below:
            out.append(ch)
        cp += 28
    return out


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    with open(SRC, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for sid, cells in MAX_CELLS.items():
        if any(len(line) != cells for line in GATE[sid].split(NL)):
            sys.exit(f"sid {sid} is not {cells} cells per line")
    gate_syl = set().union(*(syllables(t) for t in GATE.values()))
    pool = filler(gate_syl)
    k = 0
    for row in rows:
        sid = int(row["sid"])
        row["note"] = (row["note"] + "; " if row["note"] else "") + GLOSSARY_EXEMPT
        if row["note"].startswith(("card:", "staff:")):
            row["ko"] = FONT_TEXT_KO
        elif sid in GATE:
            if GATE[sid].count(NL) != row["jp"].count(NL):
                sys.exit(f"sid {sid}: newline count differs from jp")
            row["ko"] = GATE[sid]
        else:
            lines = []
            for _ in row["jp"].split(NL):
                lines.append("".join(pool[(k + i) % len(pool)] for i in range(PLACEHOLDER_LEN)))
                k += PLACEHOLDER_LEN
            row["ko"] = NL.join(lines)
    if k < len(pool):
        sys.exit("placeholders did not use every filler syllable")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows, {len(pool)} filler syllables -> {out}")


if __name__ == "__main__":
    main()
