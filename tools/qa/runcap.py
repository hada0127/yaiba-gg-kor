#!/usr/bin/env python3
"""QA run helper: boot ROM in Mesen via tools/emu/run.py with tools/qa/cap.lua; outputs to temp/qa8/<name>/.
  runcap.py --rom R --name N --frames F [--input I] [--caps 1,2] [--every 20 --from 0 --to F] [--lite] [--psg] [--events] [--probe P]
"""
import argparse, os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("--rom", required=True); ap.add_argument("--name", required=True)
ap.add_argument("--frames", type=int, required=True); ap.add_argument("--input")
ap.add_argument("--caps", default=""); ap.add_argument("--every", default="0")
ap.add_argument("--from", dest="frm", default="0"); ap.add_argument("--to", default="999999")
ap.add_argument("--lite", action="store_true"); ap.add_argument("--psg", action="store_true")
ap.add_argument("--events", action="store_true"); ap.add_argument("--probe", default=str(ROOT / "tools/qa/cap.lua"))
ap.add_argument("--timeout", type=int, default=900); ap.add_argument("--poke", default="")
a = ap.parse_args()
env = dict(os.environ, CAP_FRAMES=a.caps, CAP_EVERY=a.every, CAP_FROM=a.frm, CAP_TO=a.to,
           CAP_LITE="1" if a.lite else "0", CAP_PSG="1" if a.psg else "0", CAP_EVENTS="1" if a.events else "0", POKE=a.poke, QA_DIR=str(ROOT / "tools/qa"))
out = ROOT / "temp/qa8" / a.name
cmd = ["nice", "-n", "15", sys.executable, str(ROOT / "tools/emu/run.py"), a.rom, "--frames", str(a.frames),
       "--probe", a.probe, "--out", str(out), "--timeout", str(a.timeout)]
if a.input: cmd += ["--input", a.input]
r = subprocess.run(cmd, env=env)
sys.exit(r.returncode)
