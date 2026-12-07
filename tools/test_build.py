#!/usr/bin/env python3
"""Tests for tools/build.py and its helpers (plan T4 verification conditions). Exit 0 when all pass.

Builds use the development fixture (tools/dev_fixture.py -> temp/test_build/fixture.csv),
outputs go to temp/test_build/. Needs the original ROM and sdasz80.
"""
import contextlib
import csv
import io
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import encode  # noqa: E402
import font  # noqa: E402
import sheet  # noqa: E402
from apply_bps import apply_bps  # noqa: E402
from make_bps import make_bps, varint  # noqa: E402

ROOT = build.ROOT
ROM = ROOT / "original" / "Kenyuu Densetsu Yaiba (Japan).gg"
T = ROOT / "temp" / "test_build"
FIXTURE = T / "fixture.csv"
FONT16 = build.DIALOGUE_FONT
FONT8 = build.FONTS / sheet.STAFF_FONT
NOT_PUBLISHED = "새 결과를 게시하지 않았음"
failures = []


def check(name, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{': ' + detail if detail and not ok else ''}")
    if not ok:
        failures.append(name)


def raises(name, fn, *args, match=""):
    try:
        fn(*args)
    except (build.BuildError, ValueError) as e:
        check(name, match in str(e), f"wrong error {e!r}")
        return
    check(name, False, "no error")


def run_build(out, bps, csv_path=FIXTURE, beta=True, rom=ROM):
    """build.main in-process; returns (exit code, printed text)."""
    argv = ["--rom", str(rom), "--out", str(out), "--bps", str(bps), "--csv", str(csv_path)] + (["--beta"] if beta else [])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = build.main(argv)
    return code, buf.getvalue()


def write_csv(path, edit):
    """Copy the fixture with edit(rows) applied."""
    with open(FIXTURE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    edit(rows)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


def build_dirs():
    return set((ROOT / "temp" / "build").glob("*"))


# --- setup ----------------------------------------------------------------------------------
shutil.rmtree(T, ignore_errors=True)
T.mkdir(parents=True)
subprocess.run([sys.executable, str(ROOT / "tools/dev_fixture.py"), str(FIXTURE)], check=True, stdout=subprocess.DEVNULL)
orig = ROM.read_bytes()

# --- success path: rebuild identical, BPS round trip ------------------------------------------
code1, log1 = run_build(T / "a.gg", T / "a.bps")
code2, log2 = run_build(T / "b.gg", T / "b.bps")
check("fixture build succeeds", code1 == 0 and code2 == 0, log1[-500:])
a_rom, b_rom = (T / "a.gg").read_bytes(), (T / "b.gg").read_bytes()
check("rebuild ROM identical", a_rom == b_rom)
check("rebuild BPS identical", (T / "a.bps").read_bytes() == (T / "b.bps").read_bytes())
check("ROM size unchanged", len(a_rom) == build.ROM_SIZE)
check("BPS round trip", apply_bps(orig, (T / "a.bps").read_bytes()) == a_rom)
check("build log has bank usage", "bank 0x1F text" in log1 and "bank 0x1D code" in log1 and "font-text sheet" in log1)

# --- dialogue in bank 0x1F (addendum D5) --------------------------------------------------------
code, log = run_build(T / "p.gg", T / "p.bps", csv_path=ROOT / "data" / "script.csv")
used = [line for line in log.splitlines() if line.startswith("info bank 0x1F text:")]
check("approved translation builds (text over the old bank 9 limit 4,399 B)", code == 0 and used
      and int(used[0].split()[4].split("/")[0]) > 4399, log[-500:])
print(f"     {used[0] if used else 'no bank 0x1F usage line'}")
check("renderer operands repointed", a_rom[0x6DED:0x6DEF] == b"\x00\x80" and a_rom[0x6DF1] == a_rom[0x6DFD] == 0x1F)
check("tile value LD A,9 at 0x6e70 unchanged", a_rom[0x6E70:0x6E72] == orig[0x6E70:0x6E72] == b"\x3e\x09")
check("bridge restores bank 0x1F", b"\x3e\x1f\x32\xbe\xdc\x32\xff\xff" in a_rom[0x6E2F:0x6E52])
check("original bank 9 dialogue area untouched", a_rom[0x26D0F:0x28000] == orig[0x26D0F:0x28000])
check("bank 0x1F table at $8000, strings from $81C2",
      min(a_rom[0x7C000 + 2 * i] | a_rom[0x7C001 + 2 * i] << 8 for i in range(225)) == 0x81C2)

# --- BPS encoder / independent applier --------------------------------------------------------
src, tgt = bytes(range(64)) * 4, bytearray(bytes(range(64)) * 4)
tgt[10:13] = b"xyz"
tgt[255] = 0
check("make_bps/apply_bps synthetic", apply_bps(src, make_bps(src, bytes(tgt))) == bytes(tgt))
# hand-made patch with SourceCopy (back 64) and TargetCopy (overlapping repeat)
body = varint(0 << 2 | 1) + b"A" + varint(3 << 2 | 3) + varint(0 << 1) + varint(1 << 2 | 2) + varint(64 << 1)
p = b"BPS1" + varint(128) + varint(7) + varint(0) + body
want = b"AAAAA" + src[64:66]
p += struct.pack("<II", zlib.crc32(src[:128]) & 0xFFFFFFFF, zlib.crc32(want) & 0xFFFFFFFF)
p += struct.pack("<I", zlib.crc32(p) & 0xFFFFFFFF)
check("apply_bps SourceCopy/TargetCopy", apply_bps(src[:128], p) == want)
raises("apply_bps rejects a wrong source", apply_bps, src[:127] + b"!", p, match="CRC")

# --- failure keeps earlier outputs and leaves no temp dir --------------------------------------
shutil.copy2(T / "a.gg", T / "keep.gg")
shutil.copy2(T / "a.bps", T / "keep.bps")
keep = ((T / "keep.gg").read_bytes(), (T / "keep.bps").read_bytes())
(T / "bad.gg").write_bytes(orig[:-1] + b"\x00")
before = build_dirs()
code, log = run_build(T / "keep.gg", T / "keep.bps", rom=T / "bad.gg")
check("early failure (ROM SHA1) exits 1", code == 1 and "SHA1" in log and NOT_PUBLISHED in log, log)
check("early failure keeps --out/--bps", ((T / "keep.gg").read_bytes(), (T / "keep.bps").read_bytes()) == keep)
check("early failure removes its temp dir", build_dirs() == before)

real_apply = build.apply_writes
build.apply_writes = lambda rom, writes: real_apply(rom, writes)[:0x100] + b"\x5a" + real_apply(rom, writes)[0x101:]
code, log = run_build(T / "keep.gg", T / "keep.bps")
build.apply_writes = real_apply
check("comparison failure (byte outside plan) exits 1", code == 1 and "outside the write plan" in log
      and NOT_PUBLISHED in log, log[-300:])
check("comparison failure keeps --out/--bps", ((T / "keep.gg").read_bytes(), (T / "keep.bps").read_bytes()) == keep)
check("comparison failure removes its temp dir", build_dirs() == before)
check("no stray publish temp files", not list(T.glob(".*.tmp")))

# --- output path collisions fail before anything is written (B1) ----------------------------------
rom_copy, csv_copy = T / "rom_copy.gg", T / "csv_copy.csv"
shutil.copy2(ROM, rom_copy)
shutil.copy2(FIXTURE, csv_copy)
(T / "sub").mkdir()
(T / "rom_link.gg").symlink_to(rom_copy)
inputs_before = (rom_copy.read_bytes(), csv_copy.read_bytes())
collisions = [
    ("--out is --rom", rom_copy, T / "c.bps", "is the --rom input"),
    ("--bps is --rom (.. alias)", T / "c.gg", T / "sub" / ".." / "rom_copy.gg", "is the --rom input"),
    ("--out is --rom (symlink alias)", T / "rom_link.gg", T / "c.bps", "is the --rom input"),
    ("--out is --csv", csv_copy, T / "c.bps", "is the --csv input"),
    ("--bps is --csv", T / "c.gg", csv_copy, "is the --csv input"),
    ("--out is --bps", T / "c.gg", T / "sub" / ".." / "c.gg", "are the same file"),
    ("--out inside an input directory", ROOT / "data" / "t11_collision.gg", T / "c.bps", "inside the input directory data/"),
]
for name, out, bps, match in collisions:
    before = build_dirs()
    code, log = run_build(out, bps, csv_path=csv_copy, rom=rom_copy)
    check(f"collision {name} fails", code == 1 and match in log and NOT_PUBLISHED in log, log[-300:])
    check(f"collision {name} leaves inputs and temp dirs", (rom_copy.read_bytes(), csv_copy.read_bytes()) == inputs_before
          and build_dirs() == before and not (T / "c.gg").exists() and not (T / "c.bps").exists())
(ROOT / "data" / "t11_collision.gg").unlink(missing_ok=True)

# --- publication failure: no temp file left, partial publication reported (F1) -------------------
(T / "dir_out.gg").mkdir()
code, log = run_build(T / "dir_out.gg", T / "d.bps")
check("--out publish failure exits 1, nothing published", code == 1 and "PUBLISH FAILED" in log
      and "둘 다 이전 상태" in log and not (T / "d.bps").exists(), log[-300:])
check("--out publish failure leaves no temp file", not list(T.glob(".*.tmp")))
(T / "dir_bps.bps").mkdir()
code, log = run_build(T / "e.gg", T / "dir_bps.bps")
check("--bps publish failure reports the unmatched pair", code == 1 and "PUBLISH FAILED" in log
      and "짝이 맞지 않음" in log and (T / "e.gg").read_bytes() == a_rom, log[-300:])
check("--bps publish failure leaves no temp file", not list(T.glob(".*.tmp")))

# --- each build failure condition fails (plan section 4) ---------------------------------------
def fails(name, match, **kw):
    code, log = run_build(T / "f.gg", T / "f.bps", **kw)
    check(name, code == 1 and match in log and NOT_PUBLISHED in log and not (T / "f.gg").exists(), log[-400:])


def swap_ptr(rows):
    rows[0]["ptr_ids"], rows[1]["ptr_ids"] = rows[1]["ptr_ids"], rows[0]["ptr_ids"]


def set_ko(sid, ko):
    def edit(rows):
        rows[sid]["ko"] = ko
    return edit


fails("owner columns: pointer ids swapped", "owner columns", csv_path=write_csv(T / "c1.csv", swap_ptr))
fails("lint: empty ko", "ko-empty", csv_path=write_csv(T / "c2.csv", set_ko(3, "")))
fails("lint: kana left in ko", "kana-kanji", csv_path=write_csv(T / "c3.csv", set_ko(3, "가な")))
fails("lint: line too wide", "line-width", csv_path=write_csv(T / "c4.csv", set_ko(3, "가" * 15)))
fails("lint: three lines", "line-count", csv_path=write_csv(T / "c5.csv", set_ko(3, "가\\n나\\n다")))
fails("lint: character not allowed", "char-not-allowed", csv_path=write_csv(T / "c6.csv", set_ko(3, "가\u3164")))
all_ids = ";".join(f"{i:02x}" for i in range(225))
check("bank 0x1F text of exactly 15,934 B fits",
      len(build.pack_text([{"ko": "A" * 15933, "ptr_ids": all_ids}], [])[0]) == 15934)
raises("bank 0x1F text over 15,934 B", build.pack_text, [{"ko": "A" * 15934, "ptr_ids": all_ids}], [],
       match="bank 0x1F text 15935 B > 15934 B")
no_layer = T / "gfx_no_layer"   # every target has layers now: drop one in a copy
shutil.copytree(build.gfx.GFX_DIR, no_layer)
(no_layer / "map_title.ko.png").unlink()
real_gfx_dir, build.gfx.GFX_DIR = build.gfx.GFX_DIR, no_layer
fails("graphics target without layer (release)", "gfx targets without layer", beta=False)
build.gfx.GFX_DIR = real_gfx_dir

catalog = T / "catalog.csv"
text = build.gfx.CATALOG.read_text(encoding="utf-8")
catalog.write_text(text.replace(",excluded,user decision #1", ",unresolved,user decision #1"), encoding="utf-8")
raises("graphics catalog with unresolved row", build.gfx_writes, orig, True, catalog, match="unresolved")
header, title = text.splitlines()[:2]   # only title_kanji (layers exist), its base hash blanked
catalog.write_text(header + "\n" + title.replace("3f6c0406f9675dff285a6500b13a108a32b80943c5f40cbe716a5435cddf5c1e", "")
                   + "\n", encoding="utf-8")
raises("graphics hash missing (release)", build.gfx_writes, orig, False, catalog, match="hashes missing")
groups = build.gfx_groups([r for r in build.gfx.load_catalog().values() if r["class"] == "target"])
check("tile-sharing targets form one group", groups["card_dai"] == groups["retry"] == {"card_dai", "card_wa", "retry"})

real_which = shutil.which
shutil.which = lambda name: None
fails("assembler missing", "assembler sdasz80/sdldz80 not found")
shutil.which = real_which

bad_asm = T / "asm"
shutil.copytree(build.ASM, bad_asm)
(bad_asm / "draw.asm").write_text((bad_asm / "draw.asm").read_text() + "\n        bogus   a, b\n")
real_asm, build.ASM = build.ASM, bad_asm
fails("assembly error", "sdasz80 failed")
build.ASM = real_asm

# unit-level conditions
W = build.Write
raises("patch point expected bytes differ", build.check_plan, orig,
       [W("hook", 0x6E1B, b"\0" * 12, b"\1" * 12)], match="expected bytes")
for off in build.TEXT_OPERANDS:
    raises(f"renderer operand {off:#x} expected bytes differ", build.check_plan,
           orig[:off] + b"\x07" + orig[off + 1:], build.operand_writes(), match="expected bytes")
fixture_rows = build.split_rows(build.load_rows(FIXTURE))[0]
text_plan = build.text_writes(fixture_rows, build.dialogue_glyphs(fixture_rows))
for off in (0x7C000, 0x7C1C2, 0x7FFFF):
    raises(f"bank 0x1F destination {off:#x} not FF", build.check_plan, orig[:off] + b"\x00" + orig[off + 1:],
           text_plan, match="expected bytes")
raises("overlapping writes", build.check_plan, orig,
       [W("x", 0x74000, b"\0" * 4, b"\xff" * 4), W("y", 0x74002, b"\0" * 4, b"\xff" * 4)], match="overlapping")
raises("write outside the ROM", build.check_plan, orig, [W("x", len(orig) - 1, b"\0\0", b"\xff\xff")],
       match="outside the ROM")
plan = [W("x", 0x74000, b"\0" * 4, b"\xff" * 4)]
good = orig[:0x74000] + b"\0" * 4 + orig[0x74004:]
check("full diff passes the planned change", build.full_diff(orig, good, plan) is None)
raises("full diff: size change", build.full_diff, orig, good + b"\xff", plan, match="not 524288")
raises("full diff: byte outside the plan", build.full_diff, orig, good[:5] + b"\x01" + good[6:], plan,
       match="outside the write plan")
raises("full diff: planned byte differs", build.full_diff, orig, good[:0x74001] + b"\x07" + good[0x74002:], plan,
       match="differ from the plan")
raises("assembled bytes outside the windows", build.hook_writes, {0x83F8: 0}, match="outside the patch windows")
raises("assembled bytes not contiguous", build.hook_writes, {0x8000: 0, 0x8002: 0}, match="not contiguous")
raises("more than 960 glyphs", build.dialogue_glyphs,
       [{"ko": "".join(chr(0xAC00 + i) for i in range(961))}], match="961 glyphs")

# re-extract on the built ROM: pointer, font-text map, protected stream
rows = build.load_rows(FIXTURE)
dlg, items = build.split_rows(rows)
glyphs = build.dialogue_glyphs(dlg)
cards, staff = sheet.syllables(items, "card"), sheet.syllables(items, "staff")
check("re-extract passes the built ROM", build.reextract(orig, a_rom, dlg, glyphs, items, cards, staff) is None)
p0 = build.OUT_PTR_TABLE
bad_ptr = a_rom[:p0] + a_rom[p0 + 2:p0 + 4] + a_rom[p0 + 2:]
raises("re-extract: pointer to the wrong string", build.reextract, orig, bad_ptr, dlg, glyphs, items, cards, staff,
       match="pointer 00")
m = items[0]["off"]
bad_map = a_rom[:m + 14] + a_rom[m + 16:m + 18] + a_rom[m + 16:]
raises("re-extract: card map", build.reextract, orig, bad_map, dlg, glyphs, items, cards, staff, match="sid 195")
bad_stream = a_rom[:0x185AB] + b"\x00" + a_rom[0x185AC:]
gw, gchecks = build.gfx_writes(orig, True)
check("graphics: included target re-extracts", build.reextract(orig, a_rom, dlg, glyphs, items, cards, staff, gchecks)
      is None and len(gw) == len(gchecks) >= 1)
raises("graphics: tile outside the target items changed", build.reextract, orig, a_rom, dlg, glyphs, items, cards,
       staff, [(off, px, set()) for off, px, _ in gchecks], match="outside the target items")
raises("re-extract: protected stream changed", build.reextract, orig, bad_stream, dlg, glyphs, items, cards, staff,
       match="protected stream 0x185aa")

# --- encoder / decoder (plan 2.4) ---------------------------------------------------------------
am = encode.ascii_codes()
names = [chr(0xAC00 + i) for i in range(240)]
for g, pair in ((75, "e05b"), (206, "e0de"), (207, "e0df"), (239, "e0ff"), (0, "e010")):
    data = encode.encode(names[g], {c: i for i, c in enumerate(names)}, am)
    text, end = encode.decode(data, 0, names, am)
    check(f"pair {pair} (glyph {g}) encodes and decodes", data.hex() == pair + "00" and text == names[g] and end == 3)
check("second glyph lead E1", encode.glyph_pair(240).hex() == "e110")
for b in (0x5B, 0x70, 0xA0, 0xDE, 0xDF, 0x01, 0x0B, 0x1F):
    raises(f"standalone {b:02x} at a character boundary rejected", encode.decode, bytes([0x41, b, 0]), 0, names, am,
           match="forbidden token")
raises("second byte below 0x10 rejected", encode.decode, bytes([0xE0, 0x0A, 0]), 0, names, am, match="bad pair")
raises("glyph number beyond the list rejected", encode.decode, bytes([0xE0, 0x20, 0]), 0, names[:5], am,
       match="bad pair")
check("valid pair followed by DE is not a dakuten", encode.decode(bytes([0xE0, 0xDE, 0xE0, 0xDF, 0]), 0, names, am)[0]
      == names[206] + names[207])
raises("encode rejects a character without a code", encode.encode, "가é", {"가": 0}, am, match="no code")
raises("glyph 960 has no pair", encode.glyph_pair, 960, match="outside")

# --- font output format and failures -----------------------------------------------------------
g16 = font.render(FONT16, ["가", "？"])
check("8x16 glyph is 16 B with rows 0-1 empty", all(len(g) == 16 and g[:2] == b"\0\0" and any(g) for g in g16))
g8 = font.read_8x8(FONT8, ["호"])
check("8x8 glyph is 8 B with ink", len(g8[0]) == 8 and any(g8[0]))
raises("missing glyph fails", font.render, FONT16, ["\U0001F600"], match="missing")
raises("empty glyph fails", font.render, FONT16, [" "], match="empty glyph")
raises("8x8: staff syllable without an authored glyph fails", font.read_8x8, FONT8, ["가"], match="no authored")

# --- font-text sheet ---------------------------------------------------------------------------
data = sheet.sheet_bytes(build.FONTS, cards, staff)
check("sheet is 55 tiles", len(data) == sheet.SIZE == 1760)
check("sheet tiles are ink, 0, ~ink, 0", all(data[i + 1] == 0 and data[i + 3] == 0 and data[i + 2] == data[i] ^ 0xFF
                                             for i in range(0, len(data), 4)))
raises("sheet over 55 tiles fails", sheet.sheet_bytes, build.FONTS, cards + ["가", "나"], staff, match="> 55")
for it in items:
    words = [orig[it["off"] + 2 * i] | orig[it["off"] + 2 * i + 1] << 8 for i in range(it["cols"] * it["rows"])]
    new = sheet.map_bytes(it, words, cards, staff)
    check(f"map sid {it['sid']} same size, decodes back", len(new) == 2 * len(words)
          and sheet.decode_map(new, it, cards, staff) == sheet.cells(it["ko"], it["cols"]))
raises("text wider than the map fails", sheet.cells, "가나다", 2, match="wider")

shutil.rmtree(T, ignore_errors=True)
print(f"{len(failures)} failure(s)" if failures else "PASS")
sys.exit(1 if failures else 0)
