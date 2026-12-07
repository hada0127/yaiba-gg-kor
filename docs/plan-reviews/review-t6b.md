Reviewed revision: `865e9e8ffa2069fb17a7087fe875797ec21e33d7` → `2bd64b05065a7974d68e4da42e7d9fc124070525`, limited to `data/` and `docs/tone-guide.md`. Later changes are not covered.

**Summary**

**APPROVE — translation delta.** All seven required corrections are fixed. No delta-induced required issues found. No repository `AGENTS.md` was present. No files changed or execution verification performed.

**Blocking**

None.

**Findings**

| Prior item | Status | Assessment |
|---|---|---|
| sid 6 | fixed | Natural destination phrase: `텐구산으로 안내해!` |
| sid 28 | fixed | Threat now uses natural `무서운지 보여 주겠소!` |
| sid 71 | fixed | Restores the challenge to the present rival claim. |
| sid 84 | fixed | `내 별에서 / 멋대로 굴게` resolves the incomplete construction. |
| sid 177 | fixed | `함께 사라져라!` naturally addresses individuals. |
| sid 191 | fixed | Compares size with the legendary description. |
| gid `map_title` | fixed | `일본 국보 전설` agrees across catalog and glossary; notes retain the pixel-fit uncertainty. |
| Nit: sid 99 | fixed | Uses `진정한 힘`. |
| Nit: tone guide | fixed | All three cited passages corrected. |
| Nit: metadata | fixed | Counts and spacing descriptions corrected, including glossary sid 198. |

Cross-consistency: changed dialogue preserves newline counts and stays within 14 cells per line. Related glossary and catalog changes agree. CSV quoting remains consistent. Changes stay within the prior findings; no added implementation complexity. Runtime lifecycle, cleanup, and deployment checks: n/a.

**Needs verification**

- At the reviewed revision, run `python3 tools/lint.py`; expected exception remains the accepted D3 tile-budget issue. Result: **(unverified)**.
- Confirm `일본 국보 전설` fits the protected scroll artwork.
- Check changed dialogue in-game for rendering and readability. Visual results remain **(unverified)**; this approval covers translation edits only.

RECEIPT: model=unknown effort=unknown role=review