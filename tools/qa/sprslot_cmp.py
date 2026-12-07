#!/usr/bin/env python3
"""sprslot_cmp.py orig/sprslot.txt kor/sprslot.txt [--win N]: compare sprites that reference tile numbers 0xC8-0xFF (VRAM 0x1900-0x1FFF, the dialogue glyph slots).
Per patched frame with such sprites: compare each sprite's tile bytes with the original run at the same frame (+-N frames, default 3; power-on phase is not fixed).
Reports: frames with slot sprites; frames while the renderer is active (win) and while the BG dialogue-window heuristic is true (wv, over-triggers on scenes whose BG uses palette-1 tiles 0xC8+); frames where slot VRAM differs from original;
mismatch_window = tile bytes/CRAM match no original frame within +-N; mismatch_global = tile bytes/CRAM never seen in the original at any frame.
Screening check only: mismatch_global pools every tile hash and every CRAM hash of the original run, so sprite identity and the
tile/palette pairing are not compared; 0 means "no unseen tile bytes or palette", not "no corruption". Patched frames with slot
sprites but no original frame within +-N are not compared and are counted in skipped_no_orig_window."""
import re, sys
def load(p):
    d = {}
    for l in open(p):
        m = re.match(r"f=(\d+) slotH=(\w+) win=(\d) n=(\d+) hits=(.*?) crH=(\w+) wv=(\d)", l.strip())
        if not m: continue
        hits = []
        for h in [x for x in m.group(5).split(";") if x]:
            a, tile_h = h.rsplit(",", 1)
            hits.append((a, tile_h))
        d[int(m.group(1))] = dict(slot=m.group(2), win=int(m.group(3)), n=int(m.group(4)), hits=hits, cr=m.group(6), wv=int(m.group(7)))
    return d
o, k = load(sys.argv[1]), load(sys.argv[2])
W = int(sys.argv[sys.argv.index("--win") + 1]) if "--win" in sys.argv else 3
gh = {h for x in o.values() for (_, h) in x["hits"]}     # every slot-sprite tile hash the ORIGINAL ever shows
gc = {x["cr"] for x in o.values()}                         # every sprite-palette CRAM hash of the original
c = dict(slot_frames=0, skipped_no_orig_window=0, renderer_active=0, win_heuristic=0, slot_differs=0, mismatch_window=0, mismatch_global=0, mismatch_global_while_renderer=0, dlg_frames=0)
mm = []
for f in sorted(k):
    K = k[f]
    if K["win"] or K["wv"]: c["dlg_frames"] += 1
    if not K["hits"]: continue
    O = [o[g] for g in range(f - W, f + W + 1) if g in o]
    if not O:
        c["skipped_no_orig_window"] += 1
        continue
    c["slot_frames"] += 1
    ov = K["win"]
    if K["win"]: c["renderer_active"] += 1
    if K["wv"]: c["win_heuristic"] += 1
    if all(x["slot"] != K["slot"] for x in O): c["slot_differs"] += 1
    ohash = {h for x in O for (_, h) in x["hits"]}
    bad = [(a, h) for (a, h) in K["hits"] if h not in ohash]
    cram_bad = all(x["cr"] != K["cr"] for x in O)
    if bad or cram_bad:
        c["mismatch_window"] += 1
    gbad = [(a, h) for (a, h) in K["hits"] if h not in gh]
    gcram = K["cr"] not in gc
    if gbad or gcram:
        c["mismatch_global"] += 1
        if ov: c["mismatch_global_while_renderer"] += 1
        mm.append((f, ov, len(gbad), gcram))
print("screening (pooled hashes, not sprite-aligned):", c)
for x in mm[:30]: print("mismatch_global (frame, renderer active, #sprites with unseen tile bytes, CRAM unseen)", x)
