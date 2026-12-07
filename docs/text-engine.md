# Text engine and asset facts (T1)

ROM: `original/Kenyuu Densetsu Yaiba (Japan).gg` (524,288 B). Addresses are logical Z80 addresses unless written "file".
Evidence lives under `temp/t1/` (git-ignored, ROM-derived). Disassembly: `temp/t1/dis/bank01.txt` (Ghidra Z80, file 0x0000-0x7fff),
renderer excerpt `temp/t1/dis/renderer_6dda.txt`. Scene scripts: `temp/t1/scripts.txt` (from `tools/script_dis.py`).
Runtime: Mesen 2 headless via `tools/emu/run.py --probe <lua>`; probes in `temp/t1/probes/`.

How later scenes were reached: **debug menu only** (no AR codes, no RAM pokes). Title input `temp/t0/inputs/debug.txt`
(2x5, 1x2, 2x5, 1, 1+2 at frames 1260-1416), menu visible ~f1480, Down at f1500 selects ROUND, button 1 = +1,
Start -> title, Start -> game at the chosen entry; then button-1 taps every 45 f to advance text.
Generator: `temp/t1/probes/mkround.py N`; batch `temp/t1/probes/runall.sh` (snapshots every 40 f, 3400 f per entry,
`temp/t1/rounds/rN/`), `runscenes.sh` (script/text/lz/bank log per entry, `temp/t1/scenes/rN/scenes.txt`), ending long run
`temp/t1/rounds/r48long/` (to f16000).

## Facts that change docs/plan.md assumptions (read first)

