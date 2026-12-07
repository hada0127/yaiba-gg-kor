#!/usr/bin/env bash
# Disassemble a file range of a ROM as Z80 at a given logical address (Ghidra headless).
# usage: tools/ghidra/disasm.sh <rom> <file_offset> <logical_base> <length> <out.txt>
set -euo pipefail
[ $# -eq 5 ] || { sed -n 3p "$0"; exit 2; }
ROM=$(realpath "$1"); OFF=$2; BASE=$3; LEN=$4; OUT=$(realpath -m "$5")
HERE=$(cd "$(dirname "$0")" && pwd)
GHIDRA=${GHIDRA_HOME:-$HOME/.local/opt/ghidra_12.1.4_PUBLIC}
export JAVA_HOME=${JAVA_HOME_21:-$HOME/.local/opt/jdk-21.0.12.1+1}
export PATH="$JAVA_HOME/bin:$PATH"   # PATH java may be a broken mise shim
PROJ=$(mktemp -d)
trap 'rm -rf "$PROJ"' EXIT
nice -n 15 "$GHIDRA/support/analyzeHeadless" "$PROJ" disasm -deleteProject -noanalysis -max-cpu 4 \
  -import "$ROM" -loader BinaryLoader -loader-baseAddr "$BASE" -loader-fileOffset "$OFF" -loader-length "$LEN" \
  -processor z80:LE:16:default -scriptPath "$HERE" -postScript DumpDisasm.java "$OUT" > "$OUT.log" 2>&1
echo "wrote $OUT"
