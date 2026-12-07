#!/usr/bin/env python3
"""Product build: original ROM + tracked inputs -> Korean ROM + BPS (docs/plan.md section 4).

  build.py --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" --out output/yaiba-kor.gg \\
           --bps dist/yaiba-kor.bps [--beta] [--csv data/script.csv]

Steps (plan section 4 "빌드 진입점", addendum B/C):
  1 ROM SHA1   2 re-extract vs the owner columns of the csv   3 lint
  4 dialogue glyph numbering   5 font raster (dialogue glyphs, font-text sheet)
  6 sdasz80/sdldz80   7 graphics (tools/gfx.py for every target whose layers exist)
  8 write plan with expected original bytes + overlap check   9 ROM into temp/build/<id>/
  10 full diff vs the original   11 re-extract (225 pointers, font-text maps, sheet, protected streams)
  12 BPS + independent re-apply   13 publish --out, then --bps, only when everything passed.
Before step 1 --out/--bps are checked against the inputs (--rom, --csv, the tracked input
directories) and each other, path aliases resolved; a collision fails the build.
On any failure in steps 0-12 only this invocation's temp/build/<id>/ is removed, existing --out/--bps
stay untouched, the reason and "새 결과를 게시하지 않았음" are printed and the exit code is 1.
Step 13 copies each file next to its destination and renames it over (atomic per file, the copy is
removed if that fails). There is no transaction over the pair (docs/plan-reviews/review-v6.md):
if --bps fails after --out was replaced, the build reports exactly that and exits 1.
--beta lowers only "graphics target without layer" to a warning (plan section 4); targets that
share tiles (catalog shared_targets) are included or skipped together.
A graphics stream that grows past its original size needs relocation (addendum D4), which is not
implemented yet: the build fails.
Dialogue placement (addendum D5): the original pointer table / strings in bank 9 (extract.py coordinates)
are only read for source validation and left untouched; the output table and strings go to bank 0x1F
($8000 table, $81C2 strings) and the renderer's table operand and two bank operands are repointed.
"""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections import namedtuple
from pathlib import Path

import encode
import font
import gfx
import lint
import rle_planar
import sheet
from apply_bps import apply_bps
from extract import CHARMAP, F_ITEMS, PTR_COUNT, ROM_SHA1, owner_rows
from make_bps import make_bps

ROOT = Path(__file__).resolve().parent.parent
ASM = ROOT / "asm"
FONTS = ROOT / "reference" / "fonts"
DIALOGUE_FONT = FONTS / "Galmuri11-Condensed.bdf"
ROM_SIZE = 524_288
TEXT_FILE = 0x7C000                               # bank 0x1F at $8000 (addendum D5)
BANK1F = TEXT_FILE - 0x8000                       # file offset = logical address + BANK1F
OUT_PTR_TABLE = TEXT_FILE                         # 225 x 2 B at $8000
TEXT_START, TEXT_LIMIT = TEXT_FILE + 2 * PTR_COUNT, TEXT_FILE + 0x4000   # strings $81C2-$BFFF
# Renderer operands repointed to the bank 0x1F table: file offset -> (original, new).
TEXT_OPERANDS = {
    0x6DED: ("0fad", "0080"),   # 6dec LD DE,$AD0F  (pointer table)
    0x6DF1: ("09", "1f"),       # 6df0 LD A,9       (bank select before the table read)
    0x6DFD: ("09", "1f"),       # 6dfc LD A,9       (bank select at the character loop head)
}
BODY_FILE = 0x74000                               # bank 0x1D at $8000 (addendum C)
BORDER_ADDR = 0x83F8                              # 8 B, see asm/draw.asm
GLYPH_ADDR, GLYPH_END = 0x8400, 0xC000
BORDER_STREAM, BORDER_FIRST_TILE, BORDER_TILE = 0x18CE1, 0xCC, 0x10B
PROTECTED_STREAMS = (0x185AA, 0x18CE1)            # addendum C6: never edited
# Bridge windows in bank 1 (file offset = logical address) with their original bytes.
HOOK_WINDOWS = {
    0x6E1B: "feb03004d611182fd612182b",
    0x6E2F: "fe653004c66b181bfe703004c66b1813fe953004c66a180bfea03005d6960c1802c62b",
    0x6E5C: "5769",
}

