#!/usr/bin/env python3
"""Text speed check (plan T8): run input flows on the patched ROM, capture at frames, and verify each capture's window
name-table words + slot tiles against the string the renderer was drawing (id from the renderer-entry event log).

  speedcheck.py [--rom output/yaiba-kor.gg]

Stops at the first failed emulator run (exit 1, no stale capture is read); exit 1 if any capture is NG."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(ROOT / "tools/qa"))
import dump_all_strings as D  # noqa
FLOWS = {  # name: (input, frames, caps, note)
    "a18": ("temp/poc/inputs/a18.txt", 4800, [1940, 2600, 2700, 4000], "normal speed (script 18, tap only while waiting)"),
    "b18": ("temp/poc/inputs/b18.txt", 2800, [2320, 2600], "fast path: button tap at f2310 while sid 2 prints"),
    "d02": ("temp/poc/inputs/d02.txt", 5000, [4602, 4700], "zero delay: script 04 string id 0x40"),
}


def run_flow(rom_path, name, inp, frames, caps):
    """Capture one flow with runcap.py (which clears temp/qa8/spd_<name>/ first); returns its exit code."""
    return subprocess.run([sys.executable, str(ROOT / "tools/qa/runcap.py"), "--rom", str(rom_path), "--name", f"spd_{name}",
                           "--frames", str(frames), "--input", str(ROOT / inp), "--caps", ",".join(map(str, caps)),
                           "--events"], cwd=ROOT).returncode


def check_flow(rom, out, caps):
    """[(cap, id, verdict, why)] for the captures of one flow."""
    ev = [(int(m.group(1)), m.group(2)) for m in re.finditer(r"f=(\d+) text (\S+)", (out / "events.txt").read_text())]
    res = []
    for c in caps:
        ids = [int(e[1][3:], 16) for e in ev if e[0] <= c and e[1].startswith("id=")]
        if not ids:
            res.append((c, None, "NG", "no renderer entry before this frame"))
            continue
        v, why = D.verdict(rom, (out / f"cap{c:05d}_vram.bin").read_bytes(), ids[-1])
        res.append((c, ids[-1], v, why))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rom", default=str(ROOT / "output/yaiba-kor.gg"))
    a = ap.parse_args(argv)
    rom = Path(a.rom).read_bytes()
    ng = 0
    for name, (inp, fr, caps, note) in FLOWS.items():
        code = run_flow(a.rom, name, inp, fr, caps)
        if code:
            print(f"{name}: emulator run failed (exit {code}); stopped")
            return 1
        for c, cur, v, why in check_flow(rom, ROOT / "temp/qa8" / f"spd_{name}", caps):
            print(name, c, f"id={cur:02x}" if cur is not None else "id=-", v, why)
            ng += v != "OK"
    print(f"{ng} NG" if ng else "all OK")
    return 1 if ng else 0


if __name__ == "__main__":
    sys.exit(main())
