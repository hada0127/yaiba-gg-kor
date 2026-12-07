#!/usr/bin/env python3
"""Positive and negative cases for tools/lint.py rules (plan T5). Exit 0 when all pass."""
import csv
import io
import sys
import tempfile
from pathlib import Path

import lint

HEADER = "sid,offset,ptr_ids,jp,ko,speaker,scene,note\n"
CTX = lint.load_context(glossary_path="/nonexistent")
CTX_GLOSSARY = {**CTX, "glossary": [{"jp": "ヤイバ", "ko": "야이바", "status": "verified"}]}
failures = []


def rows_of(text):
    return list(csv.DictReader(io.StringIO(HEADER + text)))


def run(text, ctx=CTX, dev=False):
    return lint.lint(rows_of(text), ctx, dev)


def expect(name, text, rule=None, ctx=CTX, dev=False):
    """rule=None: no errors expected; else at least one error with that rule."""
    errors, _ = run(text, ctx, dev)
    rules = [e.split(" ", 2)[1].rstrip(":") for e in errors]
    ok = (not errors) if rule is None else (rule in rules)
    if not ok:
        failures.append(f"{name}: expected {rule or 'no errors'}, got {errors}")


# ko non-empty
expect("ko filled", "0,0,00,あ,가,,script 18,\n")
expect("ko empty", "0,0,00,あ,,,script 18,\n", "ko-empty")
expect("ko empty --dev", "0,0,00,あ,,,script 18,\n", dev=True)
# newline count
expect("newline equal", "0,0,00,あ\\nい,가\\n나,,script 18,\n")
expect("newline missing", "0,0,00,あ\\nい,가나,,script 18,\n", "newline-count")
expect("newline extra", "0,0,00,あ,가\\n나,,script 18,\n", "newline-count")
expect("C8 alias is not a control token", "0,0,00,よ<b0>し,요시,,script 2e,\n")
# width and lines
expect("14 cells", "0,0,00,あ,가나다라마바사아자차카타파하,,script 18,\n")
expect("15 cells", "0,0,00,あ,가나다라마바사아자차카타파하가,,script 18,\n", "line-width")
expect("3 lines", "0,0,00,あ\\nい\\nう,가\\n나\\n다,,script 18,\n", "line-count")
# allowed chars
expect("ascii in font", "0,0,00,あ,가! ABC 123?,,script 18,\n")
expect("full-width forms", "0,0,00,あ,가！？０９,,script 18,\n")
expect("lowercase not in font", "0,0,00,あ,가a,,script 18,\n", "char-not-allowed")
expect("jamo not allowed", "0,0,00,あ,ㄱ,,script 18,\n", "char-not-allowed")
expect("other full-width not allowed", "0,0,00,あ,가，,,script 18,\n", "char-not-allowed")
# per-scene banned ASCII (C2)
expect("? banned in 0c", "0,0,00,あ,가?,,script 0c,\n", "scene-banned-ascii")
expect("？ ok in 0c", "0,0,00,あ,가？,,script 0c,\n")
expect("! ok in 0c (tile 0x56)", "0,0,00,あ,가!,,script 0c,\n")
expect("A banned in 2d", "0,0,00,あ,A,,script 2d,\n", "scene-banned-ascii")
expect("space ok in 30", "0,0,00,あ,가 나,,script 30,\n")
expect("digit 8 banned in 10 (tile 0x6D)", "0,0,00,あ,8,,script 10,\n", "scene-banned-ascii")
expect("digit 1 ok in 10 (tile 0x66)", "0,0,00,あ,1,,script 10,\n")
expect("? ok outside banned scenes", "0,0,00,あ,가?,,script 18,\n")
expect("code 6403 uses its consumer scenes 0c/0e: ? banned", "0,0,00,あ,가?,,code 6403 (id 7c+$C1EE),\n",
       "scene-banned-ascii")
expect("code 6403: ！ ok", "0,0,00,あ,가！,,code 6403 (id 7c+$C1EE),\n")
expect("code caller without a recorded scene: not scene-checked", "0,0,00,あ,가?,,code 64d7 (id 80+$C1EE),\n")
_, infos = run("0,0,00,あ,가,,code 64d7 (id 80+$C1EE),\n0,0,00,あ,가,,code 6403 (id 7c+$C1EE),\n")
if not any("scene-unknown: 1 " in i for i in infos):
    failures.append(f"scene-unknown info wrong: {infos}")
errors, _ = run("0,0,00,あ,가?,,script 0c,\n")
if "use '？'" not in errors[0]:
    failures.append(f"full-width suggestion missing: {errors}")