Write = namedtuple("Write", "name off data expected")


class BuildError(Exception):
    pass


# --- 1-3: inputs ---------------------------------------------------------------------------

def load_rom(path):
    rom = Path(path).read_bytes()
    sha1 = hashlib.sha1(rom).hexdigest()
    if sha1 != ROM_SHA1:
        raise BuildError(f"ROM SHA1 {sha1} != {ROM_SHA1}")
    return rom


def load_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check_owner_columns(rom, rows):
    codes = json.loads(CHARMAP.read_text(encoding="utf-8"))["codes"]
    want = [[str(c) for c in r] for r in owner_rows(rom, codes)]
    have = [[r["sid"], r["offset"], r["ptr_ids"], r["jp"]] for r in rows]
    if len(want) != len(have):
        raise BuildError(f"csv has {len(have)} rows, extraction gives {len(want)}")
    for w, h in zip(want, have):
        if w != h:
            raise BuildError(f"owner columns differ from extraction: csv {h} != rom {w}")


def run_lint(rows):
    errors, infos = lint.lint(rows, lint.load_context())
    for line in infos:
        print(line)
    if errors:
        raise BuildError("lint:\n  " + "\n  ".join(errors))


def split_rows(rows):
    """(dialogue rows, font-text items with geometry from extract.F_ITEMS)."""
    by_sid = {int(r["sid"]): r for r in rows}
    items = [{"sid": sid, "off": off, "cols": cols, "rows": nrows, "kind": kind, "ko": by_sid[sid]["ko"]}
             for sid, off, cols, nrows, kind, _, _ in F_ITEMS]
    font_sids = {it["sid"] for it in items}
    return [r for r in rows if int(r["sid"]) not in font_sids], items


# --- 4-6: glyphs, text, assembly -----------------------------------------------------------

def dialogue_glyphs(rows):
    """Distinct non-ASCII characters of every dialogue `ko`, code point order (plan 2.4)."""
    ascii_map = encode.ascii_codes()
    glyphs = sorted({ch for r in rows for ch in r["ko"].replace(encode.NEWLINE, "") if ch not in ascii_map})
    if len(glyphs) > encode.MAX_GLYPHS:
        raise BuildError(f"{len(glyphs)} glyphs > {encode.MAX_GLYPHS}")
    return glyphs


def pack_text(rows, glyphs):
    """(text bytes from TEXT_START, pointer table bytes); strings in sid order, ptr_ids shared."""
    ascii_map = encode.ascii_codes()
    index = {ch: g for g, ch in enumerate(glyphs)}
    ptrs = [None] * PTR_COUNT
    text = bytearray()
    for r in rows:
        addr = TEXT_START + len(text) - BANK1F
        for p in r["ptr_ids"].split(";"):
            ptrs[int(p, 16)] = addr
        text += encode.encode(r["ko"], index, ascii_map)
    if None in ptrs:
        raise BuildError("pointer without a string")
    if TEXT_START + len(text) > TEXT_LIMIT:
        raise BuildError(f"bank 0x1F text {len(text)} B > {TEXT_LIMIT - TEXT_START} B")
    return bytes(text), b"".join(p.to_bytes(2, "little") for p in ptrs)


def assemble(work):
    """Assemble asm/bridge.asm + asm/draw.asm; return {logical address: byte}."""
    if not (shutil.which("sdasz80") and shutil.which("sdldz80")):
        raise BuildError("assembler sdasz80/sdldz80 not found")
    work.mkdir(parents=True)
    for name in ("bridge", "draw"):
        shutil.copy2(ASM / f"{name}.asm", work / f"{name}.asm")
        run_tool(["sdasz80", "-l", "-o", "-s", f"{name}.asm"], work)
    run_tool(["sdldz80", "-i", "hook.ihx", "bridge.rel", "draw.rel"], work)
    image = {}
    for line in (work / "hook.ihx").read_text().split():
        raw = bytes.fromhex(line[1:])
        n, addr, kind = raw[0], raw[1] << 8 | raw[2], raw[3]
        if kind == 0:
            for i in range(n):
                image[addr + i] = raw[4 + i]
    return image


