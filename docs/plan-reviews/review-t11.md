Revision: `b0e86bc..64b6062d20085b09418f7cab5a62af642ca1b5a8` (`kor-patch`). Subsequent tracked changes invalidate this review.

## Summary

**REVISE.**

Static review only; no builds, tests, or emulators executed. The local ROM hashes to the requested `665ee521a3c066ecc90e2ff3aa6daa8bf5945212`. Repository `AGENTS.md` is absent; the supplied contract applies.

The bridge/body’s bank-switch order, stack balance, glyph addressing, slot ranges, and DI/EI placement appear internally consistent. Translation terminology across the 201 CSV rows is generally consistent; no definite semantic mistranslation found. Runtime correctness remains **(unverified)**.

## Blocking

**B1 — Output paths can destroy inputs or silently replace the ROM with a BPS.**  
`tools/build.py:408–441` does not reject colliding paths. `--out` equal to `--rom` overwrites the original after validation; `--out` equal to `--bps` finishes successfully with only the BPS at that path. Output paths can also overwrite the CSV input.

- **Basis:** Source ROM must remain read-only; standing data-preservation rule; the build promises two distinct artifacts.
- **Prescription:** Before building, reject output/input collisions and identical output destinations, including normalized path aliases.
- **Change together:** `tools/test_build.py`: collision cases must fail before modifying any input or previous output.

**B2 — Graphics protection QA derives its permission boundary from the damage being checked.**  
`tools/qa/protect.py:11–34` calls every differing VRAM tile “planned,” permits every pixel in those tile cells, then searches all viewport alignments for the smallest unexplained difference. Damage to a protected logo tile therefore expands the allowed region instead of failing. Protected pixels sharing a translated tile are also exempted.

- **Basis:** Plan §6 requires independent comparison of protected content and pixels outside authored masks.
- **Prescription:** Remove this heuristic from PASS justification. Use the approved masks and known scene placement, with actual scroll/SAT state, or a small explicit comparison for each affected screen.
- **Change together:** Capture necessary state in `cap.lua`; correct the graphics PASS evidence in `docs/qa-report.md` and its index. Add a negative case altering a protected pixel.

**B3 — QA failures do not reliably produce failure status, and stale captures can be reused.**  
`tools/qa/speedcheck.py:17–27` continues after emulator failure, reads existing output files, and exits successfully even when `verdict()` returns `NG`. `tools/qa/run_rounds.sh:7–9` uses bare `wait`, losing individual child failures. `runcap.py` reuses output directories without isolating previous captures.

- **Basis:** Plan §6 distinguishes successful execution and verified behavior; failed or stale evidence cannot substantiate PASS.
- **Prescription:** Stop on failed child execution, return nonzero for any `NG`, collect both background statuses, and isolate or clear invocation-owned captures before running.
- **Change together:** These three tools and failure-path tests using failed children/stale captures; reassess reports that rely on exit status alone.

**B4 — The two principal QA commands overwrite each other’s evidence.**  
`tools/qa/dump_all_strings.py:127` and `tools/qa/sheet_check.py:226` both replace `qa/evidence/<sha>/index.json` with incompatible schemas. Running both for one ROM necessarily deletes one set of results; rerunning the dialogue check also deletes manually appended `items`.

- **Basis:** Required cumulative dialogue, font-consumer, graphics, and route evidence for the same artifact; standing data-preservation rule.
- **Prescription:** Give each producer a separate report file, or preserve separately owned sections in the existing index. A reporting framework is unnecessary.
- **Change together:** Report links/documentation and a test that runs the two report writers in either order without losing results.

**B5 — D5’s required dependency proof is incomplete.**  
`docs/text-engine.md:260–282` explicitly leaves indirect dispatch, a table-called continuation, and task switching unresolved statically, then concludes that no dependency exists. The supporting `temp/d5/probes/bankdep_static.py` skips task switching, stops at indirect jumps, limits continuation depth, and searches immediate operands rather than tracking indirect pointer reads. The 53 runtime samples do not cover all branches or stage completions.

- **Basis:** Addendum §E D5 explicitly requires tracing **all affected execution paths** before adopting relocation without restoration.
- **Prescription:** Resolve the named dispatch/continuation/task paths with focused manual analysis and record their bank-selection invariants. Do not build a general analyzer. If a dependency exists, follow D5’s prescribed distinction between during-rendering and post-return dependencies.
- **Change together:** D5 conclusion and evidence in `docs/text-engine.md`/`docs/success.md`; assembly and regression checks only if the findings require a hook change. Actual dependency failure is **(unverified)**.

**B6 — Current-artifact QA is not recorded, and the follow-up identifies the wrong artifact as current.**  
`docs/qa-report.md:95` says the `1e762575…` copy is byte-identical to `output/`, but current output is `665ee521…`. Every tracked evidence index identifies an older ROM. The appended follow-up tests the old ROM, not the staff-font/orb/sid-176 changes. Local `temp/fix1/` screenshots and logs exist, but the tracked report does not bind them to current-artifact results.

- **Basis:** Plan §1(h), §5’s recapture requirement after translation changes, and hash-specific evidence requirements.
- **Prescription:** Correct the historical wording. Record current-hash evidence for sid 176, F6/F7 and their sheet consumer, and both orb assets/variants. Reuse unaffected evidence only with an explicit applicability explanation.
- **Change together:** QA report, current-hash evidence records, and the Q4/Q5 status descriptions. Do not relabel old captures with the new hash.

