Revision: `71ccdf3 → c1385a870d9600bb4319fe01e219523c41c4467f`  
Scope: `docs/plan-v7-addendum.md`, delta against `docs/plan-reviews/review-v7.md`. Subsequent changes invalidate this review.

## Summary

**REVISE.** B1–B3 and F1–F4 are fixed at the planning level. One newly introduced acceptance criterion contradicts the intended font replacement.

The previous review names `32aa8ad`; its addendum is unchanged at the supplied baseline `71ccdf3`, so the delta baseline is valid.

| Prior finding | Status | Evidence in current addendum |
|---|---|---|
| B1 — ASCII interrupt protection | **fixed** | Lines 27, 84–96 explicitly cover ASCII/space, define the wrapper and patch operands, preserve existing effects, and assign disassembly and mixed-string checks. Existing disassembly confirms `CALL $6957` at `0x6e5b` and balanced stack use inside `0x6957`. |
| B2 — Font consumer verification | **fixed** | Lines 54–75 assign reference enumeration, both consumer comparisons, relocation verification, and evidence recording to T4. Line 107 excludes this font from G2 evidence reuse. |
| B3 — Route completion | **fixed** | Lines 117–127 distinguish entry from completion, retain the v1.0 block, and align T8/T13 and README claims. |
| F1 — Bank reservation | **fixed** | Line 101 retains the 4,399B failure limit and requires separately approved relocation design. |
| F2 — Sheet size and padding | **fixed** | Lines 38–47 specify 55 tiles, four padding tiles, staff blank mapping, and full 9-bit indices. |
| F3 — Natural translation | **fixed** | Lines 49–63 require natural drafts before counting and escalation when the budget fails. |
| F4 — Frozen count | **fixed** | Line 114 lists all six targets. |
| F5 — Receipt | **fixed** | Line 142 supplies a plan-worker receipt; actual worker identity remains **(unverified)**. |

These statuses assess the plan, not completed implementation or runtime verification.

## Blocking

### D1 — New G1-4 comparison rejects the intended fixed-font change

**Location:** `docs/plan-v7-addendum.md:94`, introduced by this delta.

The new check requires VRAM outside the dynamic slots and window to equal the original ROM at the same frame. However, §B deliberately replaces tiles `0x95–0xC7`. Those tiles are outside the dynamic slots (`0xC8–0xFF`) and window nametable, and are loaded in dialogue scenes. A correct implementation therefore fails this comparison.

**Basis:** The approved Korean font replacement and original request require these intentional differences; the new acceptance gate would reject that required behavior.

**Prescription:** Narrow the comparison to unaffected VRAM, explicitly excluding approved font/graphics replacements. Check those replacements against their intended bytes through the already specified consumer checks. Do not add another verification framework.

**Change together:** G1-4 wording and its future comparison mask/expected results; retain §B’s intended-byte comparisons.

## Findings

### D2 — Optional: raw reference candidates should not automatically fail the build

**Location:** `docs/plan-v7-addendum.md:59`, introduced by this delta.

A ROM-wide matching source/bank value is a candidate, not necessarily a reference. Treating every unlisted match as a build failure can reject unrelated data. Whether this ROM contains such collisions is **(unverified)**.

**Prescription:** Reduce the automatic gate to the enumerated consumer fields. Use raw matches as an investigation aid, classifying them before treating them as missing references.

**Change together:** T4 reference-inventory wording and the future relocation check.

**Cross-consistency:** Route completion, release claims, sheet dimensions, and bank reservation now agree. The new G1-4 baseline conflicts with the sheet replacement as described in D1. Cleanup/hash ordering is unchanged; no additional delta-induced issue found there.

## Needs verification

No files changed; no tests, builds, emulators, or services executed.

After implementation, run the existing checks:

```bash
python3 tools/test_roundtrip.py
python3 tools/test_rle_planar.py
```

Implementation must also supply concrete commands and evidence for wrapper placement, mixed-string VBlank behavior, both font consumers, relocated consumption if used, and completed routes. Those outcomes remain **(unverified)**.

RECEIPT: model=unknown effort=unknown role=review