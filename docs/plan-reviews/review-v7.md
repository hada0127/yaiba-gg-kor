Revision: `32aa8ad1693aac8adf7d6cfdca57be9363cad74d`  
Scope: `docs/plan-v7-addendum.md` against approved v6 and the specified T1 evidence. Subsequent changes invalidate this review.

## Summary

**REVISE.** Three required corrections remain: interrupt protection on the preserved ASCII path, verification of the new shared-font consumer paths, and route-completion criteria.

The numerical foundations agree with T1:

- `0xC8–0xFF` provides 56 dynamic tiles; `0x95–0xC7` provides 51 fixed tiles without overlap.
- The original hiragana stream occupies 55 tiles through `0xCB`.
- The listed scenes overwriting `0x100–0x10E`, three font-stream offsets, bridge regions of 12B and 35B, and shared consumers of `0x5F298` match the evidence.
- The bridge’s estimated 30–32B size remains explicitly **(unverified)**; P1 assembly is an appropriate gate.
- §E’s accepted debug-menu degradation and Galmuri7 choice are treated as decisions, not reopened.

Repository `AGENTS.md` is absent. Applied the supplied review contract and repository `CLAUDE.md`. No files changed or execution verification performed.

## Blocking

### B1 — DI policy does not explicitly cover the preserved ASCII writer

**Location:** addendum lines 14, 40–43; v6 §2.6.

The addendum requires DI around address/data bundles while preserving the original ASCII path. That path reaches `0x6e52 → 0x6957`, whose VDP writes remain unguarded in T1. Hangul uploads change the timing of subsequent ASCII writes, so the original timing evidence cannot establish their safety in mixed, fast strings. An IRQ between address setup and data writes can redirect the write.

This is an unresolved design contradiction, not a demonstrated runtime failure **(unverified)**.

**Basis:** v6 §1(f), G1-4/5, and T1 C4: IRQ modifies the VDP address; original safety depends on timing.

**Prescription:** Explicitly include ASCII/space writes through `0x6957` in the chosen protection policy. State the smallest implementation change needed while preserving its existing effects. Add mixed Hangul/ASCII fast-path verification across VBlank.

**Change together:** C4, preserved-path wording in §C/v6 §2.6, patch/write ranges, final disassembly checks, G1-4/5.

### B2 — The changed font stream lacks a complete consumer verification gate

**Location:** addendum lines 22–36, 47–50.

The new stream has two materially different paths:

1. Font-table loader → `0x3a0f` → dialogue/card VRAM.
2. Staff-roll `lz_ram` → `0x39d5` → RAM at `0xCA00` → transfer governed by `$C1E7`.

§B assigns screenshots and static re-extraction, but no explicit decoded-byte comparison for the staff-roll RAM/transfer path. §C’s op-`0x12` evidence applies to the pixel-asset population; it cannot establish the new font stream’s entire consumer chain.

Also, “reference count differs from the T1 list” is not an actionable relocation check: T1 names the loader table and staff opcode, but does not enumerate the font-table records and expected reference count. `0x3FC5` is a pointer table followed by loader-selected records, not itself a single source-address operand.

**Basis:** approved v6 §2.10 and §6 require consumer-compatible decompression evidence; repository skill requires verification of changed lookup/load/transfer paths.

**Prescription:** Limit G2 evidence reuse explicitly to the established pixel streams. Assign T4 verification of the sheet through both font consumers, including the relocated case if used. Enumerate the actual source/bank fields before relocation and compare intended bytes with the appropriate RAM and final VRAM output.

**Change together:** §B verification and relocation rules, §C evidence-reuse wording, T4 acceptance criteria, §6 evidence records, font reference inventory in `docs/text-engine.md`.

### B3 — Route entry is substituted for completion without resolving the release gate

**Location:** addendum lines 54–55.