| # | Fact | Plan item hit | Evidence |
|---|---|---|---|
| C1 | Line 1's upper tile row **is the window's top border row** (nametable row 0, tile 0x10B: top 2 px border, rows 2-7 background). An 8x16 glyph on line 1 must keep those 2 border pixel rows -> 14 usable pixel rows on line 1 (line 2's upper row is a plain blank row, full 16). | 2.2 slot tiles for line 1 | window template 0x5F775, dakuten writes at cursor-0x40 use 0x10D/0x10E (border variants) on line 1 |
| C2 | ASCII tiles are **not constant**: visual/sub-game scripts overwrite parts of 0x56-0x94 while dialogue runs (scene 0b: 0x63-0x8F; 0c: 0x74-0x82 incl. `?`; 10: 0x6C-0x8C; 2d/30: 0x75-0x94). Allowed ASCII must be per scene (lint). | 2.2 "ASCII tiles kept", T2/T6 lint | `temp/t1/probes/dlgbad.py` output; script lz_vram targets in `scripts.txt` |
| C3 | Font tiles are reloaded from ROM (bank 6 streams) **before every scene script starts**; inside a script nothing restores them. The window border/dakuten tiles 0x108-0x10E are part of the same reload. | 2.2 slot reuse is safe across scenes; slots must avoid 0x108-0x10E | `scenes.txt`: 4 bank-6 lz loads precede every `script` event |
| C4 | Timing: the original is safe **by timing, not by DI**. Normal speed: one char per frame-wait, written right after the VBlank IRQ (scanline 215-217). Speed 0 / fast-forward: chars written back-to-back (~2 scanlines/char) with IFF1=1. A Hangul char = 2 tiles x 32 B + addresses (~70 OUTs vs 2) will not fit in the same place; the VBlank IRQ (which sets the VDP address itself) will land inside uploads. | 2.6 "copy 0x6957 policy per tile" | `temp/t1/p_calls/calls.txt`, `temp/t1/p_fast/calls.txt` |
| C5 | Text outside the pointer table exists and is drawn **without the renderer** (raw nametable word maps / 1-byte tile maps): round-card subtitles, title copyright `エノキ`, staff roll `ほこちゃん` / `のひとたち`, debug menu. These need Hangul tiles present in VRAM at that moment (no renderer, no slots). | 1 (G-scope), 2.2 | table "Font text outside the pointer table" |
| C6 | The staff roll builds its own font copy by decoding the **dialogue font streams** 0x185AA (ASCII) and 0x18962 (hiragana) into tiles 0xA1-0x116. If those streams are edited, the credits change too. | 2.2 / T4 | script 30 lz_ram ops at bank 0x11 $BBF8, $BC08 |
| C7 | Window = 14 cells per line (cols 11-24; col 25 is the border), 2 lines; a second `\n` re-targets line 2 (overwrites). | 2.2 (14 cells -> 56 slots), lint | cursor constants 0x7854 / 0x78D4 |
| C8 | Codes 0x70 and 0xB0 (JIS slots of ー) render ッ/っ; they occur 4 times in the corpus where ー was meant. 0x95 renders tile 0x1FF (bug, unused). | 2.4 forbidden tokens: these are in 0x5B-0xDF, fine | renderer 0x6e2f-0x6e51 |

None of C1-C8 blocks the 8x16 dynamic-slot design. C1/C2/C7 become lint/glyph rules, C4 needs DI-guarded per-tile uploads (or yield to VBlank), C5/C6 need a non-renderer Hangul path.

## 1. Renderer flow, callers, replacement boundary (confidence: high)

Entry `0x6dda` (A = string id). Callers (7): `0x117d, 0x5e64, 0x6382, 0x650d, 0x6536, 0x66d7, 0x6caa` (0x6caa = script op 0x0A `text speed,id`).

```
6dda LD BC,($C1DE) ; RES 7,B ; RES 6,B      B = per-char delay (from $C1DF), C reused below
6de2 LD HL,$7854 ; LD ($C1E3),HL            cursor = VRAM 0x3854 (row 1, col 10) | 0x4000 write flag
6de8 HL = $AD0F + 2*A ; bank 9 -> $DCBE,$FFFF ; HL = (HL)   pointer table bank 9, 225 entries
6dfc LD A,9 ; LD ($DCBE),A ; LD ($FFFF),A   bank 9 re-mapped every char (loop head)
6e04 LD A,(HL) ; OR A ; RET Z               0x00 = end
6e07 LD C,8                                 attribute = palette 1
6e09 CP $0A ; JR NZ,6e17 ; cursor=$78D4 ; JR 6e5f    newline (row 3); goes through look-ahead
6e17 CP $A6 ; JR C,6e27                     <- keep: ASCII/katakana go to 6e27
6e1b CP $B0 ; JR NC,6e23 ; SUB $11 ; JR 6e52 ; 6e23 SUB $12 ; JR 6e52    (>= A6 path; E0-FF land here)
6e27 CP $5B ; JR NC,6e2f ; ADD $35 ; JR 6e52   ASCII 0x20-0x5A -> tiles 0x55-0x8F   <- keep
6e2f..6e51  katakana / alias conversions (codes 0x5B-0xA5), 0x96-0x9F do INC C (tile 0x1xx)
6e52 PUSH HL ; cursor += 2 ; CALL 6957 ; POP HL       write tile (A low, C high) at cursor
6e5f INC HL ; LD A,(HL) ; CP $DE / CP $DF            look-ahead dakuten/handakuten
6e69/6e78  line 1 (L < $D6): tiles 0x10D/0x10E (mark + border); line 2: 0x108/0x109; written at cursor-$40, C+1
6e90 INC HL
6e91 LD A,B ; OR A ; JP Z,6dfc              delay 0 -> next char immediately
6e96 C=B ; loop: CALL 6ccd (frame wait) ; ($C018 & $B0) -> B=0 (fast) ; DEC C ; JR NZ ; JP 6dfc
```

Replacement boundary (instruction-aligned):
- **Keep** `0x6e17-0x6e1a` (`CP A6 / JR C,6e27`) so ASCII still reaches `0x6e27`. Lead bytes `E0-FF` fall through to `0x6e1b`.
- **Free for the bridge:** `0x6e1b-0x6e26` (12 B, starts and ends on instruction boundaries; only codes >= 0xA6 reach it)
  and `0x6e2f-0x6e51` (35 B, only codes 0x5B-0xA5 reach it; dead once the text contains only ASCII + Hangul pairs).
  No real jump targets an address inside these ranges except the renderer's own internal branches (6e23 from 6e1d; 6e2f from 6e29; 6e37/6e3f/6e47/6e50 inside the block). Ghidra also shows `JP NC/JP M,0x6e4d` at 0x4bca/0x4cc6/0x4cec/0x4d38, but those are data tables mis-decoded as code (surrounding bytes are 3-byte table records).
- **Keep** `0x6e27-0x6e2e` (ASCII), `0x6e09-0x6e16` (newline), `0x6e52-0x6e5e` (cursor+write), `0x6e5f-0x6e90` (look-ahead), `0x6e91-0x6eae` (delay/fast).
- Bridge return: jumping to `0x6e5f` with HL on the pair's second byte makes the look-ahead inspect the **next token's** first byte, so `S = DE/DF` is never eaten (plan 2.6 wants pairs to bypass look-ahead; returning to `0x6e91` with `INC HL` done by the bridge is the simplest equivalent and also skips it).
- Slot 1: written only at `0x0082` (init FFFE=1), IRQ `0x013c` (FFFE=2 for the sound driver) / `0x0153` (restore FFFE=1), and `0x0437-0x0447` (under DI). The IRQ always restores 1 before EI/RET, so **slot 1 = bank 1 whenever the renderer runs**. Runtime: `$FFFE` only ever written with 01/02 in all 49 runs (`scenes.txt`).
- Banks: slot-2 writes seen 0x00-0x1C only; banks 0x1D-0x1F are all 0xFF and never mapped (no code/script operand >= 0x1D). Bank 0x1D (file 0x74000) is free for the body.

## 2. Font tiles (confidence: high)

- 2-colour tiles: plane 0 = glyph (colour 1, white), plane 2 = inverse (colour 4, blue), planes 1/3 = 0; palette 1 (set from 0x5F80B). Frame tiles 0x90-0x93 use plane 3.
- Tile map: 0x55 space, 0x56-0x8F `! " # $ % & ' ( ) ▶ + , - . / 0-9 : ; < = > ? ◎ A-Z` (0x59 draws ¥), 0x90-0x93 frame, 0x94 ×, 0x95 を,
  0x96-0x9E ぁぃぅぇぉゃゅょっ, 0x9F-0xCB あ-ん, 0xCC 。 0xCD 「 0xCE 」 0xCF 、 0xD0 ・ 0xD1 ヲ, 0xD2-0xDA ァ-ッ, 0xDB-0x107 ア-ン,
  0x108 ゛ 0x109 ゜ 0x10A ┐ 0x10B top border 0x10C │ 0x10D ゜+border 0x10E ゛+border.
- Storage: 4 rle_planar streams in bank 6, loaded by the table loader `0x41a7/0x41ad` (table 0x3FC5 indexed by `$C015`) and before every scene script:

| stream (file) | VRAM | tiles | input bytes |
|---|---|---|---|
| 0x1859D | 0x0AA0 | 0x55 | 13 |
| 0x185AA | 0x0AC0 | 0x56-0x94 (63) | 952 |
| 0x18962 | 0x12A0 | 0x95-0xCB (55) | 895 |
| 0x18CE1 | 0x1980 | 0xCC-0x10E (67) | 1003 |

  `tools/rle_planar.py` decodes them byte-exact vs VRAM (`temp/t0/render_probe/vram.bin`).
- Kana range usable for dynamic slots inside dialogue: **0x95-0x107 (115 tiles)**; 0x108-0x10E must stay (window template + dakuten).

## 3. Window (confidence: high)

- Before every text, `0x6940` (from script op 0x0A at 0x6c9a, and code 0x5e5f etc.) copies the 15x5 word template from bank 0x17 $B775 (file 0x5F775) to nametable 0x3816 (rows 0-4, cols 11-25) under DI. **The whole text area is cleared per string**, so ASCII/space cells need no upper-row write (plan 2.6 option applies).
- Layout: portrait cols 6-10 rows 0-4 (tiles 0x14-0x2C, uploaded by the IRQ from banks 0x0B/0x0C); text cols 11-24 (**14 cells**); col 25 right border 0x10C; row 0 top border 0x10B; row 4 bottom border.
  Line 1 = row 1 (its dakuten row = row 0 = border row, see C1); line 2 = row 3 (dakuten row 2, blank 0x55).
- Max 2 lines; extra `\n` restarts line 2. vscroll is set so nametable row 0 is the screen's top row (script `scroll_set 00 c8`).

## 4. Other users of kana tiles, reloads (confidence: high for dialogue scenes, medium for stages)

- Reload: bank-6 font streams are re-decoded before every scene script (C3) and at title/game start.
- Overwrites while a script runs (dialogue still shown): intro s00 overwrites 0xA6-0x10E (no dialogue); s0b 0x63-0x8F; s0c 0x74-0x82; s10 0x6C-0x8C; s2d/s30 0x75-0x94; s30 also writes a space glyph into 0xA0 (い) and 0x55 for the staff roll after its last dialogue; sub-game/visual scripts s05, s15, s20-s25, s31 overwrite 0x100-0x10E; s1b overwrites 0x55-0xAA.
- Stage HUD (code 0x097a..): 0x190CC -> 0x04E0, 0x19A60 -> 0x12A0 (0x95-0x9C), table 0x0900/0x091E -> 0x13A0 (0x9D-0xA8). Stage tile sets also cover 0x0520-0x1FDF. **No dialogue was observed while a stage is loaded** (text events = 0 in all R entries; the code-driven text ids 0x46-0x4B, 0x7B-0x83, 0xA1-0xA6 are called from sub-game/boss scripts that keep the font).
- Dialogue snapshots (491) never showed a window cell using a non-font tile while text was visible (`temp/t1/probes/dlgbad.py`; the hits listed there are stale windows during fades).
- Other screens that read kana tiles straight from VRAM: round-card subtitles (script start, right after the reload), title copyright (エノキ), debug menu. Staff roll uses its own copy (C6).

## 5. Inventory outside the pointer table (confidence: medium-high)

Static search (all scene-script tilemap/lz operands, code-driven tilemaps) and runtime (49 debug entries + boot + ending to f16000, `temp/t1/fontscan.txt`, distinct-screen sheets `temp/t1/rounds/d_r*.png`) agree; every font-text row found at runtime is in the table below and every pixel item in `data/gfx_catalog.csv`.

### Font text outside the pointer table

| id | screen / consumer | location (file) | encoding, length rule | jp | proposed class |
|---|---|---|---|---|---|
| F1 | round card 1, script 18 | 0x5F85D, 7x2 | raw nametable words (tile\|attr<<8), row 0 = dakuten row (0x108/0x109/0x55), row 1 = glyphs; fixed size from the script operand (cols x 2), placed at VRAM 0x3A5A | だとうオニマル | target |
| F2 | round card 2, script 1f | 0x5F879, 11x2 | same, VRAM 0x3A54 | でんせつのたまをさがせ | target |
| F3 | round card 3, script 27 | 0x5F8A5, 7x2 | same, VRAM 0x3A5A | カグヤあらわる | target |
| F4 | round card 4, script 2b | 0x5F8C1, 10x2 | same, VRAM 0x3A56 | なぞのちていていこく | target |
| F5 | title copyright, script 31 | 0x26CB8, 13x4 | 1-byte font tile numbers, attr 0x08 (palette 1), no dakuten row | ◎ G.AOYAMA・/SHOGAKUKAN・/TX・TVH・エノキ/◎ SEGA 1994 | excluded proposed (legal notice; `エノキ` = licensor name) - decide |
| F6 | staff roll, script 30 | 0x72A09, 5x1 | words, tile = 0xE0 + index in the hiragana stream (0x18962 order), attr 0x08 | ほこちゃん (producer credit) | target |
| F7 | staff roll, script 30 | 0x72A13, 5x1 | same | のひとたち (after "HIDAKA") | target |
| F8 | staff roll text, script 30 | 0x72554-0x729B9 (16 maps 15x5 / 16x5) | 1-byte tiles: ASCII = 0xA1 + (c-0x21), 0x1F = ・ | English credits | excluded |
| F9 | debug menu (hidden, title input code) | frame 0x12068 18x15; ROUND names ptr table bank 4 $AC6D (49 x 10x2, file 0x12CCF-0x1344F); きょく $A2BF (16); わざ $9FE0 (4, 8x2); たま $9DBE (13, 10x2) | raw nametable words incl. dakuten row; drawn by code 0x0ef5-0x10c9 via 0x3858 | こんふぃぎゅれーしょん, round/music/move/orb names | excluded proposed (hidden debug UI, not reachable in normal play; we use it only as a QA tool) - decide |
| F10 | title / HUD / continue | 0x26CFD (PRESS START BUTTON), 0x26CF8 SCORE, 0x26CF4 TOP SCORE, 0x26CEC CONTINUE | 1-byte font tiles | English | excluded |

F1-F4, F6-F7 need Hangul tiles that exist when the map is drawn (no renderer). Simplest consumer path: pre-render those few syllables into fixed tiles at the scene's font load and rewrite the word maps (same size). Proposed assignment: T2 extracts them into `data/script.csv` (`note` = consumer), T6 translates, T4 writes maps + tiles.

### Pixel assets

Historical (T1 snapshot; current catalog: 15 rows = target 11, excluded 4, unresolved 0 after the G-scope decision and TG). See `data/gfx_catalog.csv` (then 14 rows): target 7 (title 剣勇伝説, title ヤイバ balls, 第, 話, 再挑戦!, map 日本国宝伝説, map compass 北東南西), excluded 4 (YAIBA logo, GAME OVER, digits, SEGA), unresolved 3 (orb kanji: intro sword orbs, さいごのせんたく orbs x2).

Proposed G-scope for the 3 unresolved orb rows: **target** if decision #1 is read literally (kanji -> Korean), otherwise **excluded** as diegetic emblems (each orb is a 24x24 sprite with one kanji: 火/氷/雷/金/水/..., same motif as the manga). Recommendation: target only intro + choice screen orbs if TG-PoC shows a one-syllable Hangul fits 16x16 inside the orb; else excluded with that reason.

## 6. Codes 0x5B-0x70, consumers of 0xE0-0xFF (confidence: high)

- 0x5B-0x64 -> tiles 0xC6-0xCF (aliases of り る れ ろ わ ん 。 「 」 、), 0x65 ・, 0x66 ヲ, 0x67-0x6F ァ-ッ, **0x70 ッ** (JIS ー slot). 0x95 -> tile 0x1FF (bug), 0xA0 ん alias, **0xB0 っ** (JIS ー slot).
  Corpus use: `<64>` x1 (sid 18, id 12), `<70>` x1 (sid 169, id c7), `<b0>` x3 (sids 168, 179, 194; ids c6, d1, e0). Kept as `<hh>` tokens in `data/charmap.json`.
- 0xE0-0xFF: only through the renderer's >= 0xB0 rule (SUB 0x12 -> tiles 0xCE-0xED); unused in the 195 strings.
  The pointer table $AD0F is referenced by one instruction in the whole program (`0x6dec`), so the renderer is the only consumer.

## 7. Timing (confidence: high)

- Entry: IFF1 = 1 at `0x6dda` and in `0x6957` (probe `calls.lua`). No DI anywhere in the renderer.
- IRQ: only the VBlank IRQ is used (VDP reg 0 = 0x06: line IRQ off; `lineirq_total=0` in all 49 runs). Handler 0x0038 -> 0x00a1 reads VDP status, uploads portrait chunk / SAT ($D780) / palettes / scroll (sets the VDP address itself), maps FFFE=2 + FFFF=3 for the sound driver, restores FFFE=1 and FFFF from `$DCBE` (0x02f5), EI/RET.
- `0x6957` (the only VDP writer for text, called only by the renderer): `OUT ($BF),L / OUT ($BF),H / PUSH IX POP IX POP AF / OUT ($BE),A / PUSH IX POP IX / PUSH AF LD A,C / OUT ($BE),A` -> ~39-44 cycles between data writes.
- Normal speed (B>0): each char after a frame wait -> written at scanline 215-217 (VBlank, just after the IRQ); first char at entry line (13 / 92 observed). Fast path: `$C018 & 0xB0` (edge-triggered: taps, not hold) sets B=0 -> rest of the string written back-to-back from line ~216, ~2 scanlines per char. Speed byte 0x00/0x80 (e.g. script 03, ending) -> B=0 from the start (bits 7/6 are flags).
- Conclusion for the body: upload each tile with the 0x6957 spacing and DI around "set address + 32 data writes" (IRQ is only VBlank; a held-off IRQ is serviced right after EI), or upload only right after the frame wait. Pick in P1 by measurement.

## 8. String id -> scene / call order (confidence: high for 159 sids, inferred for 36)

`qa/context/index.csv`: one row per unique string (`sid` = offset order, 195 rows), `ptr_ids`, scene (script number or code caller), portrait, speaker guess (all marked 추정), and how it was reached (debug entry, frame, match score). Screenshots: `temp/t1/context/sid_NNN.png` (159, not committed). Script order within a scene = id order in `temp/t1/scripts.txt`.
Not reached (36): script 08 (ids 39-3f), script 04 alt branch (43-45), code table 0x119a (47-4b), script 0b branch (74-78), code 0x6403 (7c-7e), 0x64d7 (82-83), 0x65cc (a1-a6), script 14 (a7), plus 4 strings whose `<hh>` tokens defeated the screen matcher (sids 18, 168, 169, 194; their scenes 1a, 30, 30, 2e were reached). Use forced id injection (plan 1) for these.

## 9. Routes (confidence: medium)

The debug ROUND list (`temp/t1/probes/round_names.txt`, $C006 = 0..48) is the game's scene sequence:
0 opening V, 1 さんちゅうのもり R, 2 むさし V, 3 らいじんけん S, 4 ケロざえもん V, 5 カゲトラ S, 6 おにまるじょう V, 7 でてこいおにまる V, 8 こじろう B, 9 まいったこじろう V, 10 ふゆうおにまる V, 11 ラウンド2スタート V, 12 びわこ R, 13/15/17/19/21/23 へいとう map V, 14 しこく R, 16 なら R, 18 あそ R, 20 かわなかじま R, 22 ほっかいどう R, 24 とうほく R, 25 じゅうべえ R, 26 あたりだま V, 27 ふじのかこう R, 28 さいごのせんたく S, 29 ラウンド3スタート V, 30 つきのかいぶ R, 31 ケッコー S, 32 さやか らち V, 33 つきのないぶ R, 34 さやか キス V, 35 りゅうじんけん S, 36 かぐや げきたい V, 37 ラウンド4スタート V, 38 ピラミッドもり R, 39 ちていとし R, 40 そうち ほうそう V, 41 ふうじんXらいじん S, 42 はおうけん V, 43 しょうのすけ S, 44 りゅうのめざめ V, 45 りゅうのせなか R, 46 おにまるとかいわ B, 47 おにまる B, 48 ending (V visual, R stage, S sub-game, B boss).
All 49 entries were entered and ran 3400 frames each (stages were not played to completion). Fail paths seen: 再挑戦! (script 16) and CONTINUE (script 02/03).
Branches (unverified): script 08 (dragon-god speech "きみにはなかまをおもいやる…") vs script 07 are both started by code near 0x628d/0x629e - probably the outcome of さいごのせんたく (entry 28). One ending script (30); no second ending found statically (scripts 0x18-0x31 indexed by `$C015`).

## 10. Graphics compression (confidence: high)

- Format "rle_planar" (`tools/rle_planar.py`): byte N (lanes), then per lane segments until 0x00: `c & 0x80` -> literal of `c & 0x7F` bytes (0x80 = 256), else run of the next byte `c` times. Lane i byte k -> dest + i + k*N. No back-references; output size = lanes x lane length (no explicit length, no buffer limit except VRAM 16 KB / RAM 0xCA00 buffer for lz_ram).
- Consumers: `0x3a0f` (to VRAM via `0x3a26`, each byte via RST 0x10 address set), `0x3a4f` (same, every byte bit-reversed by `0x3aa3` = horizontal flip), `0x39d5` (to RAM via `0x39ec`; script op 0x20 `lz_ram` -> RAM 0xCA00 then copied with a `$C1E7` transform, used by the staff roll). All callers wrap the decode in DI/EI.
- All target streams use `0x3a0f` without flip (script op 0x12 `lz_vram`): 0x24040 (title), 0x5F298 (cards/retry), 0x40020 (map), 0x5C020 / 0x2500A (intro orbs), 0x6E08D / 0x4509A (choice orbs). Each was decoded byte-exact vs the VRAM snapshot of its scene.
- Pointers: the 3-byte operand (src word + bank byte) of each script op 0x12 in bank 0x11 (e.g. title: op at $A745 -> operand file 0x46746-0x4674A; cards: $A8BC/$ABAB/$B05A/$B318; map: $AC4D/$AC85/$ACBD/$ACF5/$AD2D/$AD65; retry: $A878).
- Streams are packed back-to-back with their tilemaps (e.g. 0x24040 ends exactly at 0x24EF2, 0x5F298 at 0x5F727): a larger re-encode must move to free space (banks 0x1A from file 0x6A688, 0x1B from 0x6F9DB, 0x1C from 0x73BE3, 0x1D-0x1F) and update the operand(s).
- **Not canonical**: a run of n can also be written as a literal, literals can be split, so many encodings decode to the same bytes. Round-trip tests must compare decoded pixels, not bytes.
- Same consumer interpretation: every stream above is reached only through op 0x12 -> 0x3a0f (static: handler of op 0x12 calls 0x3a0f; runtime: all `lz` events were logged at 0x3a0f entry).

## G-scope decision (orchestrator, 2026-12-07)

Basis: user decision #1 ("Yaiba는 영문 유지. 한자와 일본어는 한국어로.").

| item | class | reason / assignment |
|---|---|---|
| Pointer-table dialogue, 195 unique strings | target | T2 → T6 → T4 (renderer hook) |
| F1–F4 round-card subtitles | target | font text outside renderer → T2 extracts into `data/script.csv` (`note` = consumer), T6 translates, T4 writes fixed Hangul tiles + same-size word maps |
| F6–F7 staff-roll kana (ほこちゃん, のひとたち) | target | same path as F1–F4; beware C6 (staff roll decodes the dialogue font streams) |
| F5 title copyright line incl. `エノキ` | excluded | legal notice / licensor name, kept verbatim like the rest of the © line |
| F9 debug/config menu | excluded | hidden debug UI, not reachable in normal play; used only as QA tool |
| F8, F10 English text | excluded | English (user decision #1) |
| gfx: title_kanji, title_yaiba_kana, card_dai, card_wa, retry, map_title, map_compass | target | TG |
| gfx: intro_orbs, orb_choice_bg, orb_choice_obj (orb kanji) | target | literal reading of decision #1; TG-PoC must show a legible one-syllable Hangul fits — if not, escalate to user (do not silently exclude) |
| gfx: yaiba_logo, game_over, digits, sega_logo | excluded | English / numerals |

Unresolved: 0. Denominator: 195 dialogue strings + 6 font-text items + 10 pixel items.

## T4 — build facts (2026-12-07)

Build: `tools/build.py` (plan section 4 steps 1-13). Checked ROM for everything below: development-fixture build
`temp/dev/yaiba-dev.gg` SHA1 `54af679ecaab663b0d56b938311b92af4f00ac46` (`python3 tools/dev_fixture.py` ->
`temp/dev/fixture.csv`, then `python3 tools/build.py --rom ... --out temp/dev/yaiba-dev.gg --bps temp/dev/yaiba-dev.bps
--beta --csv temp/dev/fixture.csv`, exit 0). The fixture keeps the approved font-text rows (195-200) and replaces only
dialogue `ko`; the product csv does not build yet (bank 9 text 5,658 B > 4,399 B). Hook, wrapper and body bytes do
not depend on the text, so the checks below hold for any successful build of the same `asm/`.
**Superseded in part by D5** (section "D5 뱅크 의존 확인" below): the text now lives in bank 0x1F, the bridge restores
`TEXT_BANK = 0x1F` (part 2 `LD A,1Fh`) and the renderer operands `0x6ded-0x6dee`, `0x6df1`, `0x6dfd` changed; the
table below is the bank 9 era record.

### 훅 최종 배치 검증

Commands (Ghidra 12.1.4 Z80, `tools/ghidra/disasm.sh`, each exit 0), outputs in `temp/t4/dis/`:
```sh
tools/ghidra/disasm.sh temp/dev/yaiba-dev.gg 0x6dda 0x6dda 0xd6 temp/t4/dis/dev_renderer_6dda.txt
tools/ghidra/disasm.sh temp/dev/yaiba-dev.gg 0x74000 0x8000 0xa2 temp/t4/dis/dev_body_8000.txt
tools/ghidra/disasm.sh temp/dev/yaiba-dev.gg 0x6957 0x6957 0x18 temp/t4/dis/dev_6957.txt
tools/ghidra/disasm.sh "original/Kenyuu Densetsu Yaiba (Japan).gg" 0x6dda 0x6dda 0xd6 temp/t4/dis/orig_renderer_6dda.txt
```
Address mapping: bank 1 file offset = logical address (slot 1 is always bank 1 while the renderer runs, section 1);
body file `0x74000` -> `$8000` (bank 0x1D in slot 2).

| item | final placement (from the built ROM) | check |
|---|---|---|
| bridge part 1 | `6e1b LD E,A / INC HL / LD D,(HL) / PUSH HL / PUSH BC / LD A,1Dh / LD (DCBE),A / 6e25 JR 6e2f` | starts after `6e19 JR C,6e27` (kept), ends at `6e26`; `6e27` (ASCII `CP 5Bh`) is byte-identical |
| bridge part 2 | `6e2f LD (FFFF),A / CALL 8000 / POP BC / POP HL / LD A,9 / LD (DCBE),A / LD (FFFF),A / INC HL / 6e40 JP 6e91` | pair consumed at once (`INC HL`, `LD D,(HL)`, final `INC HL`), bank order `$DCBE` then `$FFFF` both ways, BC/HL restored, return to `6e91 LD A,B` (delay/fast path), look-ahead `6e5f` skipped |
| ASCII wrapper | `6e43 DI / CALL 6957 / EI / RET` | `6e49` is the original `JR NC,6e50` boundary (9 dead original bytes `6e49-6e51` kept) |
| changed CALL | `6e5b CALL 6e43` (operand `6e5c-6e5d` was `57 69`) | target = wrapper; `6957-696e` byte-identical to the original (`dev_6957.txt` = G1 `poc_6957.txt`) |
| body | `$8000-$80A1` (162 B): calls `806a` (tile address), `807d` (glyph rows), `8093` (raw rows), `809b` (`OUT (BEh),A / PUSH IX / POP IX / RET`); external `CALL/JP 6e43` (wrapper) for both name-table words; reads border at `$83F8`, glyphs at `$8400` | every tile upload `DI ... EI`, name-table words through the wrapper |

`diff orig_renderer_6dda.txt dev_renderer_6dda.txt` differs only at `6e1b-6e26`, `6e2f-6e48` and the `6e5b` operand.
`dev_renderer_6dda.txt`, `dev_body_8000.txt`, `dev_6957.txt` are identical to the G1 files `temp/poc/dis/poc_*.txt`.
The build's full-diff step (step 10) additionally proves no other byte of bank 1 changed.

### Font-text sheet (addendum B, D3)

- Sheet: 55 tiles (cards 24 syllables x 2 + staff 7 x 1), stream re-encoded to 747 B <= 895 B, written in place at
  `0x18962`; no reference field changes, so no relocation list was needed. The remaining 148 original bytes up to
  `0x18CE1` are unreferenced and left as they were.
- Staff-roll blank cell: tile `0xA0` (the staff roll's own space tile; the English credits encode space as 0xA0 and
  script 30 writes a blank glyph there), because all 55 sheet tiles are glyphs.
- Card text shorter than its map is centred, extra cell on the right (F3 6/7, F4 9/10 -> left-aligned).
- `$C1E7` transfer (staff path): lz_ram (`0x6c4d`) decodes into RAM `0xCA00` and stores the VRAM target in `$C1FD`
  (`0x5C00` for the sheet) and `$C1E7 = 4`; `0x6840` then copies 0x200-byte chunks via the buffer `0xDA80`, uploaded
  by the IRQ. Observed on the original ROM: VRAM `0x1C00..+1760` at the time ほこちゃん is shown = RAM `0xCA00..+1760`
  after the decode, byte for byte (identity copy). The same holds on the patched ROM with the Hangul sheet.
- **D3 confirmed by execution** (`tools/qa/sheet_check.py`, original and patched ROM, debug ROUND 0/11/29/37 and 48):
  the dialogue renderer never runs while a card subtitle or F6/F7 is in the name table, and the patched body writes
  no slot tile 0xC8-0xCB in those frames. Card subtitles are present f1809-1964 / 1919-2074 / 2099-2257 / 2179-2342
  and the first text of the scene starts 44-45 frames after they leave; F6 f4237-4465, F7 f7195-7423 (original
  4238-4466 / 7196-7424), after the last dialogue of script 30 ends at f4052. Sheet budget raised to 55 in `tools/lint.py` and `tools/sheet.py`.
  Evidence: `qa/evidence/54af679ecaab663b0d56b938311b92af4f00ac46/font_sheet.json` (named `index.json` before T11 B4).

## D5 뱅크 의존 확인 (2026-12-07)

D5: 대사 포인터 표 + 문자열을 뱅크 9(`$AD0F`/`$AED1`)에서 빈 뱅크 `0x1F`(`$8000` 표, `$81C2` 문자열)로 옮긴다. 그러면 렌더러가
도는 동안·끝난 뒤 슬롯 2 에 9 대신 `0x1F` 가 남는다. 먼저 확인할 것 (a)(b)(c) 결과: **의존 없음 → 종료 복원 변경은 넣지 않았다.**
증거 `temp/d5/`(커밋 안 함): 정적 `temp/d5/probes/bankdep_static.py`(Ghidra 목록 `temp/t1/dis/bank01.txt` 위에서 흐름을 따라가며
`LD (0xffff),A` 를 만나기 전의 `$8000~$BFFF` 즉값·주소·슬롯 2 호출을 모음), 동적 `temp/d5/probes/bankdep.lua` + `run_bankdep.sh`
(`$FFFF` 쓰기로 현재 뱅크를, `$DCBE` 를 마지막으로 쓴 PC 로 "누가 고른 뱅크인가"를 추적하고, 뱅크 9 또는 `0x1F` 가 걸린 동안
렌더러 `0x6dda~0x6eae` 밖 PC 가 `$8000~$BFFF` 를 읽으면 PC 별로 모음), 요약 `temp/d5/probes/summarize.py <orig|kor>`.

### (a) `$AD0F` 와 문자열 영역을 읽는 곳
- 정적: 뱅크 0/1 전체 목록에서 `$AD0F~$BFFF` 를 즉값·주소로 쓰는 명령 14개. `0x6dec LD DE,$AD0F`(렌더러) 하나만 대사 표이고, 나머지는
  다른 뱅크를 고른 뒤의 포인터(`0x0af2`·`0x0dcc`·`0x4150` `$B0C4` 뱅크 6, `0x2c97` `$B683`·`0x300c` `$B477` 뱅크 4,
  `0x687e` `$B82B`·`0x694b` `$B775` 뱅크 0x17), 범위 상수(`0x2202 LD HL,$BF48` → `0x2c57 CP L / CP H`), 데이터를 코드로 잘못 푼 것
  (`0x5164`, `0x7dca`, `0x7f17`, `0x7f1b`, `0x7f23`)이다.
- 동적(원본, 아래 53회): 뱅크 9 가 걸린 동안 렌더러 밖에서 읽은 주소는 전부 `$8000~$AD0E`(표 앞 영역: PC `3861/3865/38c7/3a10/3a27/3a38/6ace/6add/6ae6`,
  그 뱅크를 고른 곳은 스크립트 명령 `6abd/6c3a/6db6/6dcc`). `$AD0F` 이상을 렌더러 밖에서 읽은 적 0회.

### (b) 슬롯 2 가 `0x1F` 로 남아도 되는가
정적(흐름 추적, 슬롯 2 뱅크를 다시 고르는 `LD (0xffff),A` 에서 그 경로를 끝냄):
- 렌더러 안 글자 지연 `0x6ccd` 와 그 하위(`0x0820`, `0x6eaf`, `0x696f`, `0x6980`, `0x6764`, `0x72fc`, `0x7479` 와 그 아래, 315명령):
  슬롯 2 참조 1곳 `0x75c6 LD DE,$8000` — `0x7605~0x760a` 에서 뱅크 4 를 고른 뒤 `0x760d` 에서 읽음. **렌더링 도중 의존 없음.**
- 렌더러 호출자 7곳(`0x117d, 0x5e64, 0x6382, 0x650d, 0x6536, 0x66d7, 0x6caa`)의 복귀 뒤 흐름과 그 호출자들(4단계까지):
  슬롯 2 참조는 `0x686a $A5AF`(뱅크 0x11 `0x6873` 뒤 읽음), `0x687e $B82B`(0x17), `0x6228/0x6235 $A54C/$A560`(0x11),
  `0x75c6`(뱅크 4), `0x6dec`(렌더러 재진입 — 스스로 텍스트 뱅크를 고름)뿐이고 모두 읽기 전에 뱅크를 고른다.
  스크립트 명령 `0x0A`(`0x6caa`)는 해석기가 넣어 둔 복귀 주소 `0x69de`(`0x69f9 PUSH`)로 돌아가고, `0x69de~0x69e3` 이 다음 명령을
  읽기 전에 뱅크 0x11 을 고른다. **복귀 뒤 의존 없음.**
- 위 정적 추적이 못 따라간 곳 — `0x6382` 이 든 함수의 호출자(표로만 불림), 간접 분기 `0x0776 JP (HL)`·`0x5d95 JP (HL)`, 작업 전환
  `0x0233`(태스크별 뱅크 저장 없음) — 은 아래 「(b) 보완 — 간접 분기·표 호출 이어짐·작업 전환 (T11 B5)」에서 하나씩 닫았다.

동적(같은 입력을 원본·제품 ROM 에, 흐름: G1 의 a18 보통 지연·b18 빠른 경로·d02 지연 0 + 재진입 + CONTINUE·c34 0c/0e 지연 0 + 재진입,
그리고 디버그 ROUND 0~48 각 3400프레임 버튼 1 연타):
`temp/d5/probes/run_bankdep.sh <rom> <orig|kor>` 각 53회, 전부 mesen exit 0.

| 항목 | 원본 (뱅크 9) | 제품 `40ead2aa…` (뱅크 0x1F) |
|---|---|---|
| 렌더러 안 텍스트 뱅크 읽기 | 13,985 | 13,628 |
| **렌더러가 고른 텍스트 뱅크를 렌더러 밖 PC 가 읽음** (렌더링 중 다른 태스크 + 복귀 뒤) | **0** | **0** |
| `$AD0F` 이상(원본)·뱅크 0x1F 전체(제품)를 렌더러 밖에서 읽음 | 0 | 0 |
| 다른 코드가 직접 고른 뱅크 9 읽기 (`$8000~$AD0E`, 위 (a)의 PC 9개) | 53회 모두 | 53회 모두, 같은 PC |
| 텍스트 호출 순서(렌더러 진입 id 열) | — | 51회 원본과 같음, 2회 다름(아래) |

- 다른 2회는 ROUND 34·35(장면 0e 서브게임, 버튼 1 을 45프레임마다 연타). 원본은 두 번 돌려도 같은 순서였다(`temp/d5/dyn2/`).
  제품은 대사 길이가 달라 시작 프레임이 1~2프레임씩 밀리다가 같은 연타가 다른 게임 상태에 떨어져 서브게임 결과(id `7b`/`7f`/`80` 반복
  횟수)가 갈린다. 호출되는 id 는 같은 묶음이고 그 동안에도 위 의존 읽기는 0 → 뱅크 의존이 아니라 글자 시간 차이로 본다 (원인 (unverified)).
  G1 에서도 0e 는 원본끼리 대조가 성립하지 않아 표시 확인만 했다(docs/success.md G1).
- 화면 대조: G1 흐름 4개는 docs/success.md 「G1 재확인 — D5」(VRAM·CRAM·IRQ·PSG·VDP 쓰기 위치).
- 결론: 렌더링 도중·복귀 뒤 모두 텍스트 뱅크 의존 없음 → D5 의 종료 복원 변경(`0x6e04~0x6e06` 가로채기)은 **넣지 않았다**.
  (T11 B5 에서 남은 경로를 아래처럼 닫은 뒤에도 같은 결론.)

### (b) 보완 — 간접 분기·표 호출 이어짐·작업 전환 (T11 B5, 2026-12-07)

질문: 렌더러가 텍스트 뱅크를 고른 순간부터 다음 명시적 뱅크 선택까지("창") 렌더러 아닌 코드가 슬롯 2 를 읽는가.
증거 `temp/b5/`(커밋 안 함, 제품 ROM 은 이 브랜치에서 다시 빌드한 `665ee521a3c066ecc90e2ff3aa6daa8bf5945212`):
- 정적: `temp/b5/probes/window_walk.py` — `bankdep_static.py` 의 복사본, 바뀐 점 세 가지(이어짐 깊이 8, 방문 집합을 (주소, 깊이)로 잡아
  호출된 함수 안에서 먼저 만난 `RET` 도 이어짐으로 따라감, `0x043f` 는 경로 끝으로 치지 않음 — 아래 1) + 경로를 끝낸 선택 지점·선택 전에
  만나는 태스크 시작(`CALL 0x0176`)·양보(`CALL 0x0233`) 목록. 목록은 `temp/t1/dis/bank01.txt` 에서 Ghidra 가 어긋나게 푼
  `0x658f~0x66ee` 를 `tools/ghidra/disasm.sh <orig> 0x6590 0x6590 0x160 temp/b5/dis/orig_6590.txt`(exit 0) 로 바꿔 끼운
  `temp/b5/dis/bank01_merged.txt`. 결과 원문 `temp/b5/window_*.txt`.
- 동적: `temp/b5/probes/bankdep_b5.lua`(아래 5), `run_b5.sh <rom> <orig|kor>`(D5 와 같은 53흐름), `run_b5_sub.sh`(서브게임 추가 흐름),
  요약 `summarize_b5.py <orig|kor>` → `temp/b5/summary_*.txt`.

**1) 뱅크 선택 불변식과 태스크 구조**
- 뱅크 0/1 의 `LD (0xffff),A` 60곳 중 57곳은 바로 앞이 `LD (0xdcbe),A`(그림자 → 실제 순), 1곳(`0x02f8`)은 `$DCBE` 를 읽어 되돌리는 복원. 예외 2곳: IRQ `0x0141`(뱅크 3, 사운드
  드라이버 `0x4000` 호출용 — 끝에 `0x02f5` 가 `$DCBE` 로 되돌림)과 `0x043f`(`0x0437` 사운드 명령, DI 안에서 뱅크 3, 되돌리지 않음 → 다음 IRQ
  가 `$DCBE` 로 되돌림). 그래서 어느 시점이든 유효한 선택은 "마지막 `$DCBE` 쓰기"(사운드 구간 제외)다.
- 스케줄러: `0x0233`(양보)은 레지스터·SP 만 태스크별로 저장(`$DCA4+2n`)하고 뱅크는 저장하지 않는다. 다음 태스크로는 `0x02b8 LD SP,HL` →
  `0x02da` 에서 IRQ 직후면 `0x02eb~0x02f8`(`$FFFF ← $DCBE`), 아니면 `0x02e2` 그대로 넘어간다. 즉 재개된 태스크는 **직전에 돈 코드가
  남긴 선택**을 본다. 태스크는 번호 순(0→6)으로 한 틱에 한 번씩 돈다(`0x0277~0x02bc`, 틱 = `$C0BA` 2 IRQ).
- 태스크 표(`0x030d` 진입, `0x031d` 스택): 0 `0x058a`(본 흐름), 1 `0x1338`·2 `0x2ab9`·3 `0x3abc`(액션 스테이지), 4 `0x5779`, 5 `0x5d36`
  (서브게임), 6 `0x67bc`(스크립트 장면). 시작은 `0x0176` 뿐이고 그 호출은 부팅(`0x0098`, 태스크 0)과 아래 `0x0776` 표 대상뿐. `0x0867` 이
  태스크 1~6 을 모두 죽인다(`0x01c9` x6).

**2) `0x0776 JP (HL)` — 모드 표**
- 표 `0x0777` 4칸, 첨자 `$C014` = 라운드 표 `0x04f7`(라운드 0~48; `$C013` 은 `0x067c~0x06ac` 에서 0x31 이 되면 0 으로) 의 둘째 바이트. 49칸 값은 전부
  0~3. 대상: 0 → `0x0791`(태스크 1·3·2 시작), 1 → `0x0785`(5), 2 → `0x078b`(4), 3 → `0x077f`(6). 넷 다 `LD A,n / CALL 0x0176 / RET`.
  `0x0176` 은 RAM `$DCA0/$DCA3/$DCB4`·태스크 스택과 뱅크 0 표 `0x0305/0x030d/0x031d` 만 만진다 → **슬롯 2 읽기 없음**(walk 80명령, 0건).
