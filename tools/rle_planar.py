#!/usr/bin/env python3
"""Reference decoder for the game's interleaved RLE graphics format (T1-10).

Consumer: 0x3a0f (to VRAM, via 0x3a26) and 0x39d5 (to RAM, via 0x39ec); same stream rules.
Stream: byte N (interleave count, normally 4 = bitplanes), then N sub-streams, one per
interleave lane i = 0..N-1. Each sub-stream is a list of segments ending with 0x00:
  c & 0x80 -> literal: copy the next (c & 0x7f) bytes   (c == 0x80 means 256 bytes: DJNZ with B=0)
  else     -> run: repeat the next byte c times
Output byte k of lane i goes to dest + i + k*N.

  rle_planar.py <rom> <file_offset>  -> prints input length, per-lane output lengths, output size
"""
import sys


def decode(rom, off):
    """Return (output bytes, input bytes consumed, per-lane lengths). Raises on a truncated stream."""
    n = rom[off]
    pos = off + 1
    lanes = []
    for _ in range(n):
        lane = bytearray()
        while True:
            c = rom[pos]
            pos += 1
            if c == 0:
                break
            count = (c & 0x7F) or 0x100 if c & 0x80 else c
            if c & 0x80:
                lane += rom[pos:pos + count]
                pos += count
            else:
                lane += bytes([rom[pos]]) * count
                pos += 1
            if pos > len(rom):
                raise ValueError(f"truncated stream at {off:#x}")
        lanes.append(lane)
    size = max((i + (len(l) - 1) * n + 1) for i, l in enumerate(lanes) if l) if any(lanes) else 0
    out = bytearray(size)
    for i, lane in enumerate(lanes):
        for k, b in enumerate(lane):
            out[i + k * n] = b
    return bytes(out), pos - off, [len(l) for l in lanes]


def main():
    rom = open(sys.argv[1], "rb").read()
    off = int(sys.argv[2], 0)
    out, used, lanes = decode(rom, off)
    print(f"stream {off:#07x}: in={used} lanes={lanes} out={len(out)} ({len(out) // 32} tiles)")


if __name__ == "__main__":
    main()
