Revision: `84c1e60 → 51fb360257199fbba77d4c9199e10c0c5af7af96`, D5 wording only. Working tree clean. Subsequent changes invalidate this review.

### Summary

**APPROVE.** Previous required finding: **fixed**.

The fallback now stops and reports dependencies during rendering. Exit restoration applies only to dependencies after return, with delay/update independence established. The prior finding’s `Change together` requirement is covered by explicit disassembly and re-entry/post-return comparisons.

Repository `AGENTS.md` is absent; the supplied review contract applies.

### Blocking

None.

### Findings

No delta-induced issues. The dependency checks, conditional fallback, and verification coverage are consistent. No unnecessary implementation mechanism was added.

### Needs verification

Runtime behavior remains **(unverified)**. No execution verification performed. After implementation:

```sh
python3 tools/test_build.py
python3 tools/build.py --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" \
  --out temp/d5/yaiba.gg --bps temp/d5/yaiba.bps --beta
```

Record the planned dependency, display, IRQ, and any restore-hook checks against the resulting ROM hash.

RECEIPT: model=unknown effort=unknown role=review