def run_tool(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise BuildError(f"{cmd[0]} failed ({r.returncode}): {r.stdout}{r.stderr}")


def hook_writes(image):
    """Split the assembled image into writes inside the bridge windows and the body code area."""
    windows = [(a, a + len(bytes.fromhex(h))) for a, h in HOOK_WINDOWS.items()] + [(0x8000, BORDER_ADDR)]
    writes = []
    for lo, hi in windows:
        addrs = sorted(a for a in image if lo <= a < hi)
        if not addrs:
            continue
        if addrs != list(range(addrs[0], addrs[-1] + 1)):
            raise BuildError(f"assembled bytes in {lo:#x}-{hi:#x} are not contiguous")
        data = bytes(image[a] for a in addrs)
        if lo < 0x8000:
            writes.append(Write("hook", addrs[0], data, bytes.fromhex(HOOK_WINDOWS[lo])[addrs[0] - lo:][:len(data)]))
        else:
            writes.append(Write("body", BODY_FILE + addrs[0] - 0x8000, data, b"\xff" * len(data)))
    stray = [a for a in image if not any(lo <= a < hi for lo, hi in windows)]
    if stray:
        raise BuildError(f"assembled bytes outside the patch windows: {min(stray):#x}..{max(stray):#x}")
    return writes


# --- 7: graphics ---------------------------------------------------------------------------

def gfx_groups(targets):
    """Target gids that must be included or skipped together (shared_targets names another target)."""
    group = {r["gid"]: {r["gid"]} for r in targets}
    for r in targets:
        for other in group:
            if other in r["shared_targets"].replace(",", " ").split():
                merged = group[r["gid"]] | group[other]
                for gid in merged:
                    group[gid] = merged
    return group


def gfx_writes(rom, beta, catalog_path=gfx.CATALOG):
    """(writes, checks); checks = [(file offset, intended pixels, changeable asset tiles)] for step 11."""
    catalog = list(gfx.load_catalog(catalog_path).values())
    unresolved = [r["gid"] for r in catalog if r["class"] == "unresolved"]
    if unresolved:
        raise BuildError(f"gfx catalog has unresolved rows: {unresolved}")
    targets = [r for r in catalog if r["class"] == "target"]
    ready = {r["gid"] for r in targets
             if all((gfx.GFX_DIR / f"{r['gid']}.{k}.png").exists() for k in ("mask", "ko"))}
    group = gfx_groups(targets)
    included = [r for r in targets if group[r["gid"]] <= ready]
    missing = [r["gid"] for r in targets if r not in included]
    if missing and not beta:
        raise BuildError(f"gfx targets without layer: {missing}")
    for gid in missing:
        print(f"warning gfx-layer-missing: {gid} (kept original, --beta)")
    no_hash = [r["gid"] for r in included if not (r["base_sha256"] and r["out_sha256"])]
    if no_hash and not beta:
        raise BuildError(f"gfx catalog hashes missing: {no_hash}")
    by_asset = {}
    for r in included:
        by_asset.setdefault(gfx.asset_offset(r), []).append(r)
    writes, checks = [], []
    for off, rows in sorted(by_asset.items()):
        stream, pixels, used, _ = gfx.build_stream(rom, rows)
        if len(stream) > used:
            raise BuildError(f"gfx stream {off:#x} grows {used} -> {len(stream)} B: relocation (D4) not implemented")
        tiles = {t - gfx.vram_base_tile(r) for r in rows for t in gfx.allowed_tiles(r)}
        writes.append(Write(f"gfx {off:#x}", off, stream, rom[off:off + len(stream)]))
        checks.append((off, pixels, tiles))
    print(f"info gfx: {len(included)} target(s) in {len(writes)} stream(s), {len(missing)} skipped")
    return writes, checks


# --- 8: write plan -------------------------------------------------------------------------

def text_writes(rows, glyphs):
    """Pointer table + strings into bank 0x1F; every destination byte is expected to be FF."""
    text, table = pack_text(rows, glyphs)
    print(f"info bank 0x1F text: {len(text)}/{TEXT_LIMIT - TEXT_START} B (pointer table {len(table)} B at $8000)")
    return [Write("pointers", OUT_PTR_TABLE, table, b"\xff" * len(table)),
            Write("text", TEXT_START, text + b"\xff" * (TEXT_LIMIT - TEXT_START - len(text)),
                  b"\xff" * (TEXT_LIMIT - TEXT_START))]


def operand_writes():
    return [Write(f"operand {off:#x}", off, bytes.fromhex(new), bytes.fromhex(old))
            for off, (old, new) in TEXT_OPERANDS.items()]


def glyph_writes(rom, glyphs):
    tiles, _, _ = rle_planar.decode(rom, BORDER_STREAM)
    i = BORDER_TILE - BORDER_FIRST_TILE
    border = tiles[i * 32:i * 32 + 8]
    data = b"".join(font.render(DIALOGUE_FONT, glyphs))
    if GLYPH_ADDR + len(data) > GLYPH_END:
        raise BuildError("glyph area overflow")
    print(f"info bank 0x1D glyphs: {len(glyphs)} x 16 = {len(data)}/{GLYPH_END - GLYPH_ADDR} B")
    return [Write("border", BODY_FILE + BORDER_ADDR - 0x8000, border, b"\xff" * 8),
            Write("glyphs", BODY_FILE + GLYPH_ADDR - 0x8000, data, b"\xff" * len(data))]


def font_text_writes(rom, items, cards, staff):
    """Re-encoded sheet stream (in place) + the six word maps."""
    sheet_data = sheet.sheet_bytes(FONTS, cards, staff)
    stream = rle_planar.encode(sheet_data)
    _, orig_len, _ = rle_planar.decode(rom, sheet.STREAM, sheet.SIZE)
    if len(stream) > sheet.STREAM_LIMIT or orig_len != sheet.STREAM_LIMIT:
        raise BuildError(f"sheet stream {len(stream)} B > {sheet.STREAM_LIMIT} B: relocation (addendum B) "
                         "is not implemented; list the reference fields first")
    used = 2 * len(cards) + len(staff)
    print(f"info font-text sheet: {used}/{sheet.TILES} tiles (cards {len(cards)} x2, staff {len(staff)} x1), "
          f"stream {len(stream)}/{sheet.STREAM_LIMIT} B in place")
    writes = [Write("sheet", sheet.STREAM, stream, rom[sheet.STREAM:sheet.STREAM + len(stream)])]
    for it in items:
        size = 2 * it["cols"] * it["rows"]
        orig = rom[it["off"]:it["off"] + size]
        words = [orig[2 * i] | orig[2 * i + 1] << 8 for i in range(size // 2)]
        writes.append(Write(f"map{it['sid']}", it["off"], sheet.map_bytes(it, words, cards, staff), orig))
    return writes


def check_plan(rom, writes):
    """Expected original bytes and no overlapping writes."""
    for w in writes:
        if w.off < 0 or w.off + len(w.data) > len(rom):
            raise BuildError(f"{w.name} @ {w.off:#x}: outside the ROM")
        if len(w.expected) != len(w.data) or rom[w.off:w.off + len(w.data)] != w.expected:
            raise BuildError(f"{w.name} @ {w.off:#x}: original bytes differ from the expected bytes")
    spans = sorted((w.off, w.off + len(w.data), w.name) for w in writes)
    for (a0, a1, an), (b0, b1, bn) in zip(spans, spans[1:]):
        if b0 < a1:
            raise BuildError(f"overlapping writes: {an} [{a0:#x},{a1:#x}) and {bn} [{b0:#x},{b1:#x})")


def apply_writes(rom, writes):
    out = bytearray(rom)
    for w in writes:
        out[w.off:w.off + len(w.data)] = w.data
    return bytes(out)


# --- 10-11: checks on the written ROM ------------------------------------------------------

def full_diff(orig, out, writes):
    if len(out) != ROM_SIZE:
        raise BuildError(f"result is {len(out)} B, not {ROM_SIZE} B")
    planned = bytearray(len(out))
    for w in writes:
        if out[w.off:w.off + len(w.data)] != w.data:
            raise BuildError(f"{w.name} @ {w.off:#x}: written bytes differ from the plan")
        planned[w.off:w.off + len(w.data)] = b"\x01" * len(w.data)
    stray = [i for i in range(len(out)) if out[i] != orig[i] and not planned[i]]
    if stray:
        raise BuildError(f"{len(stray)} byte(s) changed outside the write plan, first at {stray[0]:#x}")


def reextract(orig, out, rows, glyphs, items, cards, staff, gfx_checks=()):
    ascii_map = encode.ascii_codes()
    want = {int(p, 16): r["ko"] for r in rows for p in r["ptr_ids"].split(";")}
    for p in range(PTR_COUNT):
        addr = out[OUT_PTR_TABLE + 2 * p] | out[OUT_PTR_TABLE + 2 * p + 1] << 8
        if not TEXT_START <= addr + BANK1F < TEXT_LIMIT:
            raise BuildError(f"pointer {p:02x} -> {addr:#06x} outside bank 0x1F text")
        try:
            text, _ = encode.decode(out, addr + BANK1F, glyphs, ascii_map)
        except ValueError as e:
            raise BuildError(f"pointer {p:02x}: {e}") from e
        if text != want[p]:
            raise BuildError(f"pointer {p:02x}: re-extracted {text!r} != {want[p]!r}")
    sheet_out, used, _ = rle_planar.decode(out, sheet.STREAM, sheet.SIZE)
    if sheet_out != sheet.sheet_bytes(FONTS, cards, staff) or used > sheet.STREAM_LIMIT:
        raise BuildError("font-text sheet decoded from the result differs from the intended sheet")
    for it in items:
        data = out[it["off"]:it["off"] + 2 * it["cols"] * it["rows"]]
        try:
            drawn = sheet.decode_map(data, it, cards, staff)
        except ValueError as e:
            raise BuildError(f"font-text sid {it['sid']}: {e}") from e
        if drawn != sheet.cells(it["ko"], it["cols"]):
            raise BuildError(f"font-text sid {it['sid']}: map draws {drawn!r}, not {it['ko']!r}")
    for off in PROTECTED_STREAMS:
        _, n, _ = rle_planar.decode(orig, off)
        if out[off:off + n] != orig[off:off + n]:
            raise BuildError(f"protected stream {off:#x} changed")
    for off, pixels, tiles in gfx_checks:
        old, _, _ = rle_planar.decode(orig, off)
        new, _, _ = rle_planar.decode(out, off, len(old))
        if new != pixels:
            raise BuildError(f"gfx stream {off:#x} decoded from the result differs from the intended pixels")
        changed = {t for t in range(len(old) // 32) if old[t * 32:t * 32 + 32] != new[t * 32:t * 32 + 32]}
        if not changed <= tiles:
            raise BuildError(f"gfx stream {off:#x}: tiles {sorted(changed - tiles)} outside the target items changed")


# --- 13: publish ---------------------------------------------------------------------------

def publish(src, dest):
    """Copy next to the destination, then rename over it (an existing file is replaced atomically)."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
    try:
        shutil.copy2(src, tmp)
        os.replace(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)


# --- 0: output paths ------------------------------------------------------------------------

INPUT_DIRS = (ROOT / "original", ASM, ROOT / "data", ROOT / "reference", ROOT / "gfx", ROOT / "tools")


def same_file(a, b):
    """True if the two paths name one file (symlinks, `..`, hard links resolved)."""
    if os.path.realpath(a) == os.path.realpath(b):
        return True
    return os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)


def check_paths(a):
    """--out and --bps must differ from each other and from every input."""
    if same_file(a.out, a.bps):
        raise BuildError(f"--out and --bps are the same file: {a.out}, {a.bps}")
    for flag, path in (("--out", a.out), ("--bps", a.bps)):
        for in_flag, in_path in (("--rom", a.rom), ("--csv", a.csv)):
            if same_file(path, in_path):
                raise BuildError(f"{flag} {path} is the {in_flag} input")
        real = Path(os.path.realpath(path))
        for d in INPUT_DIRS:
            if real.is_relative_to(d.resolve()):
                raise BuildError(f"{flag} {path} is inside the input directory {d.relative_to(ROOT)}/")


def build(a, work):
    check_paths(a)                                                     # 0
    rom = load_rom(a.rom)                                              # 1
    rows = load_rows(a.csv)
    check_owner_columns(rom, rows)                                     # 2
    run_lint(rows)                                                     # 3
    dialogue, items = split_rows(rows)
    glyphs = dialogue_glyphs(dialogue)                                 # 4
    cards, staff = sheet.syllables(items, "card"), sheet.syllables(items, "staff")
    print(f"info syllables: dialogue {len(glyphs)} glyphs, font text {len(cards)} card + {len(staff)} staff")
    writes = glyph_writes(rom, glyphs) + font_text_writes(rom, items, cards, staff)   # 5
    hooks = hook_writes(assemble(work / "asm"))                        # 6
    body = sum(len(w.data) for w in hooks if w.name == "body")
    print(f"info bank 0x1D code: {body}/{BORDER_ADDR - 0x8000} B")
    gfx_w, gfx_checks = gfx_writes(rom, a.beta)                        # 7
    writes += hooks + operand_writes() + text_writes(dialogue, glyphs) + gfx_w
    check_plan(rom, writes)                                            # 8
    rom_path = work / "rom.gg"
    rom_path.write_bytes(apply_writes(rom, writes))                    # 9
    out = rom_path.read_bytes()
    full_diff(rom, out, writes)                                        # 10
    reextract(rom, out, dialogue, glyphs, items, cards, staff, gfx_checks)   # 11
    bps_path = work / "patch.bps"
    bps_path.write_bytes(make_bps(rom, out))                           # 12
    if apply_bps(rom, bps_path.read_bytes()) != out:
        raise BuildError("BPS re-apply differs from the built ROM")
    print(f"info changed bytes: {sum(x != y for x, y in zip(rom, out))}, sha1 {hashlib.sha1(out).hexdigest()}")
    return rom_path, bps_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rom", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bps", required=True)
    ap.add_argument("--beta", action="store_true")
    ap.add_argument("--csv", default=str(ROOT / "data" / "script.csv"))
    a = ap.parse_args(argv)
    base = ROOT / "temp" / "build"
    base.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=base))
    try:
        rom_path, bps_path = build(a, work)
    except Exception as e:  # any failure: nothing is published
        shutil.rmtree(work, ignore_errors=True)
        print(f"BUILD FAILED: {type(e).__name__}: {e}")
        print("새 결과를 게시하지 않았음")
        return 1
    try:
        publish(rom_path, a.out)
    except OSError as e:
        shutil.rmtree(work, ignore_errors=True)
        print(f"PUBLISH FAILED: {a.out}: {e}")
        print("새 결과를 게시하지 않았음 (--out, --bps 둘 다 이전 상태)")
        return 1
    try:
        publish(bps_path, a.bps)
    except OSError as e:
        shutil.rmtree(work, ignore_errors=True)
        print(f"PUBLISH FAILED: {a.bps}: {e}")
        print(f"--out {a.out} 은 새 ROM 으로 바뀌었고 --bps 는 이전 상태 (짝이 맞지 않음)")
        return 1
    shutil.rmtree(work, ignore_errors=True)
    print(f"published {a.out} and {a.bps}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
