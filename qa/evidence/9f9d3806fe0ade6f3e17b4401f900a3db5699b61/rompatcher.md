# RomPatcher.js BPS verification (heading glyph diagonal shadow, 9f9d3806)

- RomPatcher.js commit: 4f17297cd1dc0835a0b0747497fa15f5f63f1623 (same local shallow clone as the T9 check, Node v25.8.2)
- Method: official Node CLI (`index.js patch`), run locally, nothing uploaded. Checksum validation (-v) enabled.
- Inputs (copied to a fresh scratch work dir, SHA1 verified before run):
  - ROM 21b08c5c4b086e169d5f780cafc22c041e19807b
  - patch dist/yaiba-kor.bps caddc84d2f659e97d717a802a4faca8e02fba7e0

## Commands
```
S=/tmp/claude-1000/s/400253191107/scratchpad
mkdir $S/work13 && cp <original ROM> $S/work13/in.gg && cp dist/yaiba-kor.bps $S/work13/p.bps
cd $S/work13 && sha1sum in.gg p.bps
nice -n 15 node $S/rompatcher/index.js patch -v in.gg p.bps                    # exit 0
sha1sum "in (patched).gg"
```
Output: `successfully saved to in (patched).gg`

- Output SHA1: 9f9d3806fe0ade6f3e17b4401f900a3db5699b61
- Expected SHA1: 9f9d3806fe0ade6f3e17b4401f900a3db5699b61 (`output/yaiba-kor.gg`; `tools/apply_bps.py` gives the same, exit 0)

## Verdict: PASS
(Web UI path not run; CLI uses the same rom-patcher-js/RomPatcher.js core.)
