#!/usr/bin/env bash
# survey runs: debug ROUND N (input temp/t1/probes/rN.txt), screenshot every 20f; orig and kor in parallel (2 emulators)
cd "$(dirname "$0")/../.."
ORIG="original/Kenyuu Densetsu Yaiba (Japan).gg"; KOR=output/yaiba-kor.gg
FR=${FRAMES:-3600}
for n in "$@"; do
  python3 tools/qa/runcap.py --rom "$ORIG" --name r${n}_orig --frames $FR --input temp/t1/probes/r$n.txt --every 20 --lite &
  python3 tools/qa/runcap.py --rom "$KOR" --name r${n}_kor --frames $FR --input temp/t1/probes/r$n.txt --every 20 --lite &
  wait
done
