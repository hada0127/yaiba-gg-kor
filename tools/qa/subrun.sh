#!/usr/bin/env bash
# subrun.sh K|O ROUND NAME P DOWN BOTH PHASE [frames]: ROUND 35 sub-game aligned test via tools/qa/sub2.lua
cd "$(dirname "$0")/../.."
W=$1; N=$2; NAME=$3; P=$4; DN=$5; BO=$6; PH=$7; FR=${8:-6000}
if [ $W = K ]; then ROM=temp/qa3/rom-665ee5.gg; X=""; else ROM="original/Kenyuu Densetsu Yaiba (Japan).gg"; X="--orig"; fi
python3 tools/qa/route.py "$ROM" $N temp/qa3/t13/sub_${NAME}_$W $X --probe tools/qa/sub2.lua --env SUB_P=$P --env SUB_DOWN=$DN --env SUB_BOTH=$BO --env SUB_PHASE=$PH --env FORCE_R=${FORCE_R:-0} --env SUB_MODE=${SUB_MODE:-} --env SUB_DELAY=${SUB_DELAY:-0} --frames $FR >/dev/null 2>&1