- 불변식: `0x0776` 으로 가는 길(`0x05a7→0x072e`, `0x05eb→0x073b`, `0x0643/0x06b5→0x0723`)은 모두 그 전에 `0x0867` 을 지난다
  (`0x0723` 첫 명령, `0x05d7`, `0x05f9`, `0x0658`, 부팅). 그래서 살아 있는 태스크 = 태스크 0 + **한 모드의 태스크들**.
- 렌더러 직접 `CALL` 7곳(`JP` 없음)과 해석기 `0x69a7` 호출 14곳의 소속: 태스크 0 — `0x117d`, `0x0e0e/0x0e4a/0x1127/0x1173/0x1209/0x121f`;
  태스크 5 — `0x5e64/0x6382/0x650d/0x6536/0x66d7`, `0x5e92/0x5f03/0x620e/0x6251/0x6395/0x6516/0x66e0`; 태스크 6 — `0x67cf`.
  태스크 1~4 진입에서의 walk 에는 렌더러(`0x6dec`)가 없다(물체 처리 간접 분기 `0x2798/0x4a53/0x5ba3` 의 대상은 열거하지 않음 —
  동적으로 134회(원본·제품 각 67) 전부 렌더러 진입 태스크는 0·5·6 뿐). 태스크 0 의 대사 흐름(`0x1106` ← `0x05e8`, `0x11dc/0x112d` ← `0x060a/0x060f`,
  타이틀 `0x0df7` ← `0x058d`)은 전부 `0x0867` 뒤라 **그때 살아 있는 태스크는 0 하나**.

