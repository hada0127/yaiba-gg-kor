Revision: `b0e86bcf82c46e78dc0fe6476842a96b28725d35`  
Delta: `temp/plan/plan-v1.md` → `temp/plan/plan-v2.md`  
Current plan SHA-256: `ff2f8380d4b89d7bc6515a3218bc2a3847d25851dec0b7488565e482c52c8864`

## Summary

**REVISE — two mandatory contract corrections remain.** Most previous findings are resolved at the planning level. Runtime feasibility remains **(unverified)**.

No files changed; no builds, tests, emulators, or services launched. Only document reads, explicitly authorized read-only ROM probes, and package-source lookup ran. Repository `AGENTS.md` is absent; the supplied contract and repository `CLAUDE.md` governed this review.

| Previous finding | Status | Evidence in plan-v2 |
|---|---|---|
| 1. Hook placement and fallback | fixed | §2.6, T1-1: instruction-boundary gate; bridge stays in slot 1 or verified RAM; bank-9 fallback removed. |
| 2. VDP timing and fast text | fixed | T1-7, G1-3/4, §7: timing, IRQ, audio, and held-button checks required. |
| 3. Encoding contract | **not-fixed** | Formula and atomic consumption added, but line 97 still prohibits valid trail bytes; see B1. |
| 4. Assembler | fixed | T0b precedes G1; assembly sources and listings required; installation remains a user decision. |
| 5. Build verification | fixed | §4 steps 2, 7, 9: immutable-source comparison, disjoint writes, pointer-by-pointer re-extraction. |
| 6. Dependencies and ownership | fixed | T1-8 supplies early context; implementation serialized; translation uses a separate worktree. |
| 7. Oversized-string gate | fixed | Removed; accepted maximum and build rejection replace it; failures handled by cause. |
| 8. Completion and QA ordering | fixed | §1, G-scope, T8/T13: separate coverage definitions, explicit release blockers, final-ROM hash binding. |
| FYI: renderer/font facts | fixed | §0 records piecewise mapping; storage/loading remain unresolved. |
| FYI: GBA renderer reuse | fixed | §2.3 restricts reuse to parsing/pixel placement; new 1bpp output and missing-glyph failure specified. |
| Optional: capacity/width arithmetic | fixed | 960-glyph budget and 56/64-tile counts explicit. |
| Nit: documents/Spanish patch | fixed | Four-document restriction removed; Spanish-patch use requires a user decision. |
| FYI: estimates | fixed | §8 requires re-estimation after T1/G1. |

“Fixed” means the plan addresses the finding, not that implementation has passed verification.

## Blocking

### B1 — Mandatory: the byte ban contradicts the new encoding

Location: [plan-v2.md:97](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v2.md:97), with lines 93–94, 102 and G1-2.

The blanket prohibition on `0x5B–0xDF` within translated strings rejects valid second bytes:

- `g=75` → `E0 5B`
- `g=206` → `E0 DE`
- `g=207` → `E0 DF`

The latter two are explicitly required by G1-2. Atomic consumption in the hook does not fix a build-time raw-byte prohibition.

**Basis:** Previous mandatory finding 3; the established encoder/decoder contract and required G1 inputs directly conflict.

**Prescription:** Restrict the prohibition to **standalone tokens at character boundaries**. After a Hangul lead, consume and validate its trail byte before checking the next token. Do not scan the encoded stream for forbidden byte values independently.

**Change together:** §2.4, lint/decoder contract, G1-2, T4 validation, disposition-table row 3.

### B2 — Mandatory: the replacement development fixture conflicts with control preservation

Location: [plan-v2.md:160](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v2.md:160), with §4 line 214 and §5 line 261.

The new development-input policy puts **the same test sentence in every string**, while the plan requires preserving newline/control tokens. Read-only ROM inspection found:

- 55 unique strings with no newline.
- 140 unique strings with one newline.

One identical sentence cannot preserve both structures. V1 explicitly allowed different line counts within the two-line limit; v2 removes that exception and says to preserve `\n`.

**Basis:** The delta’s replacement for untranslated development inputs must satisfy the retained source-control contract and permit T4’s planned build verification.

**Prescription:** Remove the identical-sentence requirement. Use short Hangul placeholders per source line, preserving each entry’s control structure and source-owned columns.

**Change together:** T4 development-input wording, §4 control-token rule, fixture expectations. Keep production validation unchanged.

## Findings

- **FYI — Encoding and bank arithmetic check out.** The formula is dense and reversible. `1024 + 960×16 = 16384`; supported glyph IDs `0–959` use leads `E0–E3`. Bank 29 contains only `FF` in the inspected ROM; absence of consumers remains **(unverified)**.  
  **Prescription:** Retain the existing T1 consumer check.  
  **Change together:** none.

- **FYI — Bridge candidates have instruction-aligned boundaries, but remain conditional.** The proposed inclusive ranges contain 16 and 35 bytes. The preserved ASCII sequence ends with a jump to `0x6e52`. ASCII currently also passes through dispatch instructions in the first candidate range, so retaining only `0x6e27–0x6e2e` is insufficient by itself. T1-1 already requires preserving those effects.  
  **Prescription:** Keep this dispatch requirement explicit in T1’s replacement listing.  
  **Change together:** T1 evidence and bridge assembly.

- **Optional — Specify the G1 trail-byte fixture inventory.** With dense numbering, `DE/DF` first occur at glyph IDs 206/207. A short test sentence alone cannot generate those IDs.  
  **Prescription:** State that the fixture’s glyph inventory includes at least 208 distinct syllables, with IDs 206/207 used in the displayed test sentence.  
  **Change together:** G1-2 fixture description.

- **FYI — SDCC recommendation is supported.** Arch’s official package includes `sdasz80`, `sdldz80`, and `makebin`. The actual absolute-address assembly/link/extraction recipe remains **(unverified)** and correctly belongs to T0b. [Official package file list](https://archlinux.org/packages/extra/x86_64/sdcc/files/)  
  **Prescription:** Record the working toolchain recipe after approved installation.  
  **Change together:** T0b evidence and build invocation.

Cross-consistency: ownership, phase guards, coverage boundaries, and release-hash ordering are corrected. Encoding validation and fixture acceptance remain inconsistent as described above. No Critical `[late]` finding established.

## Needs verification

After implementation, run—not run during this review:

```bash
python3 tools/test_roundtrip.py
python3 tools/test_lint.py
python3 tools/build.py \
  --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" \
  --out output/yaiba-kor.gg \
  --bps dist/yaiba-kor.bps
```

Include valid trail bytes `5B/DE/DF`, glyph boundaries `239/240/959`, and source entries with zero/one newline in the relevant checks. T0b and T1/G1 must establish assembly output, hook state preservation, VDP timing, and normal/fast rendering evidence.

RECEIPT: model=unknown effort=unknown role=review