# RomPatcher.js BPS verification (retry heading back to straight-down shadow, c1728876)

- RomPatcher.js commit: 4f17297cd1dc0835a0b0747497fa15f5f63f1623 (same local shallow clone as the T9 check, Node v25.8.2)
- Method: official Node CLI (`index.js patch`), run locally, nothing uploaded. Checksum validation (-v) enabled.
- Inputs (copied to a fresh scratch work dir, SHA1 verified before run):
  - ROM 21b08c5c4b086e169d5f780cafc22c041e19807b
  - patch dist/yaiba-kor.bps 41e04c246b3b74480a795ac95898e1fa0d8e0f70

## Commands
```
S=/tmp/claude-1000/s/400253191107/scratchpad
mkdir $S/work14 && cp <original ROM> $S/work14/in.gg && cp dist/yaiba-kor.bps $S/work14/p.bps
cd $S/work14 && sha1sum in.gg p.bps
nice -n 15 node $S/rompatcher/index.js patch -v in.gg p.bps                    # exit 0
sha1sum "in (patched).gg"
```
Output: `successfully saved to in (patched).gg`

- Output SHA1: c1728876458de7eedf8194a8774c563d3ca6700e
- Expected SHA1: c1728876458de7eedf8194a8774c563d3ca6700e (`output/yaiba-kor.gg`; `tools/apply_bps.py` gives the same, exit 0)

## Verdict: PASS
(Web UI path not run; CLI uses the same rom-patcher-js/RomPatcher.js core.)
