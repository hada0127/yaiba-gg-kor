Revision: `b0e86bcf82c46e78dc0fe6476842a96b28725d35` + `temp/plan/plan-v4.md`  
Plan SHA-256: `5b657fca7d63623323b562aaebd0359d9da2956d247e3c74eb1b411720cf3fb9`

## Summary

**REVISE — four mandatory corrections remain.** No Critical finding established.

Completed a recovery full review against the prior reviews, supplied research, repository `CLAUDE.md`, and specified skill references. Repository `AGENTS.md` is absent. No files changed; no builds, tests, emulators, or services launched. Runtime feasibility remains **(unverified)**. Changes to the reviewed plan invalidate this verdict.

### Prior findings

“Fixed” below means addressed by the plan, not verified in implementation.

| Prior finding | Status | Assessment |
|---|---|---|
| V1-1: hook placement and fallback | fixed | T1 requires instruction boundaries and preserved effects; switching bridge stays outside slot 2. |
| V1-2: timing and fast text | fixed | T1-7 and G1 require normal/fast timing, IRQ, and audio evidence. |
| V1-3: encoding | fixed | Atomic pairs, dense mapping, token-boundary validation, and ASCII behavior specified. |
| V1-4: machine-code verification | **partial** | Assembler adopted, but final-placement disassembly remains absent; B7 below. |
| V1-5: build verification | **partial** | Ownership, overlap, and readback added; complete final-diff verification remains absent; B8 below. |
| V1-6: dependencies and ownership | fixed | Early context capture and separate translation/graphics worktrees. |
| V1-7: oversized-string gate | fixed | Accepted maximum plus build rejection replaces malformed-runtime requirement. |
| V1-8: completion boundary | fixed | Coverage types, final hash, remaining evidence, and release restrictions are explicit. |
| V2-B1: blanket byte ban | fixed | Valid trail bytes are accepted atomically. |
| V2-B2: identical placeholder | fixed | Placeholders preserve each source entry’s line structure. |
| V3-B3: compression verification | fixed | Supported variants, limits, changed-stream checks, and conditions for representative evidence are propagated. |
| V3-B4: graphics preservation | **partial** | Baseline and consumer inventory added, but preservation is overextended; B6 below. |
| V3-B5: additional font text | fixed | G-scope routes additions through extraction, translation, insertion, and coverage. |
| V1 FYI/Optional/Nit items | fixed | Piecewise mapping, GBA reuse boundary, capacity arithmetic, documentation, Spanish-patch permission, and conditional estimates addressed. |
| V2 Optional/FYI items | fixed | ≥208-glyph fixture, ASCII dispatch, bank arithmetic, and T0b recipe assignment retained. |
| V3 ownership/codec optionals | fixed | Coordinator owns shared records; codecs follow confirmed formats. |

## Blocking

### B6 — Mandatory `[over-scope]`: preservation freezes shared translation targets

**Location:** [plan-v4.md:312](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v4.md:312), also TG, lines 319, 350, and 437.

The plan defines shared consumers as **any** other consumers of the same tiles or palette. It then prohibits changes to their tiles, tilemaps, and palettes and requires their screens to remain pixel-identical.

This includes other Japanese translation targets. A shared Japanese graphic needed by two target screens would therefore have to change for translation and remain unchanged for verification. Whole-screen equality also exceeds preservation of the English YAIBA artwork when that screen contains translated Japanese text.

Actual sharing is **(unverified)**; the contradictory acceptance rule is explicit.

**Basis:** User decision to translate all Japanese/kanji while preserving English YAIBA; standing maximum-simplicity rule.

**Prescription:** Shrink the blanket rule. Preserve excluded/protected content; permit intended changes across affected target consumers and verify each target’s intended result. Compare protected regions rather than requiring whole-screen identity where approved text changes occur. No new framework.

**Change together:** §2.10 preservation rules, TG, `tools/gfx.py` rejection conditions, `tools/test_gfx.py`, build step 10, beta omission behavior, §6 screenshots.

### B7 — Mandatory: assembler listings do not verify final placed instructions

**Location:** [plan-v4.md:214](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v4.md:214), §2.6, T4, build steps 6–10, §6 static checks.

T0b compares extracted bytes with the assembler listing. Later checks inspect text and graphics, but none disassembles the generated code **from its final ROM locations**. A correct listing cannot establish that linking, extraction, placement, bank-address conversion, and return targets preserved those instructions.

**Basis:** Invoked `project-conventions.md` §2.3 requires final-placement disassembly and verification of boundaries, operands, branch targets, and return paths. This is the remaining part of V1-4.

