#!/usr/bin/env python3
"""Boot a Game Gear ROM headless in Mesen 2 (--testrunner), run N frames,
replay an input script, then save screen.png / vram.bin / nametable.bin /
cram.bin / report.txt into --out.

Input script: one line per press, "<start_frame> <hold_frames> <buttons>",
buttons joined by '+' from up/down/left/right/one/two/start. '#' = comment.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MESEN_SRC = Path.home() / ".local/share/emucap/mesen/2.2.1/Mesen"
PORTABLE = ROOT / "temp/emu/portable"  # Mesen runs portable when settings.json sits beside it
SETTINGS = '{"Debug":{"ScriptWindow":{"AllowIoOsAccess":true,"AllowNetworkAccess":false,"ScriptTimeout":60}},"Preferences":{"SingleInstance":false},"Sms":{"RamPowerOnState":"AllZeros","GameGearRegion":"NtscJapan","Port1":{"Type":"SmsController"}}}\n'
BUTTONS = {"up", "down", "left", "right", "one", "two", "start"}
LUA_NAME = {"start": "pause"}  # Mesen SmsController key for GG Start is "pause"


def parse_inputs(path):
    items = []
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        start, hold, buttons = line.split()
        names = buttons.split("+")
        bad = [b for b in names if b not in BUTTONS]
        if bad:
            sys.exit(f"{path}:{n}: unknown button {bad}")
        items.append(f"{int(start)}:{int(hold)}:{'+'.join(LUA_NAME.get(b, b) for b in names)}")
    return ";".join(items)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--input", help="input script file")
    ap.add_argument("--exec-addr", default="0x0038", help="Z80 address counted by an exec callback")
    ap.add_argument("--probe", help="extra Lua file run inside run.lua (sees RUN.frame, RUN.out)")
    ap.add_argument("--timeout", type=int, default=120)
    a = ap.parse_args()

    PORTABLE.mkdir(parents=True, exist_ok=True)
    mesen = PORTABLE / "Mesen"
    if not mesen.exists():
        shutil.copy2(MESEN_SRC, mesen)
    (PORTABLE / "settings.json").write_text(SETTINGS)

    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ,
               RUN_OUT=str(out),
               RUN_FRAMES=str(a.frames),
               RUN_INPUTS=parse_inputs(a.input) if a.input else "",
               RUN_EXEC_ADDR=str(int(a.exec_addr, 0)),
               RUN_PROBE=str(Path(a.probe).resolve()) if a.probe else "")
    cmd = [str(mesen), "--testrunner", str(Path(a.rom).resolve()), str(Path(__file__).with_name("run.lua"))]
    with open(out / "mesen.log", "w") as log:
        r = subprocess.run(cmd, cwd=PORTABLE, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=a.timeout)
    print(f"mesen exit={r.returncode} out={out}")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
