Revision: `b0e86bcf82c46e78dc0fe6476842a96b28725d35` + `temp/plan/plan-v1.md`  
Plan SHA-256: `4656e1b8302f753ac1524a1b2934c9eaedd635cdf7da5595564f38763c7f8ad8`

## Summary

**REVISE.** The basic architecture is plausible: fixed per-cell VRAM slots avoid a cache, bank-9 repacking avoids premature relocation, and Python plus BPS fits this project. The plan nevertheless needs corrections before implementation, principally around the hook boundary, interrupt/VDP timing, encoding, and phase dependencies.

No files changed; no emulator, build, or tests launched. Only document/source reads and the explicitly requested read-only ROM probes ran. Repository `AGENTS.md` is absent; I used the supplied review contract, repository `CLAUDE.md`, and specified skill version.

Independent ROM findings:

| Claim | Result |
|---|---|
| ROM identity | Confirmed: 524,288 bytes; requested SHA-1 matches. |
| Pointer/string population | Confirmed: 225 entries, 195 unique contiguous strings, 3,965 bytes including terminators. |
| Text boundaries | Confirmed: `[0x26ed1, 0x27e4e)`; 434 trailing FF bytes; total repack capacity 4,399 bytes. |
| Width statistics | Confirmed: maximum 14 cells excluding `DE/DF`; 84 lines reach 14; maximum 18 encoded bytes. This establishes corpus width, not the hardware limit. |
| New encoding bytes | `E0–FF` do not occur in these 195 original strings. Other consumers remain unverified. |
| Banks 29–31 | Each contains 16,384 FF bytes. Absence of consumers remains unverified. |
| Banks 0/1 | Longest FF runs: 33 bytes / 4 bytes. No large FF-filled hook area. |
| Renderer | Confirmed ID×2 + `$AD0F`, bank 9 selection through `$DCBE` and `$FFFF`; renderer code lies in slot 1. |
| Newline | Confirmed cursor `$7854 → $78D4`, two name-table rows. |
| Hiragana/font | Examples support the proposed interpretation, but glyph identity requires visual evidence. Tile arithmetic is more complex than the plan states. |
| Trampoline | `0x6e0e` is **live newline code**, not dead kana conversion code. |

## Blocking

All items below are **필수**; no Critical finding established.

1. **The proposed hook site and fallback do not preserve execution safety.**  
   Location: §2.6, §7 trampoline fallback.

   At `0x6e0e`, bytes `21 D4 78` implement `LD HL,$78D4` inside newline handling. Conversion begins at `0x6e17`; that region also contains live ASCII paths. The nearby look-ahead, cursor update, and delay logic must survive. Moving the bank-switching trampoline into bank 9 is not a safe fallback by itself: switching slot 2 to bank 29 replaces the executing bank-9 instructions.

   **Prescription:** Make T1 produce exact instruction-aligned replacement boundaries and preserved effects. Keep the switching/return bridge in slot 0/1 or established RAM; distinguish this bridge from the larger bank-29 routine. Do not call the region dead until retained consumers are excluded.  
   **Basis:** Existing newline/ASCII behavior; skill `reinsertion.md` §4 and `gg.md` §1.  
   **Change together:** §0 facts, §2.6, T1, G1, §7 space fallback and size estimate.

