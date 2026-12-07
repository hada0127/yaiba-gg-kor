#!/usr/bin/env python3
"""mkroute.py N out.txt START_F END_F [mode]: debug-menu entry for ROUND N (same keys as temp/t1/probes/mkround.py), then from START_F to END_F
hold right and tap button 1 (attack) every 12 frames; mode 'jump' also taps button 2 every 60 frames."""
import sys
n, path, s, e = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
mode = sys.argv[5] if len(sys.argv) > 5 else ""
period = int(sys.argv[6]) if len(sys.argv) > 6 else 60
hold = int(sys.argv[7]) if len(sys.argv) > 7 else 6
L = [l for l in open("temp/t0/inputs/debug.txt") if l.strip() and not l.startswith("#")]
f = 1500; L.append(f"{f} 4 down\n"); f += 12
for i in range(n): L.append(f"{f} 4 one\n"); f += 10
f += 10; L.append(f"{f} 4 start\n")
f += 230; L.append(f"{f} 4 start\n")
L.append(f"{s} {e - s} right\n")
for t in range(s, e, 12): L.append(f"{t} 3 one\n")
if mode == "jump":
    for t in range(s + 30, e, period): L.append(f"{t} {hold} two\n")
open(path, "w").writelines(L)