**3) `0x5d95 JP (HL)` / `0x5d43 JP (HL)` — 서브게임 표**
- 태스크 5 는 `0x5d7a~0x5d95` 에서 표 `0x5d96 + 4*$C015` 의 {프레임 처리, 시작 처리} 를 읽어 프레임 처리를 `$C1E5` 에 두고 시작 처리로
  뛴다(복귀 주소 `0x5d39` 를 PUSH). 그 뒤 `0x5d39 CALL 0x0233` → `0x5d3c~0x5d43` 이 `0x5d39` 를 PUSH 하고 `JP ($C1E5)`.
  `$C014=1` 라운드(3·5·28·31·35·41·43)의 `$C015` = 0~6, 표는 `0x5db1` 에서 끝난다(`0x5db2` 는 코드). 7칸:
  0 `5dca/5ec7`, 1 `5efa/5f0a`, 2 `6164/62c0`, 3 `62d4/63a4`, 4 `63d8/6552`, 5 `6590/66ef`, 6 `5efa/5f42`.
- `$C1E5` 쓰기는 `0x5d89`(이 표), `0x685d`(`0x6840`, 태스크 6 `0x67cc` 만 부름), `0x6c6a`(스크립트 명령, `$CA00`) 뿐 → 태스크 5 의 `JP ($C1E5)`
  대상은 위 프레임 처리 6개.
