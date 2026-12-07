Revision: `b0e86bcf82c46e78dc0fe6476842a96b28725d35`  
Delta: `temp/plan/plan-v2.md` → `temp/plan/plan-v3.md`  
Current plan SHA-256: `7b9e12cefb0c5ead5ccc033b8f1e95ba4db4c2e5b2eb8ee953b62d49f5343925`

## Summary

**REVISE.** Previous mandatory findings B1/B2 are fixed at the planning level. Three delta-induced contract gaps remain.

Read-only document review only; no files changed and no tests, builds, emulators, or services launched. Repository `AGENTS.md` is absent; the supplied contract, `CLAUDE.md`, and requested skill references governed this review. Runtime feasibility remains **(unverified)**. Changes to the reviewed plan invalidate this verdict.

| Review-v2 item | Status | Evidence in plan-v3 |
|---|---|---|
| B1: blanket byte prohibition | fixed | Lines 124–135 define token-boundary validation; lines 219, 270, 292 propagate it into tests, decoder, and build. |
| B2: identical development sentence | fixed | Lines 259–264 require placeholders per source line, preserving control structure and source-owned columns. |
| Optional: trail-byte fixture inventory | fixed | Line 204 requires ≥208 syllables and displays glyphs 206/207. |
| FYI: encoding/bank arithmetic | fixed | Lines 129–133 retain the mapping and budget; line 396 retains consumer investigation. Runtime availability remains unverified. |
| FYI: ASCII dispatch preservation | fixed | T1-1, line 184, explicitly preserves the dispatch through the replacement range. |
| FYI: SDCC recipe | fixed | T0b, line 177, retains assembly/link/extraction verification. Installation is supplied task context; the working recipe remains unverified. |

## Blocking

### B3 — Mandatory: modified compressed assets lack target-output verification

**Location:** [plan-v3.md:152](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v3.md:152), T1-10, G2/TG, build step 10.

The new plan compares original decompression against VRAM, tests unchanged recompression in-game, and re-extracts modified output using the project’s decoder. For modified streams, it requires screenshots but never explicitly compares the target consumer’s decompressed output with the intended bytes. Self-consistent codecs and an apparently correct screen can therefore satisfy the written gates without establishing compression criterion C.

The plan also does not state how representative G2 evidence extends across the compressed population or how unsupported variants are rejected.

**Basis:** Requested compliance with `compression.md` §§2–4,6: self round-trip and unchanged display do not replace target-consumer compatibility for changed streams.

**Prescription:** Extend existing checks, without another framework: define the actual supported streams/variants; require self round-trip for each changed stream, enforce target termination/reference/output limits, and compare intended output with the target consumer or an established independent oracle. Reuse representative runtime evidence only where static evidence establishes the same consumer semantics. Require source-byte reproduction only for a proven canonical format.

**Change together:** §2.10, T1-10, G2/TG acceptance criteria, `tools/test_gfx.py`, build step 10, §6 evidence requirements.

### B4 — Mandatory: graphics preservation lacks the text-removal baseline and shared-consumer boundary

**Location:** [plan-v3.md:148](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v3.md:148), T1-5, TG, graphics module contract.

Editable regions, protected regions, and allowed palette indices are useful, but the plan never establishes the text-free background used when removing Japanese pixels. Nor does it explicitly enumerate every consumer of shared tiles/palette attributes before editing.

Consequently, checks can preserve everything outside a declared rectangle while allowing accidental background erasure inside it, or a shared-tile change affecting an excluded English screen.

**Basis:** User decision to preserve English YAIBA while translating Japanese; `graphics-text.md` §§2–4 explicitly requires an adopted text-free reference, shared-consumer accounting, and preservation of container/palette invariants.

**Prescription:** For each actual target, establish the text/background boundary and a deterministic text-free baseline—or freeze an adopted baseline with identity verification. Record shared consumers and applicable tilemap/palette/container invariants in the existing item table. Verify excluded consumers remain unchanged, including when `--beta` skips another target sharing the asset.

**Change together:** §2.10, T1-5, TG, `tools/gfx.py` item definitions, `tools/test_gfx.py`, §6. No separate tracking system is needed.

### B5 — Mandatory: non-graphic text outside the original table loses its implementation path

**Location:** [plan-v3.md:188](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v3.md:188), T6a/T6, [§5:307](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v3.md:307).

V2 explicitly described translation volume as `195 strings (+ G-scope additions)`. V3 replaces that with `195 dialogue strings + graphics phrases`, while §1 still includes Japanese text outside the pointer table.

T1-5 funnels that broader population into a graphics catalog whose downstream pipeline assumes pixel assets. A newly found font-rendered string outside the table has no explicit extraction/reinsertion assignment. Its existence is **(unverified)**; the planning gap is concrete.

**Basis:** User decision #1 covers all Japanese/kanji; the delta removes the previous explicit allowance for G-scope additions.

**Prescription:** Keep non-pixel additions assigned to the existing text workflow, and pixel assets to TG. At G-scope, record the concrete consumer and implementation assignment for each discovered addition; if none exist, record that result. Do not prebuild a generalized extractor.

**Change together:** T1-5/G-scope, T2/T6/T4 assignments, §5 volume statement, build/coverage denominators if additional text is actually found.

## Findings

- **Optional — Graphics worktree ownership wording conflicts with G2 output.** Lines 169 and 217 respectively restrict writes to graphics tooling/assets and require `docs/success.md`/`fail.md`. Simplest fix: let the coordinator append G2 results to the shared document during integration. T1-owned catalog columns and translation-owned `ko` are otherwise correctly separated.  
  **Change together:** Ownership paragraph and G2 output row.

- **Optional — “One codec” is premature.** Line 152 fixes the number before T1 establishes formats. Prefer “implement only formats required by confirmed targets; reassess if multiple formats occur.” This avoids both speculative codecs and silently excluding approved targets.  
  **Change together:** §0 added-scope estimate and §2.10.

- **FYI — User decisions are otherwise integrated consistently.** Publishing remains user-owned; font approval is not requested again; transliteration is allowed; Spanish-patch use stays limited to offset candidates; real hardware is outside the claim. Genesis Plus GX smoke is narrow and authorized, with execution explicitly unverified.  
  **Change together:** none.

Cross-consistency: prior encoding/fixture contradictions are resolved; beta disclosure and final-ROM hash ordering are consistent. Graphics verification and population routing need the corrections above. Separate worktrees avoid concurrent checkout writers. No Critical `[late]` finding established.

## Needs verification

After implementation—not run during this review:

```bash
python3 tools/test_roundtrip.py
python3 tools/test_lint.py
python3 tools/test_gfx.py
python3 tools/build.py \
  --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" \
  --out output/yaiba-kor.gg \
  --bps dist/yaiba-kor.bps
```

Include valid trail bytes, source entries with zero/one newline, modified compressed-output comparisons, protected-background/shared-consumer checks, and beta omission behavior. Record actual T0b, G2, and Genesis Plus GX commands once established; their invocation details and results remain **(unverified)**.

RECEIPT: model=unknown effort=unknown role=review