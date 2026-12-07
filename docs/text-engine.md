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

See `data/gfx_catalog.csv` (14 rows): target 7 (title 剣勇伝説, title ヤイバ balls, 第, 話, 再挑戦!, map 日本国宝伝説, map compass 北東南西), excluded 4 (YAIBA logo, GAME OVER, digits, SEGA), unresolved 3 (orb kanji: intro sword orbs, さいごのせんたく orbs x2).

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
  Evidence: `qa/evidence/54af679ecaab663b0d56b938311b92af4f00ac46/index.json`.