# kana/kanji, <hh>, hex address
expect("kana", "0,0,00,あ,가あ,,script 18,\n", "kana-kanji")
expect("katakana", "0,0,00,あ,가ア,,script 18,\n", "kana-kanji")
expect("kanji", "0,0,00,あ,가剣,,script 18,\n", "kana-kanji")
expect("hh token in ko", "0,0,00,よ<b0>し,요<b0>시,,script 2e,\n", "hh-token")
expect("0x address", "0,0,00,あ,가 0X1F,,script 18,\n", "hex-address")
expect("$ address", "0,0,00,あ,가 $C0,,script 18,\n", "hex-address")
expect("$ alone ok", "0,0,00,あ,가 $,,script 18,\n")
# glossary
expect("glossary hit", "0,0,00,ヤイハ゛!,야이바!,,script 18,\n", ctx=CTX_GLOSSARY)
expect("glossary miss", "0,0,00,ヤイハ゛!,야바!,,script 18,\n", "glossary", ctx=CTX_GLOSSARY)
expect("glossary-ok note", "0,0,00,ヤイハ゛!,야바!,,script 18,glossary-ok\n", ctx=CTX_GLOSSARY)
expect("glossary term absent", "0,0,00,あ,가,,script 18,\n", ctx=CTX_GLOSSARY)

# font-text rows
CARD = '195,0,,だとう,{ko},,script 18,"card:F1 7x2 words; max cells 7"\n'
STAFF = '199,0,,ほこ,{ko},,script 30,"staff:F6 5x1 words; max cells 5"\n'
expect("card fits", CARD.format(ko="타도 오니"))
expect("card too wide", CARD.format(ko="가나다라마바사아"), "font-text-width")
expect("card ascii", CARD.format(ko="가!"), "font-text-chars")
expect("card full-width", CARD.format(ko="가！"), "font-text-chars")
expect("card empty", CARD.format(ko=""), "ko-empty")
expect("staff fits", STAFF.format(ko="호코 짱"))
expect("staff too wide", STAFF.format(ko="가나다라마바"), "font-text-width")
expect("staff kana", STAFF.format(ko="가ほ"), "font-text-chars")
expect("staff syllable without an authored 8x8 glyph", STAFF.format(ko="호가"), "missing-glyph")
# tile budget (D3: 55): 27 card syllables = 54 tiles + 1 staff = 55 ok; +1 staff = 56 fails
SYL = [chr(0xAC00 + 28 * i) for i in range(27)]
STAFF_SYL = list("호코")  # staff syllables need authored 8x8 glyphs


def budget_fixture(card_syls, staff_syls):
    text = ""
    for i in range(0, len(card_syls), 7):
        text += f'{195 + i},0,,あ,{"".join(card_syls[i:i + 7])},,script 18,"card:F max cells 7"\n'
    for i in range(0, len(staff_syls), 5):
        text += f'{300 + i},0,,あ,{"".join(staff_syls[i:i + 5])},,script 30,"staff:F max cells 5"\n'
    return text


expect("budget 55", budget_fixture(SYL[:27], STAFF_SYL[:1]))
expect("budget 56", budget_fixture(SYL[:27], STAFF_SYL), "tile-budget")
expect("budget counts union", budget_fixture(SYL[:27] + SYL[:7], STAFF_SYL[:1]))
expect("staff spaces are padding", budget_fixture(SYL[:27], [STAFF_SYL[0] + "    "]))
_, infos = run(budget_fixture(SYL[:3], STAFF_SYL[:1]))
if not any("tile-budget: 7/55" in i for i in infos):
    failures.append(f"tile-budget info wrong: {infos}")
# glyph budget
lines = "".join(f"{i},0,00,あ,{chr(0xAC00 + i)},,script 18,\n" for i in range(961))
expect("glyph budget 961", lines, "glyph-budget")
expect("glyph budget 960", "".join(lines.splitlines(True)[:960]))

# CLI: exit code and output format
with tempfile.TemporaryDirectory() as tmp:
    import subprocess
    for text, code in (("0,0,00,あ,가,,script 18,\n", 0), ("0,0,00,あ,,,script 18,\n", 1)):
        path = Path(tmp) / "s.csv"
        path.write_text(HEADER + text, encoding="utf-8")
        proc = subprocess.run([sys.executable, str(Path(__file__).with_name("lint.py")), "--csv", str(path)],
                              capture_output=True, text=True)
        if proc.returncode != code:
            failures.append(f"CLI exit {proc.returncode} != {code}: {proc.stdout}{proc.stderr}")
        if code and "sid:0 ko-empty:" not in proc.stdout:
            failures.append(f"CLI error line format: {proc.stdout}")

if failures:
    print("\n".join(failures))
    print(f"FAIL {len(failures)}")
    sys.exit(1)
print("OK")
