#!/usr/bin/env python3
"""route.py ROM N OUT [--env K=V ...] [--frames F]: debug-menu entry for ROUND N then tools/qa/bot.lua assisted play. Writes OUT/{bot.txt,shots/}."""
import argparse, os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser(); ap.add_argument("rom"); ap.add_argument("n", type=int); ap.add_argument("out")
ap.add_argument("--frames", type=int, default=40000); ap.add_argument("--env", action="append", default=[]); ap.add_argument("--probe", default=str(ROOT / "tools/qa/bot.lua"))
ap.add_argument("--orig", action="store_true"); ap.add_argument("--timeout", type=int, default=900)
a = ap.parse_args()
out = Path(a.out).resolve(); (out / "shots").mkdir(parents=True, exist_ok=True)
L = [l for l in open(ROOT / "temp/t0/inputs/debug.txt") if l.strip() and not l.startswith("#")]
f = 1500; L.append(f"{f} 4 down\n"); f += 12
for i in range(a.n): L.append(f"{f} 4 one\n"); f += 10
f += 10; L.append(f"{f} 4 start\n"); f += 230; L.append(f"{f} 4 start\n")
(out / "entry.txt").write_text("".join(L))
env = dict(os.environ, QA_DIR=str(ROOT / "tools/qa"), BOT_FROM=str(f + 30), BOT_N0=str(a.n), BOT_MAX=str(a.frames), SHOTS_DIR=str(out / "shots"))
if a.orig: env["CAP_EV_START"] = "0x6de8"
for kv in a.env: k, v = kv.split("=", 1); env[k] = v
cmd = ["nice", "-n", "15", sys.executable, str(ROOT / "tools/emu/run.py"), a.rom, "--frames", str(a.frames + 10), "--input", str(out / "entry.txt"),
       "--probe", a.probe, "--out", str(out), "--timeout", str(a.timeout)]
sys.exit(subprocess.run(cmd, env=env).returncode)
