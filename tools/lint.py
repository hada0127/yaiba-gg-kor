#!/usr/bin/env python3
"""Lint data/script.csv `ko` against the encoding and layout contract (plan T5).

  lint.py [--csv data/script.csv] [--dev]

Prints one line per error `sid:<n> <rule>: <detail>` (global rules use `sid:-`)
plus `info ...` lines, and exits 1 on any error.
--dev: rows with empty `ko` are only counted (one info line) instead of failing,
for checking a translation in progress. Every other rule is unchanged.
Rules: docs/plan.md section 4 and docs/plan-v7-addendum.md (C2, C7, C8, section B).
"""
import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

import font
import sheet
from bdf import inked_codepoints

ROOT = Path(__file__).resolve().parent.parent
CSV_DEFAULT = ROOT / "data" / "script.csv"
CHARMAP = ROOT / "data" / "charmap.json"
GLOSSARY = ROOT / "data" / "glossary.json"
FONT_DIALOGUE = ROOT / "reference" / "fonts" / "Galmuri11-Condensed.bdf"
FONT_STAFF = ROOT / "reference" / "fonts" / sheet.STAFF_FONT  # authored 8x8 bitmaps, as tools/sheet.py

NEWLINE = "\\n"
MAX_CELLS = 14
MAX_LINES = 2
GLYPH_LIMIT = 960
SHEET_TILES = 55  # tiles 0x95-0xCB; D3: slots 0xC8-0xCB are free while font text is shown
ASCII_TILE_BASE = 0x35  # font tile = code + 0x35
# T1 C2: font tiles overwritten while dialogue is shown, per scene script.
BANNED_TILES = {"0b": (0x63, 0x8F), "0c": (0x74, 0x82), "10": (0x6C, 0x8C),
                "2d": (0x75, 0x94), "30": (0x75, 0x94)}
# Code-driven strings (scene "code <caller> ...") with a known consumer scene: code 6403 (ids 7c-7e)
# runs in the ROUND 34/35 sub-game, scripts 0c -> 0e (docs/success.md G1 flow c34, docs/text-engine.md D5).
# Other callers have no recorded consumer scene; their ASCII is not scene-checked (counted in an info line).
CODE_SCENES = {"6403": ("0c", "0e"), "64d7": ("0c", "0e")}
FULLWIDTH = {"?": "？", "!": "！", **{str(d): chr(0xFF10 + d) for d in range(10)}}
HH_TOKEN = re.compile(r"<[0-9A-Fa-f]{2}>")
HEX_ADDRESS = re.compile(r"0[xX][0-9A-Fa-f]|\$[0-9A-Fa-f]")
FONT_TEXT_NOTE = re.compile(r"^(card|staff):.*max cells (\d+)")


def is_hangul(ch):
    return 0xAC00 <= ord(ch) <= 0xD7A3


def is_kana_kanji(ch):
    cp = ord(ch)
    return (0x3040 <= cp <= 0x30FF or 0x3400 <= cp <= 0x4DBF
            or 0x4E00 <= cp <= 0x9FFF or 0xFF66 <= cp <= 0xFF9F)


def normalize_jp(text):
    """Compose spacing dakuten (ハ゛ -> バ) so glossary terms match the extracted jp."""
    return unicodedata.normalize("NFC", text.replace("゛", "゙").replace("゜", "゚"))


def load_context(glossary_path=GLOSSARY):
    codes = json.loads(CHARMAP.read_text(encoding="utf-8"))["codes"]
    ascii_codes = {ch: int(h, 16) for h, ch in codes.items() if 0x20 <= int(h, 16) <= 0x5A}
    glossary = []
    if Path(glossary_path).exists():
        entries = json.loads(Path(glossary_path).read_text(encoding="utf-8"))
        glossary = [e for e in entries if e.get("status") == "verified"]
    return {
        "ascii": ascii_codes,
        "font_dialogue": inked_codepoints(FONT_DIALOGUE),
        "font_staff": FONT_STAFF,
        "glossary": glossary,
    }


def scene_keys(scene):
    """Consumer scene scripts of a row: `script XX`, or CODE_SCENES for a known code caller."""
    parts = scene.split()
    if len(parts) == 2 and parts[0] == "script":
        return (parts[1],)
    if len(parts) >= 2 and parts[0] == "code":
        return CODE_SCENES.get(parts[1], ())
    return ()


def unknown_scene(row):
    return row["scene"].startswith("code ") and not scene_keys(row["scene"])


