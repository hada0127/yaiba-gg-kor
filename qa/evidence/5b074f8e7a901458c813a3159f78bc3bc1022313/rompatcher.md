# RomPatcher.js BPS verification (orb glyph stroke weight, 5b074f8e)

- RomPatcher.js commit: 4f17297cd1dc0835a0b0747497fa15f5f63f1623 (same local shallow clone as the T9 check, Node v25.8.2)
- Method: official Node CLI (`index.js patch`), run locally, nothing uploaded. Checksum validation (-v) enabled.
- Inputs (copied to a fresh scratch work dir, SHA1 verified before run):
  - ROM 21b08c5c4b086e169d5f780cafc22c041e19807b
  - patch dist/yaiba-kor.bps 4d2574ca5f0a767f406b2994c437ccc1e39f0841

## Commands
```
S=/tmp/claude-1000/s/400253191107/scratchpad
mkdir $S/work10 && cp <original ROM> $S/work10/in.gg && cp dist/yaiba-kor.bps $S/work10/p.bps
cd $S/work10 && sha1sum in.gg p.bps
nice -n 15 node $S/rompatcher/index.js patch -v in.gg p.bps                    # exit 0
sha1sum "in (patched).gg"
```
Output: `successfully saved to in (patched).gg` (512.0K)

- Output SHA1: 5b074f8e7a901458c813a3159f78bc3bc1022313
- Expected SHA1: 5b074f8e7a901458c813a3159f78bc3bc1022313 (`output/yaiba-kor.gg`; `tools/apply_bps.py` gives the same)

## Verdict: PASS
(Web UI path not run; CLI uses the same rom-patcher-js/RomPatcher.js core.)
