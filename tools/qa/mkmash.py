#!/usr/bin/env python3
"""mkmash.py N out.txt START_F END_F [step] [button]: debug entry for ROUND N, then from START_F tap button every `step` frames (3 held)."""
import sys
n, path, s, e = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
step = int(sys.argv[5]) if len(sys.argv) > 5 else 6
btn = sys.argv[6] if len(sys.argv) > 6 else "one"
L = [l for l in open("temp/t0/inputs/debug.txt") if l.strip() and not l.startswith("#")]
f = 1500; L.append(f"{f} 4 down\n"); f += 12
for i in range(n): L.append(f"{f} 4 one\n"); f += 10
f += 10; L.append(f"{f} 4 start\n")
f += 230; L.append(f"{f} 4 start\n")
for t in range(s, e, step): L.append(f"{t} 3 {btn}\n")
open(path, "w").writelines(L)