def check_dialogue(row, ctx):
    jp, ko = row["jp"], row["ko"]
    errs = []
    if ko.count(NEWLINE) != jp.count(NEWLINE):
        errs.append(("newline-count", f"ko has {ko.count(NEWLINE)} \\n, jp has {jp.count(NEWLINE)}"))
    lines = ko.split(NEWLINE)
    if len(lines) > MAX_LINES:
        errs.append(("line-count", f"{len(lines)} lines > {MAX_LINES}"))
    for i, line in enumerate(lines, 1):
        if len(line) > MAX_CELLS:
            errs.append(("line-width", f"line {i} has {len(line)} cells > {MAX_CELLS}"))
    for tok in HH_TOKEN.findall(ko):
        errs.append(("hh-token", f"{tok} must not appear in ko"))
    for tok in HEX_ADDRESS.findall(ko):
        errs.append(("hex-address", f"address-like token {tok!r}"))
    banned = [BANNED_TILES[k] for k in scene_keys(row["scene"]) if k in BANNED_TILES]
    for ch in sorted(set(HH_TOKEN.sub("", ko.replace(NEWLINE, "")))):
        if is_kana_kanji(ch):
            errs.append(("kana-kanji", repr(ch)))
        elif is_hangul(ch) or ch in FULLWIDTH.values():
            if ord(ch) not in ctx["font_dialogue"]:
                errs.append(("missing-glyph", f"{ch!r} not in Galmuri11-Condensed"))
        elif ch in ctx["ascii"]:
            tile = ctx["ascii"][ch] + ASCII_TILE_BASE
            if any(lo <= tile <= hi for lo, hi in banned):
                fix = f"use {FULLWIDTH[ch]!r}" if ch in FULLWIDTH else "rephrase (no full-width form)"
                errs.append(("scene-banned-ascii",
                             f"{ch!r} (tile 0x{tile:02X}) is overwritten in {row['scene']}; {fix}"))
        else:
            errs.append(("char-not-allowed", repr(ch)))
    return errs


def check_font_text(row, kind, cells, ctx):
    ko = row["ko"]
    errs = []
    if len(ko) > cells:
        errs.append(("font-text-width", f"{len(ko)} cells > map width {cells}"))
    syllables = sorted(ch for ch in set(ko) if is_hangul(ch))
    errs += [("font-text-chars", f"{ch!r} (Hangul and space only)")
             for ch in sorted(set(ko)) if ch != " " and not is_hangul(ch)]
    if kind == "card":
        errs += [("missing-glyph", f"{ch!r} not in Galmuri11-Condensed")
                 for ch in syllables if ord(ch) not in ctx["font_dialogue"]]
    else:
        try:
            font.read_8x8(ctx["font_staff"], syllables)
        except ValueError as e:
            errs.append(("missing-glyph", str(e)))
    return errs


def check_glossary(row, ctx):
    if "glossary-ok" in row["note"]:
        return []
    jp = normalize_jp(row["jp"])
    return [("glossary", f"jp {e['jp']!r} needs ko {e['ko']!r}")
            for e in ctx["glossary"] if normalize_jp(e["jp"]) in jp and e["ko"] not in row["ko"]]


def lint(rows, ctx, dev=False):
    """Return (errors, infos); errors are formatted lines."""
    errors, infos = [], []
    empty = 0
    cards, staff, glyphs = set(), set(), set()
    for row in rows:
        sid, ko = row["sid"], row["ko"]
        found = FONT_TEXT_NOTE.match(row["note"])
        if not ko:
            empty += 1
            if not dev:
                errors.append(f"sid:{sid} ko-empty: no translation")
            continue
        if found:
            kind, cells = found.group(1), int(found.group(2))
            errs = check_font_text(row, kind, cells, ctx)
            (cards if kind == "card" else staff).update(ch for ch in ko if is_hangul(ch))
        else:
            errs = check_dialogue(row, ctx)
            glyphs.update(ch for ch in ko if is_hangul(ch) or ch in FULLWIDTH.values())
        errs += check_glossary(row, ctx)
        errors += [f"sid:{sid} {rule}: {detail}" for rule, detail in errs]
    tiles = 2 * len(cards) + len(staff)
    infos.append(f"info tile-budget: {tiles}/{SHEET_TILES} (cards {len(cards)} syllables x2, staff {len(staff)} x1)")
    if tiles > SHEET_TILES:
        errors.append(f"sid:- tile-budget: {tiles} tiles > {SHEET_TILES}")
    infos.append(f"info dialogue-glyphs: {len(glyphs)}/{GLYPH_LIMIT} distinct 2-byte glyphs")
    if len(glyphs) > GLYPH_LIMIT:
        errors.append(f"sid:- glyph-budget: {len(glyphs)} glyphs > {GLYPH_LIMIT}")
    unchecked = sum(1 for row in rows if unknown_scene(row))
    if unchecked:
        infos.append(f"info scene-unknown: {unchecked} code-driven rows without a recorded consumer scene (ASCII not scene-checked)")
    if dev and empty:
        infos.append(f"info ko-empty: {empty} rows skipped (--dev)")
    return errors, infos


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", default=str(CSV_DEFAULT))
    ap.add_argument("--dev", action="store_true")
    args = ap.parse_args()
    with open(args.csv, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    errors, infos = lint(rows, load_context(), args.dev)
    print("\n".join(errors + infos))
    print(f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