2. **DI/EI is insufficient as the VDP timing design; the fast-text path is missing from G1.**  
   Location: §2.6, G1-3, §7 IRQ/VDP risks.

   Original `0x6957` writes directly to VDP ports and inserts delays. The IRQ handler also accesses the VDP and changes mapper banks. Renderer `0x6e91` bypasses the frame-delay path when `B=0`; input handling can select that behavior. Thus a full string can cause 28 glyph uploads, not merely one upload per frame.

   For immediate-port `OUT`, the data writes alone cost at least `64×11 = 704` T-states per glyph, or 19,712 for 28 glyphs, excluding expansion, addressing, mapper changes, and required spacing. This is not a complete timing budget. [Zilog instruction timing](https://www.zilog.com/docs/z80/um0080.pdf)

   **Prescription:** Establish entry interrupt state, mapper restoration, VDP access spacing, and whether uploads occur during active display or blanking. Add normal-speed **and held-button/instant-text** G1 cases with cycle/scanline evidence and IRQ/audio regression checks. Select the simplest measured-safe transfer policy.  
   **Basis:** Existing fast-text path and shared IRQ/VDP state; skill preservation requirements.  
   **Change together:** T1, §2.6, G1-3, T8, §7 risk rating.

3. **The two-byte encoding contract is incomplete and conflicts with retained original parsing.**  
   Location: §2.4, §4, §2.6.

   `N` is undefined. The plan does not specify sparse versus dense glyph numbering after excluding `00/0A`. Original post-character logic at `0x6e60` consumes `DE/DF` as diacritics; leaving it active can swallow a valid second byte following a Hangul lead. Development mode also retains Japanese text while the hook explicitly reclaims Japanese-rendering code and tiles.

   **Prescription:** Specify one exact encode/decode mapping, including skipped values and glyph addressing. Consume Hangul pairs atomically and bypass Japanese diacritic handling for them. Remove `--allow-untranslated` under this renderer unless mixed Japanese/Hangul support is deliberately preserved and verified. Define cell advancement and top/bottom clearing for ASCII and spaces.  
   **Basis:** Concrete original look-ahead behavior; declared reversible encoding and development interface.  
   **Change together:** Encoder, hook contract, lint, font indexing, G1 mixed-character cases, development-input policy.

4. **The unconditional “no assembler” decision does not satisfy the invoked machine-code verification rule.**  
   Location: §2.6, §7 machine-code verification.

   Expected-source-byte checks verify the input revision, not generated branch targets or runtime effects. The supplied skill permits explicit bytes only for a fixed short sequence with independently verified boundaries/effects; its exception ends when placement changes addresses/branches or source instructions move. The plan has not established that its trampoline and drawing routine qualify.

   **Prescription:** Keep literal bytes only for a demonstrably qualifying fixed bridge. Otherwise use an existing assembler/disassembler for the routine; do not build a new assembler framework. Make this conditional tooling decision before G1.  
   **Basis:** Explicitly invoked `project-conventions.md` §2.3 and `reinsertion.md` §4.  
   **Change together:** §2.1/2.6, T4 dependencies, G1 validation, §7 tool risk, effort estimate.

5. **Build verification cannot detect several incorrect-but-reproducible outputs.**  
   Location: §4 build sequence and validation; §6 static checks.

   A broad changed-region whitelist does not catch overlapping code/font writers inside bank 29. BPS round-trip proves patch fidelity, not correct text/pointer construction. Requiring `ptr_ids` to cover `0–224` once also permits swapping IDs between strings while still passing.

   **Prescription:** Before mutation, calculate disjoint code/font/text extents against immutable source and reject overlap. Compare source-owned `sid/ptr_ids/jp` information with extraction from the identified ROM. Re-extract final pointers and encoded strings and compare them with intended translations. Use small checks in the existing build, not a new framework.  
   **Basis:** Skill mandatory Expected Write rules, source preservation, and `reinsertion.md` §3.  
   **Change together:** §4 build order/failure conditions, T4 tests, §6 static verification; bank-30 fallback ranges if adopted.

6. **Translation has a circular dependency, and parallel implementation violates checkout ownership.**  
   Location: T4–T8, §5 speaker attribution.

   T6 polishing needs original screenshots assigned to T8. T8 follows T7, which requires finished T6. Separately, T4/T5 explicitly permit concurrent writers in the same checkout merely because files differ.

   **Prescription:** Move the necessary original scene/context capture into T1/T2 before polishing. Serialize T4/T5 in this small project, or explicitly assign separate checkouts.  
   **Basis:** Requested executable, effective plan; standing one-writer-per-checkout rule.  
   **Change together:** Dependency table, §5 speaker workflow, ownership rules, §8 schedule.

7. **The mandatory oversized-string PoC is unnecessary scope and contradicts fixed-slot limits.**  
   Location: G1-4, §4 overflow rejection, G1 fallback rule.

   The product build rejects over-limit text, yet G1 demands that over-limit injected text not crash. With 28 fixed cells, satisfying that gate may require runtime overflow behavior the product never needs. The plan then treats any G1 failure as grounds to restrict vocabulary through fallback B.

   **Prescription:** Replace this mandatory gate with build rejection of over-limit input plus successful rendering at the accepted maximum. Optional malformed-input experiments must not force a renderer redesign. Route G1 failures to their actual cause; reserve fallback B for demonstrated slot/rendering infeasibility.  
   **Basis:** Standing maximum-simplicity/scope rule; the plan’s own accepted-input contract.  
   **Change together:** G1-4, G1 failure handling, §7 fallback descriptions, §8 delay estimate.

8. **Release criteria and QA ordering do not define a consistent completion boundary.**  
   Location: §1(d), T8, T11–T13, T1-5.

   “All 195 screenshots” and “unreached IDs marked BLOCKED” are ambiguous as simultaneous v1.0 criteria. T8 references all §6 routes, while T13 reserves those routes for later. The supplied research establishes Visual A–E/Ending A/B as soundtrack labels, not verified distinct gameplay routes. Text found outside the table is inventoried but has no explicit scope-decision gate before the denominator is frozen.

   **Prescription:** Distinguish complete display coverage from gameplay-route coverage; unresolved required evidence must block the corresponding v1.0 claim. Separate beta and final QA subsets. Establish actual route identities and resolve newly found text scope in T1. Bind final review/QA to the released ROM hash; changes after review return through affected QA and delta review.  
   **Basis:** Skill product-closure/evidence rules and the original translation-planning request.  
   **Change together:** §1 claims, T1 exit criteria, T8/T13, §6 evidence rules, README requirements and schedule.

## Findings

- **FYI — Correct the renderer/font “confirmed facts.”**  
  Location: §0, §2.9. Hiragana mapping is not uniformly `+0x6B`: the code also uses `+0x6A` and subtraction with a changed tile attribute. Direct tile selection does not prove how font assets are stored or loaded.  
  **Prescription:** Record the actual piecewise mapping; retain font storage/load identity as unresolved until T1.  
  **Basis:** ROM bytes at `0x6e27–0x6e51`.  
  **Change together:** §0, research-conflict paragraph, §2.9 rationale.

- **FYI — The aw-kor renderer is not a GG tile encoder.**  
  Its `render_galmuri_8x16.py` emits packed-nibble GBA 4bpp tiles and silently returns blank tiles for missing glyphs.  
  **Prescription:** Reuse BDF parsing/pixel placement only; explicitly emit the proposed 1bpp rows and GG planar upload representation, retaining missing-glyph failure.  
  **Basis:** Inspected reference implementation.  
  **Change together:** §2.3, `tools/font.py` contract, T4 tests.

- **Optional — Clarify capacity and fallback arithmetic.**  
  One bank holds at most 1,024 16-byte glyphs **before code**, so “no vocabulary constraint” is conditional. Raising width to 16 needs 64 tiles; the proposed 18-cell fallback needs 72 at 8×16, or a separately defined 8×8 layout. Eighteen source bytes do not establish eighteen available cells.  
  **Prescription:** State the actual storage limit and derive slot counts from the chosen dimensions; leave unsupported widths unverified.  
  **Basis:** Declared bank/slot arithmetic.  
  **Change together:** §2.2, §7 width/fallback entries.

- **Nit — Documentation and approval wording conflict.**  
  “Maintain only four documents” contradicts the named engine, glossary, tone, and QA documents. Spanish-patch use is both an automatic timed fallback and a pending user decision.  
  **Prescription:** Remove the four-document restriction or consolidate the outputs; explicitly bind Spanish-patch use to the decision in §8.  
  **Basis:** Internal plan consistency.  
  **Change together:** T1/T3/T8, P4 documentation sentence, §2.9/§8.

- **FYI — Estimates are appropriately unverified, but not yet supported by the dependency graph.**  
  Keep the 1–3-day estimate conditional on G0/G1, route accessibility, and final translated size. A soundtrack listing or another author’s publication cadence cannot establish QA duration.  
  **Prescription:** Re-estimate after T1/G1 rather than adding more planning machinery.  
  **Basis:** Supplied research limitations.  
  **Change together:** §8.

Cross-consistency result: phase guards and release ordering need the corrections above; write ownership and bank budgets need explicit checks. Rollback from immutable source and BPS-only distribution are sound. Mesen GG support is documented locally, but headless launch, Lua operations, screenshots, and VRAM reads remain **unverified** until G0.

## Needs verification

After implementation, run the planned commands; these were **not run**:

```bash
python3 tools/test_roundtrip.py
python3 tools/test_lint.py
python3 tools/build.py \
  --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" \
  --out output/yaiba-kor.gg \
  --bps dist/yaiba-kor.bps
```

T0 should establish the actual reproducible emulator command/API recipe. T1/G1 must then capture hook boundaries, mapper/interrupt restoration, VDP timing, mixed ASCII/Hangul behavior, maximum-width normal/fast text, and exit/re-entry restoration. Do not invent passing runtime evidence from the static probes.

Subsequent delta reviews will cover these findings and changes introduced by their fixes only; unrelated missed issues qualify later only as Critical `[late]`.

RECEIPT: model=unknown effort=unknown role=review