#!/usr/bin/env bash
# survey runs: debug ROUND N (input temp/t1/probes/rN.txt), screenshot every 20f; orig and kor in parallel (2 emulators)
# Exit 1 if any run failed (every child's status is collected; the failed runs are listed).
cd "$(dirname "$0")/../.."
ORIG="original/Kenyuu Densetsu Yaiba (Japan).gg"; KOR=output/yaiba-kor.gg
FR=${FRAMES:-3600}
failed=()
for n in "$@"; do
  python3 tools/qa/runcap.py --rom "$ORIG" --name r${n}_orig --frames $FR --input temp/t1/probes/r$n.txt --every 20 --lite &
  p_orig=$!
  python3 tools/qa/runcap.py --rom "$KOR" --name r${n}_kor --frames $FR --input temp/t1/probes/r$n.txt --every 20 --lite &
  p_kor=$!
  wait $p_orig || failed+=("r${n}_orig")
  wait $p_kor || failed+=("r${n}_kor")
done
if [ ${#failed[@]} -gt 0 ]; then
  echo "FAILED runs: ${failed[*]}"
  exit 1
fi