- walk(enter, `window_enter.txt`): 프레임 처리 6개 + `0x5d39` 묶음 1,771명령 — 슬롯 2 즉값은 전부 포인터를 만든 뒤 뱅크를 고르고 나서 읽는다:
  `0x6228/0x6235`(0x11 `0x6248` → `0x38be`), `0x686a`(0x11 `0x6873` → `0x6876`), `0x687e`(0x17 `0x6891` → `0x38be`), `0x75c6`(4 `0x760a` →
  `0x760d`), `0x6dec`(렌더러 자체). 시작 처리 7개 130명령 — `0x686a` 뿐. 선택 전 태스크 시작 없음.

**4) `0x6382` 함수 호출자의 이어짐(과 같은 모양의 `0x5e64/0x650d/0x66d7`)**
- 세 곳 모두 프레임 처리 안의 `CALL 0x6dda` 뒤 `SET 6,($C001) / RET`, `RET` 은 위 표 호출의 `0x5d39` 로 간다 → `CALL 0x0233`(렌더러의
  선택이 걸린 채 양보). 다음에 도는 건 태스크 순서상 태스크 0 이고, 루프(`0x05ad~0x05c4`, `0x0650~0x0655`, `0x0819~0x0846`)는 RAM 만 읽는다.
  `$C001` 비트 6 을 보고 `0x05c7` 가지로 가면: `0x05d7`/`0x05f9` `0x0867`(태스크 5 종료) → `0x0437`·`0x4759`·`0x0cbe`·`0x07d1`(RAM·VDP)
  → `0x1106`/`0x11dc`/`0x112d` 가 각각 `0x6866` 을 불러 **`0x6873` 에서 뱅크 0x11 을 무조건 고른 뒤** `$A5AF` 를 읽는다(`0x11dc` 의 `RET Z`
  가지는 `0x060f→0x112d→0x1149 CALL 0x6866`). 태스크 5 가 죽기 전에 한 번 더 돌면 `JP ($C1E5)` 로 같은 프레임 처리에 들어가는데, 3)의
  walk 대로 선택 전 슬롯 2 읽기가 없다.
