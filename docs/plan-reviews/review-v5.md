Revision: `b0e86bcf82c46e78dc0fe6476842a96b28725d35` + `temp/plan/plan-v5.md`  
Plan SHA-256: `7342babe5c39699eb24693d6fbc4c7f858b62bf864ed2f16a7e6fae587d09662`  
Baseline: same commit + `plan-v4.md`, SHA-256 `5b657fca7d63623323b562aaebd0359d9da2956d247e3c74eb1b411720cf3fb9`; previous review: `temp/plan/review-v4.md`.

## Summary

**REVISE — two mandatory corrections.** No Critical finding established.

Read-only delta review; no files modified or execution validation performed. Repository `AGENTS.md` is absent; used the supplied review contract and repository `CLAUDE.md`. Changing the reviewed plan invalidates this verdict.

“Fixed” means addressed in the plan; implementation remains **(unverified)**.

| Previous finding | Status | v5 evidence |
|---|---|---|
| B6: excessive preservation | **partial** | Lines 205–212, 298, 350–362 allow shared translation targets and protect excluded content. Line 491 reintroduces whole-screen preservation for skipped beta groups; see B10. |
| B7: final-placement disassembly | **fixed** | Lines 176–178, 246, 299–300, 316 and §6 require final-ROM extraction, address mapping, instruction/effect inspection, and repeated verification. T0b execution remains **(unverified)**. |
| B8: complete final-diff verification | **fixed** | Lines 384–396 enforce expected bytes, unchanged outside ranges, fixed size, readback and BPS round-trip before promotion. New cleanup regression: B11. |
| B9: source-derived graphics boundary | **fixed** | §2.10 separates authored layers from local derivatives, specifies ignore rules and frozen-input identity; TG, build inputs, README and §6 carry the distinction through. |
| Optional: duplicate graphics authorities | **fixed** | Lines 185, 238 and 331–347 make the catalog authoritative and `gfx.py` its consumer. |
| Optional: G2 round-trip equivalence | **fixed** | Lines 297 and 357 distinguish decoded equivalence from canonical compressed-byte identity. |
| FYI: proportionate research/scope | No correction required | No unrelated research framework introduced. |

## Blocking

### B10 — Mandatory `[over-scope]`: skipped beta assets still freeze their entire screen

**Location:** [plan-v5.md:491](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v5.md:491).

The new rule classifies every screen containing a skipped group as unchanged. A screen can contain both a skipped graphic and an independently translated graphic or dialogue. Lines 413–416 permit that build, but line 491 rejects its intended changes through whole-screen equality. Actual mixed-screen occurrences remain **(unverified)**; the acceptance-rule conflict is explicit.

**Basis:** User decision to translate Japanese/kanji while preserving English YAIBA; B6’s required reduction of blanket preservation; existing beta allowance for completed items.

**Prescription:** Delete the skipped-group whole-screen exception. Apply lines 489–490 according to **all actual changes on the screen**: preserve skipped asset regions and protected content, while comparing included translations against their intended result.

**Change together:** B6 disposition, §6 screenshot criteria, T8 acceptance and the beta graphics test case. Shared-tile bundling can remain.

### B11 — Mandatory: failure cleanup deletes previously successful artifacts

**Location:** [plan-v5.md:396](/home/taro1/project/yaiba-gg-kor/temp/plan/plan-v5.md:396), with T4 acceptance at line 299.

The added instruction deletes existing `--out` and `--bps` files on **any** failure, including input-hash or lint failure before new artifacts exist. A failed attempt therefore destroys the previous successful result and potentially the artifact associated with existing QA evidence. B8 required withholding failed outputs, not deleting prior successful ones.

**Basis:** Standing data-loss and cleanup safety rules; concrete regression introduced by the unconditional deletion clause.

**Prescription:** Remove deletion of pre-existing successful outputs. Clean only temporary artifacts owned by the failed invocation, return nonzero, and explicitly report that no new result was published. Retain promotion only after validation succeeds.

**Change together:** §4 step 13 and T4 failure tests: require no failed invocation’s output to be published, while existing successful outputs remain unchanged.

## Findings

No additional Optional/Nit findings established within the delta.

**Cross-consistency:** Full-diff checks precede promotion; graphics ownership, source boundaries and round-trip criteria align. Beta screen classification and failure cleanup remain inconsistent as described above. Runtime mapping, Ghidra export/JDK compatibility and consumer behavior remain **(unverified)**. No unrelated pre-existing issue was reopened.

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

Include mixed included/skipped assets on one screen, protected-content rejection, unexpected writes/size rejection, and preservation of prior outputs after failed builds. T0b must record and execute the exact Ghidra extraction/mapping/disassembly-export command; this review does not establish its feasibility.

RECEIPT: model=unknown effort=unknown role=review