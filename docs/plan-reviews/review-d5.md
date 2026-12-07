Revision: `8e7bdb751b5c6a959c4f0e7519afe81b3285316a`, D5 in `docs/plan-v7-addendum.md:148–151`. Working tree clean. **Verdict: REVISE.** This review becomes invalid if the reviewed content changes.

### Summary

Moving dialogue to bank `0x1F` is a reasonable, small change that preserves the approved translation. No encoding redesign is needed. However, D5 permits an impossible layout and omits some necessary integration and dependency checks.

Repository `AGENTS.md` was absent; this review follows the supplied contract. No builds, tests, or emulator runs were performed.

### Blocking

1. **Required — The `$AD0F` layout cannot accommodate 5,658 bytes.**

   Keeping the table at `$AD0F` puts strings at `$AED1`, leaving `$C000 − $AED1 = 4,399` bytes—the original limit. Moving that layout unchanged to another bank gains no space.

   **Basis:** D5 must accommodate the complete approved translation without crossing the slot boundary.  
   **Prescription:** Remove that option. Put the table at `$8000` (file `0x7C000`) and strings at `$81C2` (file `0x7C1C2`). This provides 15,934 bytes for strings. Patch the table operand at `0x6DED–0x6DEE` from `0F AD` to `00 80`, in addition to the three bank selectors.  
   **Change together:** D5’s layout, write list, capacity calculation, and “three changed places” disassembly checklist; builder packing and re-extraction coordinates.

2. **Required — The builder/test migration is incomplete in the change list.**

   `tools/build.py` imports original-bank constants from `extract.py` and uses them for packing, original-layout checks, writes, and output decoding. Changing those shared constants would also redirect original-ROM extraction. Meanwhile, `tools/test_build.py:154` explicitly expects text exceeding 4,399 bytes to fail; its pointer-corruption test also targets `build.PTR_TABLE`.

   **Basis:** Preserve original-source validation while making the approved translation build successfully; retain meaningful regression checks.  
   **Prescription:** State that original extraction coordinates remain unchanged, while output packing/writing/re-extraction use bank-`0x1F` coordinates. Update the existing tests: the approved 5,658-byte corpus must fit, output-pointer corruption must still fail, and the actual new capacity must be enforced. Include expected-byte checks for the new operands and unused destination bytes.  
   **Change together:** `build.py` imports/constants, `pack_text`, `text_writes`, `reextract`, patch-window handling if assembly emits the operands, `test_build.py`, and current placement documentation. Keep historical G1 evidence explicitly historical.

3. **Required — Bank-dependency checks need to follow the complete affected execution path.**

   Check (b) covers callers after return, but the renderer also invokes `0x6CCD` during ordinary character delays. That routine calls additional update functions. Several direct callers return shortly after rendering, so checking only their immediate continuation does not establish what their callers subsequently read.

   The proposed fallback also needs precision: the Hangul bridge returns to the character-delay loop, **not** to the renderer’s caller. The actual dialogue exit is `RET Z` at `0x6E06`, reached after mapping the text bank again.

   **Basis:** The requested hidden-dependency review and preservation of existing gameplay behavior when slot-2 residency changes.  
   **Prescription:** Extend the existing static pre-check to cover delay/update callees and transitive caller continuations until a bank is explicitly selected before dependent access. If an exit restore proves necessary, intercept the actual termination path and restore both `$DCBE` and `$FFFF`; do not treat a per-character bridge restore as sufficient. No extra restore is needed if independence is established.  
   **Change together:** D5(b), fallback wording, and verification coverage: include ordinary delayed rendering alongside zero-delay, fast-forward, and re-entry.

### Findings

- **FYI — Selector coverage is otherwise correct.** Original bank operands are at `0x6DF1` and `0x6DFD`; the bridge uses `TEXT_BANK`. `LD A,9` at `0x6E70` is a tile value and must remain unchanged.  
  **Basis:** Existing renderer disassembly. **Prescription:** Record exact operands. **Change together:** Expected-byte checks and placement documentation.

- **FYI — IRQ handling supports the design.** Existing transitions write `$DCBE` before `$FFFF`; IRQ restoration reads `$DCBE` at `0x02F5`. Preserve that ordering. No IRQ modification is indicated. Runtime behavior with bank `0x1F` remains **(unverified)**.  
  **Prescription:** Reuse the existing IRQ checks on the relocated build. **Change together:** Evidence tied to its ROM hash.

- **FYI — Preconditions (a) and (c) are appropriate.** A unique table reference alone does not prove absence of direct string readers; D5 correctly requires that additional check. Existing evidence reports bank `0x1F` unused and all `FF`, but the relocated build remains **(unverified)**.  
  **Prescription:** Retain these checks; no new inspection framework is needed. **Change together:** none.

Cross-consistency: capacity and patch-count inconsistencies are covered above; source/output coordinates and regression expectations need synchronized changes. Existing bank allocations (`1D` code, `1E` assets, `1F` text) are compatible. Cleanup/hash ordering changes: n/a. No simpler **established** alternative offers a clear advantage over placing the complete block at `$8000`.

### Needs verification

After revising and implementing D5:

```sh
python3 tools/test_build.py
python3 tools/build.py --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" \
  --out temp/d5/yaiba.gg --bps temp/d5/yaiba.bps --beta
tools/ghidra/disasm.sh temp/d5/yaiba.gg 0x6dda 0x6dda 0xd6 temp/d5/renderer.txt
```

Record the static dependency results, then run the 225-pointer display checks and updated G1 checks against that exact ROM. Caller/delay-path probes and their final commands are **(unverified)**.

RECEIPT: model=unknown effort=unknown role=review