- `0x6536`(도우미 `0x6522`, `$C1DF=0` 으로 부르고 되돌림; 호출 `0x6403/0x6422/0x64d7`·`0x65cf`): 뒤는 `0x640d`/`0x65e8` 의 `0x6866`
  선택, 또는 `0x6516`/`0x66e0 CALL 0x69a7` — `$C1DF>0` 이면 선택 없이 돌아와 `0x5d39` 양보 → 같은 프레임 처리 재진입(3) — 또는 `0x5ea5`
  (서브게임 끝, `SET 4,($C000)`) → 태스크 0 `0x0650` 가지가 `0x0867` 뒤 `0x0676 CALL 0x2e8f` 에서 뱅크 0x19(`0x2ea1`) 또는 `0x2ec1` 을
  고른 다음에야 `0x06b5 CALL 0x0723` 으로 새 태스크를 띄운다. walk(cont) `0x6403/0x6422/0x64d7/0x65cf` 결과 `window_6522.txt`.
- `0x117d`(태스크 0): 뒤는 `0x1182` 대기 양보(태스크 0 혼자) → `0x473e/0x45dc/0x0cbe`(RAM 팔레트) → `0x0612` `0x0437` → `JP 0x058a` →
  `0x0df7→0x3386→0x3393` 이 **`0x339b` 에서 뱅크 0x13 을 무조건 고른다** → 그 뒤에야 `0x05a7` 에서 태스크 시작. 이 경로(이어하기 소진 게임 오버)는
  서브게임 무입력 흐름 `s3i/s5i/s43i` 에서 실행됐다(아래 표).
