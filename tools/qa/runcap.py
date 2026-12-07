#!/usr/bin/env python3
"""QA run helper: boot ROM in Mesen via tools/emu/run.py with tools/qa/cap.lua; outputs to temp/qa8/<name>/.
  runcap.py --rom R --name N --frames F [--input I] [--caps 1,2] [--every 20 --from 0 --to F] [--lite] [--psg] [--events] [--probe P]
temp/qa8/<name>/ belongs to this invocation: it is emptied before the emulator starts, so a failed run
never leaves earlier captures that look like its own. Exit code = the emulator run's.
"""
import argparse, os, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
QA8 = ROOT / "temp/qa8"


def fresh_out(name):
    """Empty capture dir temp/qa8/<name>/ (name must be a plain directory name)."""
    if not name or name in (".", "..") or "/" in name or os.sep in name:
        raise SystemExit(f"--name must be a plain directory name, got {name!r}")
    out = QA8 / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True); ap.add_argument("--name", required=True)
    ap.add_argument("--frames", type=int, required=True); ap.add_argument("--input")
    ap.add_argument("--caps", default=""); ap.add_argument("--every", default="0")
    ap.add_argument("--from", dest="frm", default="0"); ap.add_argument("--to", default="999999")
    ap.add_argument("--lite", action="store_true"); ap.add_argument("--psg", action="store_true")
    ap.add_argument("--events", action="store_true"); ap.add_argument("--probe", default=str(ROOT / "tools/qa/cap.lua"))
    ap.add_argument("--timeout", type=int, default=900); ap.add_argument("--poke", default="")
    a = ap.parse_args(argv)
    env = dict(os.environ, CAP_FRAMES=a.caps, CAP_EVERY=a.every, CAP_FROM=a.frm, CAP_TO=a.to,
               CAP_LITE="1" if a.lite else "0", CAP_PSG="1" if a.psg else "0", CAP_EVENTS="1" if a.events else "0", POKE=a.poke, QA_DIR=str(ROOT / "tools/qa"))
    out = fresh_out(a.name)
    cmd = ["nice", "-n", "15", sys.executable, str(ROOT / "tools/emu/run.py"), a.rom, "--frames", str(a.frames),
           "--probe", a.probe, "--out", str(out), "--timeout", str(a.timeout)]
    if a.input: cmd += ["--input", a.input]
    return subprocess.run(cmd, env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
