Revision: `8e7bdb7 → 84c1e60374e88dc4fb48a4fe35513589f170139e`, D5 only. Working tree clean. Changes invalidate this review.

### Summary

**REVISE — one required issue remains.** Repository `AGENTS.md` is absent; the supplied review contract applies. No execution verification performed.

Previous findings:

- **1 — fixed:** `$8000` table placement provides the correct 15,934-byte string capacity.
- **2 — fixed:** The plan separates original extraction from output coordinates and updates capacity, corruption, and expected-byte tests.
- **3 — not-fixed:** Full-path inspection is now required, but the fallback does not cover every failure it can discover.
- **Previous FYIs — fixed at plan level:** Exact selectors, IRQ ordering, and destination/reference checks are retained. Runtime results remain **(unverified)**.

### Blocking

**Required — Exit restoration is prescribed for failures occurring before exit.**

At [plan-v7-addendum.md:153](/home/taro1/project/yaiba-gg-kor/docs/plan-v7-addendum.md:153), any failure of expanded check (b) triggers restoration at `RET Z`. But (b) now includes `0x6CCD` and its update callees during character delays. If one depends on bank 9, an exit-only restore happens too late. The new instruction also conflicts with line 152’s stop-and-report rule.

**Basis:** Previous required finding 3: preserve gameplay across the complete affected execution path.

**Simplest fix:** Restrict the exit-restore fallback to dependencies occurring after renderer return, with delay/update independence established. For dependencies during rendering, retain stop-and-report pending a targeted fix.

**Change together:** D5(b), fallback wording, and verification/disassembly coverage if a restore hook is adopted.

### Findings

Cross-consistency: layout, capacity, operand list, source/output separation, and IRQ ordering agree. The failure guard and fallback conflict as described above. Cleanup/hash ordering: n/a. No other delta-induced findings.

### Needs verification

After implementation, not during this review:

```sh
python3 tools/test_build.py
python3 tools/build.py --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" \
  --out temp/d5/yaiba.gg --bps temp/d5/yaiba.bps --beta
```

Record full-path dependency results and the planned display/IRQ checks against the exact resulting ROM hash. These remain **(unverified)**.

RECEIPT: model=unknown effort=unknown role=review