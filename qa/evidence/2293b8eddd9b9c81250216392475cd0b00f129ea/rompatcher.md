# RomPatcher.js BPS verification (center orb 뇌 stroke weight, 빙 받침 position, 2293b8ed)

- RomPatcher.js commit: 4f17297cd1dc0835a0b0747497fa15f5f63f1623 (same local shallow clone as the T9 check, Node v25.8.2)
- Method: official Node CLI (`index.js patch`), run locally, nothing uploaded. Checksum validation (-v) enabled.
- Inputs (copied to a fresh scratch work dir, SHA1 verified before run):
  - ROM 21b08c5c4b086e169d5f780cafc22c041e19807b
  - patch dist/yaiba-kor.bps a008a1aee2d3dbc3d60bf69d4b09acb1de0c8ac7

## Commands
```
S=/tmp/claude-1000/s/400253191107/scratchpad
mkdir $S/work11 && cp <original ROM> $S/work11/in.gg && cp dist/yaiba-kor.bps $S/work11/p.bps
cd $S/work11 && sha1sum in.gg p.bps
nice -n 15 node $S/rompatcher/index.js patch -v in.gg p.bps                    # exit 0
sha1sum "in (patched).gg"
```
Output: `successfully saved to in (patched).gg`

- Output SHA1: 2293b8eddd9b9c81250216392475cd0b00f129ea
- Expected SHA1: 2293b8eddd9b9c81250216392475cd0b00f129ea (`output/yaiba-kor.gg`; `tools/apply_bps.py` gives the same, exit 0)

## Verdict: PASS
(Web UI path not run; CLI uses the same rom-patcher-js/RomPatcher.js core.)
