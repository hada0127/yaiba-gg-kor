# RomPatcher.js BPS verification (round-card / retry heading glyphs, 662f98cd)

- RomPatcher.js commit: 4f17297cd1dc0835a0b0747497fa15f5f63f1623 (same local shallow clone as the T9 check, Node v25.8.2)
- Method: official Node CLI (`index.js patch`), run locally, nothing uploaded. Checksum validation (-v) enabled.
- Inputs (copied to a fresh scratch work dir, SHA1 verified before run):
  - ROM 21b08c5c4b086e169d5f780cafc22c041e19807b
  - patch dist/yaiba-kor.bps b07bb1c6832faded00e5e02f017670d0fbe9538f

## Commands
```
S=/tmp/claude-1000/s/400253191107/scratchpad
mkdir $S/work12 && cp <original ROM> $S/work12/in.gg && cp dist/yaiba-kor.bps $S/work12/p.bps
cd $S/work12 && sha1sum in.gg p.bps
nice -n 15 node $S/rompatcher/index.js patch -v in.gg p.bps                    # exit 0
sha1sum "in (patched).gg"
```
Output: `successfully saved to in (patched).gg`

- Output SHA1: 662f98cda51512c485b8df0f8a9fe0b1f5c8a1ad
- Expected SHA1: 662f98cda51512c485b8df0f8a9fe0b1f5c8a1ad (`output/yaiba-kor.gg`; `tools/apply_bps.py` gives the same, exit 0)

## Verdict: PASS
(Web UI path not run; CLI uses the same rom-patcher-js/RomPatcher.js core.)
