#!/usr/bin/env python3
"""cmproute.py PREFIX_K PREFIX_O ROUNDS...: compare bot.txt of patched vs original per round: ROUND sequence + text-id sequence (frames ignored)."""
import sys, re
def parse(p):
    rounds, texts, cheat, tail = [], [], 0, ""
    try: L = open(p + "/bot.txt").read().splitlines()
    except FileNotFoundError: return None
    for l in L:
        m = re.search(r"ROUND (\d+) type=(\d)", l)
        if m: rounds.append(int(m.group(1)))
        m = re.search(r"TEXT id=([0-9a-f]+)", l)
        if m: texts.append(m.group(1))
        if "CHEAT" in l: cheat += 1
        tail = l.split(" ", 1)[1] if " " in l else l
    return rounds, texts, cheat, tail
pk, po = sys.argv[1], sys.argv[2]
for n in sys.argv[3:]:
    k, o = parse(f"{pk}{n}"), parse(f"{po}{n}")
    if not k or not o: print(n, "missing"); continue
    same_r, same_t = k[0] == o[0], k[1] == o[1]
    print(f"r{n}: rounds K={k[0]} O={o[0]} {'SAME' if same_r else 'DIFF'} | texts {len(k[1])}/{len(o[1])} {'SAME' if same_t else 'DIFF'} | cheat K={k[2]} O={o[2]} | end K={k[3]} O={o[3]}")
    if not same_t:
        a, b = k[1], o[1]
        i = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
        print(f"    first text diff at #{i}: K={a[max(0,i-2):i+4]} O={b[max(0,i-2):i+4]}")