- 스크립트 명령 `0x0A`(`0x6caa`)는 기존 결론대로 `0x69de` 선택(0x11)으로 끝난다. 그 전 대기 `0x6cb6~0x6ccb` 에서 양보하는 동안 도는 건
  태스크 0 루프(위)와 렌더러 자신의 태스크뿐.

**5) 작업 전환 `0x0233` — 창 안에서 누가 도나**
- 렌더러는 글자마다 지연(`0x6e99 CALL 0x6ccd`, 안에서 `0x6cf8` 양보) 뒤 `JP 0x6dfc` 로 텍스트 뱅크를 다시 고르고 읽는다 → 렌더링 도중
  렌더러는 다른 태스크가 바꾼 뱅크에 의존하지 않는다.
- 창 안에서 돌 수 있는 것: (i) 렌더러 태스크가 5·6 일 때 태스크 0 루프 — 위 4) 대로 RAM 만, 루프를 떠나는 두 가지(`$C001` 비트 6,
  `$C000` 비트 4)는 슬롯 2 를 읽기 전·태스크를 띄우기 전에 `0x6873`·`0x2ea1/0x2ec1`·`0x339b` 에서 고른다. 태스크 6 에서 렌더러를 부르는
  명령 `0x0A` 는 `0x69de`(0x11 선택)로 돌아간 뒤에야 `0x69a7` 을 끝내므로, 태스크 6 이 `$C000` 비트 4 를 세우는 `0x67f6` 때는 렌더러의 선택이
  이미 풀려 있다. (ii) 렌더러 태스크 자신(태스크 5 의 프레임 처리 재진입 — 3),
  태스크 6 은 명령 `0x0A` 안에 있음). (iii) 렌더러 태스크가 0 이면 다른 태스크 없음(2). (iv) IRQ `0x00a1`: 자기 선택 `0x0141` 전까지
  `$D780`·`$D980`·`$DA80`·`$DB20` RAM 버퍼만 `OUTI` 로 보낸다(`0x038e` 표 `0x039c` 6칸 `0x03a8~0x03d9` → `0x362f/0x372f/0x37af/0x37ef`,
  `0x3602/0x3610`; walk 413명령 + 6칸 각각 0건).
- 원본에도 있는, D5 와 무관한 낡은 선택 읽기 1건: 타이틀 메뉴 `0x0ed1` 이 `0x0ee0` 에서 뱅크 4 를 고르고, 뒤 프레임들에서 `0x10ea`
  (`LD DE,$9D86` → `0x10fc` 표 읽기)·`0x3858` 이 그 뱅크를 그대로 읽는다. 그동안 살아 있는 태스크는 0 하나이고 렌더러는 돌지 않는다 —
  원본·제품 같은 PC·같은 횟수(아래 표).

동적 `bankdep_b5.lua`: 선택 = `$FFFF` 쓰기(IRQ `0x0141` 은 건너뜀, `0x02f8` 복원은 그때의 `$DCBE` 쓴 곳으로), 태스크 조각 = `0x02b8` 실행.
슬롯 2 읽기마다 **dep**(선택한 곳이 렌더러 `0x6dda~0x6eae`인데 읽는 PC 는 렌더러가 아님; 제품은 뱅크 0x1D 본체 `$8000~$80A1` 도 렌더러로 침)와
**stale**(선택이 지금 조각 이전 — 다른 태스크나 양보 전의 선택)를 모으고, 렌더러 진입 호출자·태스크, 서브게임 처리 14곳·모드 대상 4곳·
태스크 진입 7곳 실행, 렌더러의 선택이 걸린 채 재개된 태스크를 센다. 흐름은 D5 와 같은 53개(G1 4 + ROUND 0~48, 버튼 1 연타) + 서브게임
라운드 7개 x {무입력 6000프레임, 버튼 2 30프레임마다 6000프레임} 14개, 원본·제품 각각.