Debug access is already allowed by v6; that is not the problem. The problem is defining the route list as 49 **entries**, then allowing unreachable branches to remain merely documented. T1 expressly says stages ran for 3,400 frames and were not completed.

The addendum takes precedence over v6 but does not say whether these changes relax v6’s requirement that routes finish, or whether unresolved branches still block v1.0.

**Basis:** approved v6 §1 requires end-to-end completion of the declared routes and forbids v1.0 when route coverage is incomplete.

**Prescription:** State that debug entry establishes access only; retain completion checks after entry. Explicitly retain the v1.0 block for unresolved in-scope routes. A failed branch attempt may end the investigation for that delivery, but produces a limited-coverage release claim unless scope is explicitly changed.

**Change together:** §C route paragraphs, T8/T13 criteria, coverage denominator, README claim rules.

## Findings

### F1 — Optional: distinguish reserving bank `0x1F` from enabling text relocation

**Location:** line 44.

v6 §2.5 and build checks still require bank-9 packing and failure above 4,399B; the renderer explicitly remaps bank 9. Merely placing overflow text in `0x1F` would not work.

**Basis:** cross-document interface consistency.

**Prescription:** Say “reserved only; overflow still fails under v6; relocation requires a separate approved design.”

**Change together:** §C bank assignment; otherwise none.

### F2 — Optional: make fixed-sheet size and padding explicit

**Location:** lines 27–33.

The 51-tile allocation is sound, but “leave `0xC8–0xCB` empty” could mean either retain four blank tiles in the 55-tile stream or shorten its output. §C simultaneously requires original output size. Staff maps also permit spaces without specifying their blank-tile mapping.

**Basis:** consistency of the new sheet contract.

**Prescription:** Explicitly retain 55 decoded tiles, allocate only the first 51, and pad the last four. Specify staff blank/padding mapping and encode the full 9-bit tile index in each word.

**Change together:** sheet generation, map generation, decoded-size and map tests.

### F3 — Optional: protect translation quality when the 51-tile budget fails

**Location:** line 29.

“Reuse syllables to reduce the count” can pressure translation toward unnatural wording. No sample translation or resulting tile count establishes feasibility **(unverified)**.

**Basis:** user goal: natural dialogue, terminology, and sentences.

**Prescription:** Count the actual two font profiles after drafting all six items. If natural translations exceed the budget, escalate the constraint rather than forcing wording solely to reuse syllables.

**Change together:** T5/T6 acceptance wording.

### F4 — Nit: frozen-item count is wrong

**Location:** line 52.

The catalog contains **six** frozen targets: the kana title, map title, map compass, and all three orb rows.

**Prescription:** Replace “five” with six and list all six, or omit the redundant count.

**Basis:** catalog consistency.  
**Change together:** none.

### F5 — FYI `[receipt]`

The addendum has no harness receipt.

**Prescription:** Include the required receipt in the plan worker’s delivery record.  
**Basis:** supplied harness reporting contract.  
**Change together:** none. Nonblocking.

**Cross-consistency:** Tile ownership and bridge boundaries are consistent. New consumer verification and route exit rules need B2/B3. Bank reservation and stream-output sizing need clarification above. Existing publication/cleanup/hash ordering is unchanged; no new issue found within this addendum’s scope. T1c is a reasonable ownership boundary, not unnecessary infrastructure.

## Needs verification

No commands were executed for validation. After implementation:

```bash
python3 tools/test_roundtrip.py
python3 tools/test_lint.py
python3 tools/test_gfx.py
```

Record concrete commands for the new codec/font tests and emulator probes. They must cover:

- Both font consumers, including relocation if exercised.
- Fixed-sheet boundaries, blank padding, and staff tile indices above `0xFF`.
- Mixed Hangul/ASCII fast and zero-delay paths across VBlank.
- Completed routes separately from debug-entry and forced-display evidence.

Implementation and runtime outcomes remain **(unverified)**.

RECEIPT: model=unknown effort=unknown role=review