**Prescription:** Use an existing Z80 disassembler/debugger to inspect final placed bridge/body bytes under the declared CPU/address mapping. Record verified destinations and preserved effects. Do not implement an assembler/disassembler framework.

**Change together:** T0b tool recipe, T4 acceptance, final artifact verification, §6 static evidence, V1-4 disposition.

### B8 — Mandatory: planned writes are not checked against the complete final diff

**Location:** [plan-v4.md:345](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v4.md:345), build steps 8–11 and failure conditions.

The build plans ranges and checks overlap, then re-extracts translated assets. It never requires checking that **every final changed byte and the final file size** match the planned writes. An accidental write outside the re-extracted assets—or incorrect padding/tail modification—can survive both asset readback and BPS round-trip.

**Basis:** Skill mandatory Expected Write rule and `project-conventions.md` §5.2 explicitly reject unexplained final differences and size changes.

**Prescription:** Before publishing the ROM/BPS outputs, compare the entire result against immutable source and the existing planned final writes. Require the unchanged 524,288-byte size, unchanged bytes outside planned writes, and expected bytes inside them. Fail without presenting a partial artifact as successful.

**Change together:** Build steps 8–11, failure conditions, T4 acceptance/tests, §6 static checks, V1-5 disposition.

### B9 — Mandatory: tracked graphics inputs lack a source-content boundary

**Location:** [plan-v4.md:167](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v4.md:167), lines 173–175, TG outputs, and `gfx/` contracts.

The plan calls the edited PNGs repository inputs and preserves original backgrounds within them. Frozen `.base.png` files can likewise contain extracted game artwork. It does not distinguish these source-derived working images from project-authored distributable assets. The existing ignore rules do not exclude these PNGs.

This is a planned asset-handling gap, not evidence that prohibited files have already been committed.

**Basis:** Repository’s no-dumps rule and invoked `project-conventions.md` §6 prohibit committing whole extracted graphics and require a distribution basis for tracked assets.

**Prescription:** Keep source-derived composites/backgrounds local and regenerate them from the supplied ROM. Track authored lettering, masks, regeneration instructions, and hashes. If a frozen derivative is unavoidable, explicitly define its local injection, identity, and rights boundary before treating it as a tracked input.

**Change together:** §2.10 input/baseline wording, TG outputs, `gfx/` contract, ignore coverage, build inputs, reproducibility and release documentation.

## Findings

- **Optional — Duplicated graphics authorities.** The catalog and `tools/gfx.py` item table both own storage/variant, baseline, shared-consumer, and invariant information. No derivation or agreement check is specified.  
  **Prescription:** Keep each fact in one existing location and have the other read it; avoid adding another manifest.  
  **Change together:** T1 outputs, catalog contract, graphics item-table contract.

- **Optional — Clarify G2 unchanged-round-trip equivalence.** G2 says “unchanged round-trip identical,” while §2.10 correctly reserves compressed-byte identity for canonical formats.  
  **Prescription:** Say decoded pixels/protected metadata must match; compressed bytes must match only for a proven canonical format.  
  **Change together:** G2 and `tools/test_gfx.py`.

- **FYI — Research and scope are otherwise proportionate.** The plan distinguishes rapid publication cadence from proven one-day production, uses the existing projects selectively, keeps publishing user-owned, and preserves the approved font and emulator-only scope. No additional research framework is justified.  
  **Change together:** none.

**Cross-consistency:** Encoding and development fixtures agree. Phase dependencies and checkout ownership are workable. Coverage and final-ROM hash ordering agree. Bank/slot arithmetic is explicit, with availability and timing gated on evidence. Graphics preservation, final machine-code verification, final-write closure, and source-derived asset handling need the corrections above. Database migrations and service cleanup: n/a.

## Needs verification

After implementation, not during this review:

```bash
python3 tools/test_roundtrip.py
python3 tools/test_lint.py
python3 tools/test_gfx.py
python3 tools/build.py \
  --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" \
  --out output/yaiba-kor.gg \
  --bps dist/yaiba-kor.bps
```

Include acceptance of intended edits shared by target consumers, rejection of protected-content changes, and rejection of unexpected final writes/size changes. T0b must record the actual final-placement disassembly command. T1/G1/G2 and Genesis Plus GX execution recipes and results remain **(unverified)**.

Subsequent deltas will cover these findings and issues introduced by their fixes only; unrelated omissions qualify later only as Critical `[late]`.

RECEIPT: model=unknown effort=unknown role=review