| 항목 | 원본 | 제품 `665ee521…` |
|---|---|---|
| **dep 읽기** (렌더러가 고른 뱅크를 렌더러 밖에서 읽음: 렌더링 중 다른 태스크·0x6ccd 하위·IRQ·복귀 뒤) | **0** | **0** |
| 실행 | 67회(53 + 서브게임 14), 전부 마지막 프레임까지 보고 기록 | 67회, 같음 |
| stale 읽기 | PC `1102/1104/3861/3865` 만(65개 흐름), 선택 `0x0ee8`(뱅크 4, 타이틀 메뉴), 태스크 0 | 같은 PC·같은 횟수(1,649/1,649/32,460/32,460) |
| 렌더러의 선택이 걸린 채 재개된 태스크 | 0: 6,277 / 5: 3,671 / 6: 1,608 | 0: 6,297 / 5: 3,668 / 6: 1,591 |
| 렌더러 호출 지점 7곳 (실행 횟수) | `117d`(태스크 0) 3, `5e64` 20, `6382` 7, `650d` 4, `6536` 24, `66d7` 9(태스크 5), `6caa` 태스크 0·5·6 20·305·250 | 7곳 모두, `6536` 26·`6caa` 21·300·250 |
| 서브게임 시작·프레임 처리 14곳, 모드 대상 4곳, 태스크 진입 7곳 | 전부 실행 | 전부 실행 |

- 렌더러 호출 횟수가 조금 다른 곳(`6536`, `6caa`)은 D5 때 본 서브게임 0e 의 연타 결과 차이(글자 시간)와 같은 종류다. 그 흐름에서도 dep 0.

**결론:** 세 경로 모두 창 안에서 렌더러 아닌 코드가 슬롯 2 를 읽지 않는다 — 간접 분기 대상은 표로 전부 열거했고 선택 전 슬롯 2 즉값이
없으며, `0x6382` 류의 이어짐은 양보 → 태스크 0(RAM 만) → `0x6873`/`0x2ea1`/`0x2ec1`/`0x339b` 선택으로 닫히고, 작업 전환으로 창 안에
도는 태스크는 태스크 0 루프와 렌더러 자신의 태스크뿐이다. 남은 한계: 정적 walk 는 즉값 포인터만 보므로 RAM 포인터를 통한 읽기는 동적
dep 0 으로만 덮는다(흐름 밖 상태는 (unverified)); 태스크 1~4 물체 간접 분기 대상의 렌더러 도달 여부는 동적으로만 확인. **의존 없음 →
D5 종료 복원 변경은 넣지 않는다.**

### (c) 뱅크 `0x1F` 를 다른 코드가 쓰는가
- 원본 파일 `0x7C000~0x7FFFF` 는 전부 `FF`. 정적: `LD (0xffff),A` 60곳 중 즉값은 3·4·6·9·A·D·F·10·11·12·13·17·18·19 뿐이고, 변수 값
  (`(HL)` 스크립트 피연산자 5곳, 레지스터 6곳)은 T1 실행에서 `0x1C` 이하만 나왔다(1절).
- 동적: 원본 53회에서 `$FFFF=0x1F` 쓰기 0회. 제품 ROM 에서는 렌더러(`0x6df5`, `0x6e01`), 브리지(`0x6e3c`), 그 값을 되돌리는 `0x02f8`
  (`$DCBE` 복원)뿐.

### 최종 배치 역어셈블 (제품 ROM)
```sh
tools/ghidra/disasm.sh output/yaiba-kor.gg 0x6dda 0x6dda 0xd6 temp/d5/dis/kor_renderer_6dda.txt
tools/ghidra/disasm.sh output/yaiba-kor.gg 0x74000 0x8000 0xa2 temp/d5/dis/kor_body_8000.txt
tools/ghidra/disasm.sh output/yaiba-kor.gg 0x6957 0x6957 0x18 temp/d5/dis/kor_6957.txt
tools/ghidra/disasm.sh "original/Kenyuu Densetsu Yaiba (Japan).gg" 0x6dda 0x6dda 0xd6 temp/d5/dis/orig_renderer_6dda.txt
```
(각 exit 0, ROM SHA1 `40ead2aa2982259bdabe5b5e9d40ab63afac3ced`.) 원본 대비 렌더러 차이는 T4 의 세 곳(브리지 앞·뒤+래퍼, `0x6e5b` 피연산자)에
더해 D5 의 네 곳뿐:

| 위치 | 원본 | 제품 |
|---|---|---|
| `0x6dec` (피연산자 `0x6ded~0x6dee`) | `LD DE,0xad0f` | `LD DE,0x8000` |
| `0x6df0` (피연산자 `0x6df1`) | `LD A,0x9` | `LD A,0x1f` |
| `0x6dfc` (피연산자 `0x6dfd`) | `LD A,0x9` | `LD A,0x1f` |
| `0x6e37` 브리지 복귀 `TEXT_BANK` | (T4: `LD A,0x9`) | `LD A,0x1f` |

`0x6e70 LD A,0x9`(타일 값)는 그대로. 뱅크 전환 순서 `$DCBE`(`0x6df2`/`0x6dfe`/`0x6e39`) → `$FFFF`(`0x6df5`/`0x6e01`/`0x6e3c`) 유지.
본체(`kor_body_8000.txt`)·`0x6957`(`kor_6957.txt`)은 T4 `dev_*.txt` 와 같다. 원본 대비 바뀐 파일 구간: 렌더러 `0x6ded~0x6dfd`·`0x6e1b~0x6e48`·
`0x6e5c~0x6e5d`, 시트 `0x18963~`, title_kanji `0x24043~`, 카드 맵 `0x5f85d~`, 스태프 맵 `0x72a09~`, 뱅크 0x1D `0x74000~`,
뱅크 0x1F `0x7c000~0x7d7db`(표 450B + 문자열 5,658B). 원래 대사 영역 `[0x26d0f, 0x28000)` 은 원본 그대로.

### 배치 (빌드 좌표)
- 원본 추출 좌표(`tools/extract.py` `PTR_TABLE 0x26D0F`, `TEXT_END 0x27E4E`, `BANK9`)는 원본 검증(빌드 2단계 소유 열 대조)에만 쓴다.
- 출력 좌표(`tools/build.py`): 표 `OUT_PTR_TABLE = 0x7C000`(`$8000`), 문자열 `0x7C1C2~0x7FFFF`(`$81C2~$BFFF`, 15,934B), 남는 바이트 `FF`.
  표·문자열 쓰기는 대상 전체가 `FF` 라는 기대 바이트 검사를 걸고, 렌더러 피연산자 3곳(`TEXT_OPERANDS`)은 원본 바이트 검사 후 쓴다.
  브리지 `TEXT_BANK` 는 `asm/bridge.asm` 의 상수(훅 창 기대 바이트 검사에 포함).

### 대사 225 포인터 강제 호출 표시 (T8 도구)
`python3 tools/qa/dump_all_strings.py --rom output/yaiba-kor.gg` (exit 0): 타이틀 Start → script 18 첫 대사(f1656)에서 세이브스테이트를 잡고,
id 0~224 마다 그 상태로 되돌려 렌더러 진입 `0x6dda` 에서 A 에 id 를 넣어 그린다(속도는 장면 값 `05`, 문자열 끝 + 2프레임에 캡처).
창 워드 56개와 슬롯 타일을 제품 ROM 의 뱅크 0x1F 문자열·뱅크 0x1D 글리프로 계산한 기대값과 대조: **225/225 OK**, 줄 넘침·3번째 줄 0.
스크린샷 `qa/evidence/40ead2aa2982259bdabe5b5e9d40ab63afac3ced/sid_<sid>_id<id>.png`(커밋 안 함), 판정 `strings.json`(T11 B4 이전 이름 `index.json`). 225장 전부 눈으로도 봤고 깨진 글자·잘린 줄 없음
(1번 줄 위 2px 는 창 테두리 — C1 설계대로).
