# T9 RomPatcher.js BPS verification

- RomPatcher.js commit: 4f17297cd1dc0835a0b0747497fa15f5f63f1623 (shallow clone of github.com/marcrobledo/RomPatcher.js, Node v25.8.2)
- Method: official Node CLI (`index.js patch`), run locally, nothing uploaded. Checksum validation (-v) enabled.
- Inputs (copied to scratch work dir, SHA1 verified before run):
  - ROM 21b08c5c4b086e169d5f780cafc22c041e19807b
  - patch dist/yaiba-kor.bps 18f4adacb7d4cbd8b50df113bf30870d60c14395

## Commands
```
S=/tmp/claude-1000/s/400253191107/scratchpad
git clone --depth 1 https://github.com/marcrobledo/RomPatcher.js $S/rompatcher   # exit 0
cd $S/rompatcher && npm install --no-audit --no-fund                            # exit 0
cd $S/work && node $S/rompatcher/index.js patch -v in.gg p.bps                  # exit 0
sha1sum "in (patched).gg"
```
Output: `successfully saved to in (patched).gg` (512.0K)

- Output SHA1: 665ee521a3c066ecc90e2ff3aa6daa8bf5945212
- Expected SHA1: 665ee521a3c066ecc90e2ff3aa6daa8bf5945212

## Verdict: PASS
(Web UI path not run; CLI uses the same rom-patcher-js/RomPatcher.js core.)