**B7 — ROM-derived disassembly dumps are tracked.**  
`git ls-files` includes five files under `qa/evidence/1e762575…/dis/`, including `orig_6957.txt` and `orig_renderer_6dda.txt`, containing extracted original machine-code bytes.

- **Basis:** Repository `CLAUDE.md` prohibits committing ROM dumps; the task explicitly requires checking ROM-derived tracked files.
- **Prescription:** Keep regenerable disassembly dumps in ignored local evidence; retain authored analysis, commands, hashes, and result summaries in tracked documentation.
- **Change together:** Ignore rules and evidence references. Any history rewrite requires a separate authorized decision.

**B8 — Automated emulator launches bypass required resource admission.**  
`tools/emu/run.py:65–67` launches Mesen directly, and `run_rounds.sh` starts two instances without `memcap`. `nice` does not provide the mandated memory cap or second-slot temperature/memory admission.

- **Basis:** Supplied host safety rules explicitly require `memcap` for emulator workloads.
- **Prescription:** Route the actual emulator process through the existing `memcap` mechanism, at one layer only; keep the worker itself outside it.
- **Change together:** QA launch examples and callers; verify child exit propagation and cleanup after timeout. No new scheduler.

## Findings

**F1 — Required cleanup is incomplete on publication failure.**  
`build.py:374–376` can leave `.<destination>.<pid>.tmp` after copy/rename failure. **Basis:** Invocation-owned temporary-file cleanup. **Prescription:** Remove that temporary file in `finally`. **Change together:** Publication-failure tests.

Partial ROM/BPS publication itself is **not a new blocker**: `review-v6.md` explicitly accepts accurate reporting instead of a transaction framework. Update the contradictory opening docstring/step-13 wording accordingly.

**F2 — Optional: scene-specific lint misses code-driven strings.**  
`lint.scene_key()` recognizes only `script XX`; `test_lint.py:61` explicitly accepts `?` for `code 6403`, whose strings belong to the affected subgame path. **Basis:** Addendum C2’s consumer-dependent ASCII restrictions. **Prescription:** Apply restrictions using the known consumer scene(s), including code-driven entries. **Change together:** Context metadata and the contrary test. Current affected translations do not demonstrate a visible failure.

**F3 — Optional: sprite comparison supports a narrower claim than “no corruption.”**  
`sprslot_cmp.py` independently pools tile hashes and palette hashes across all original frames, discarding sprite identity and tile/palette pairing. Missing original-frame windows are silently skipped. **Basis:** Q2 evidence interpretation. **Prescription:** Describe global membership as a screening check; use event-aligned comparisons for the disputed frames and report skipped coverage. **Change together:** Q2 wording and comparator output.

**F4 — Nit: staff comparison documentation disagrees with implementation.**  
`staffcmp.py` declares F6/F7 masking but its mask loop is `pass`. **Basis:** Reproducible QA interpretation. **Prescription:** Remove the unused masks and describe whole-image comparison, or implement the specifically intended exclusion. **Change together:** The report’s “excluding F6/F7” explanation.

**F5 — FYI: full-release work remains outstanding.**  
The report covers ROUND 0–10 completion on the older artifact; full routes, branches, current-hash coverage, Genesis Plus GX smoke, and release README are unfinished. **Basis:** Plan §1 and T13. **Prescription:** Keep this explicitly beta/limited coverage until those scheduled tasks finish. **Change together:** Release README and final QA summary. This is not a demand to complete T13 inside T11.

**F6 — Nit: current-state documentation needs reconciliation.**  
The catalog now has **11** target rows, while older denominator text says 10; D2 still names Galmuri7 although staff glyphs are authored; glossary notes retain unconfirmed orb candidates and inconsistent `지저제국` spacing. **Basis:** Single authoritative terminology/current facts. **Prescription:** Mark historical statements clearly and update current summaries. **Change together:** Addendum, text-engine inventory, glossary notes.

**F7 — FYI `[receipt]` / `[evidence]`.**  
The QA report lacks the prescribed worker receipt; several index “commands” are labels rather than executable commands. **Prescription:** Record the actual invocation, revision, exit code, and evidence paths; do not invent unavailable metadata. **Change together:** Affected QA records. These metadata issues alone do not block approval.

**Cross-consistency:** Placement sizes and encoding limits agree; D3 supports the 55-tile allocation historically. D5 proof scope, cumulative evidence ownership, current SHA attribution, and failure propagation do not agree with their claims. No significant production-code overengineering found. No concrete secret detected in the reviewed material.

## Needs verification

After fixes, by an execution worker:

```sh
python3 tools/test_lint.py
python3 tools/test_roundtrip.py
memcap -- python3 tools/test_rle_planar.py
memcap -- python3 tools/test_gfx.py 'original/Kenyuu Densetsu Yaiba (Japan).gg'
memcap -- python3 tools/test_build.py
```

Build twice into separate `temp/` destinations, compare ROM/BPS hashes, and independently reapply the BPS. After fixing evidence ownership and launch handling:

```sh
python3 tools/qa/dump_all_strings.py --rom output/yaiba-kor.gg
python3 tools/qa/sheet_check.py --rom output/yaiba-kor.gg
python3 tools/qa/speedcheck.py
```

Add focused verification for output collisions, failed publication cleanup, stale capture rejection, protected-pixel rejection, and report preservation. Complete the targeted D5 analysis before claiming dependency independence.

Later delta reviews will check these findings and fix-induced issues only; unrelated omissions will be raised only as Critical `[late]`.

RECEIPT: model=unknown effort=unknown role=review