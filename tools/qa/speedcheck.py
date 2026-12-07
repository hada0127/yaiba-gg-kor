#!/usr/bin/env python3
"""Text speed check (plan T8): run input flows on the patched ROM, capture at frames, and verify each capture's window
name-table words + slot tiles against the string the renderer was drawing (id from the renderer-entry event log)."""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(ROOT / "tools/qa"))
import dump_all_strings as D  # noqa
ROM = ROOT / "output/yaiba-kor.gg"; rom = ROM.read_bytes()
FLOWS = {  # name: (input, frames, caps, note)
    "a18": ("temp/poc/inputs/a18.txt", 4800, [1940, 2600, 2700, 4000], "normal speed (script 18, tap only while waiting)"),
    "b18": ("temp/poc/inputs/b18.txt", 2800, [2320, 2600], "fast path: button tap at f2310 while sid 2 prints"),
    "d02": ("temp/poc/inputs/d02.txt", 5000, [4602, 4700], "zero delay: script 04 string id 0x40"),
}
res = []
for name, (inp, fr, caps, note) in FLOWS.items():
    r = subprocess.run([sys.executable, str(ROOT / "tools/qa/runcap.py"), "--rom", str(ROM), "--name", f"spd_{name}", "--frames", str(fr),
                        "--input", str(ROOT / inp), "--caps", ",".join(map(str, caps)), "--events"], cwd=ROOT)
    out = ROOT / "temp/qa8" / f"spd_{name}"
    ev = [(int(m.group(1)), m.group(2)) for m in re.finditer(r"f=(\d+) text (\S+)", (out / "events.txt").read_text())]
    for c in caps:
        last = [e for e in ev if e[0] <= c]
        ids = [int(e[1][3:], 16) for e in last if e[1].startswith("id=")]
        cur = ids[-1]
        v, why = D.verdict(rom, (out / f"cap{c:05d}_vram.bin").read_bytes(), cur)
        res.append((name, c, cur, v, why, note, r.returncode))
        print(name, c, f"id={cur:02x}", v, why, "exit", r.returncode)
