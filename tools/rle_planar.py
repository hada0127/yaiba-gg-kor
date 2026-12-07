#!/usr/bin/env python3
"""Reference decoder/encoder for the game's interleaved RLE graphics format (T1-10, T1c).

Consumer: 0x3a0f (to VRAM, via 0x3a26) and 0x39d5 (to RAM, via 0x39ec); same stream rules.
Stream: byte N (interleave count, 4 = bitplanes), then N sub-streams, one per
interleave lane i = 0..N-1. Each sub-stream is a list of segments ending with 0x00:
  c & 0x80 -> literal: copy the next (c & 0x7f) bytes   (c == 0x80 means 256 bytes: DJNZ with B=0)
  else     -> run: repeat the next byte c times
Output byte k of lane i goes to dest + i + k*N.
Only N = 4 is supported (every known stream); all lanes must have the same length.
The format is not canonical: compare decoded bytes, not stream bytes.

  rle_planar.py <rom> <file_offset>  -> prints input length, per-lane output lengths, output size
"""
import sys

LANES = 4
MAX_RUN = 0x7F      # run header c = 1..0x7f
MAX_LITERAL = 0x7F  # literal header 0x81..0xff (0x80 = 256 is valid but not emitted)


def decode(rom, off, expected_size=None):
    """Return (output bytes, input bytes consumed, per-lane lengths). Raises ValueError on a bad stream."""
    if off >= len(rom):
        raise ValueError(f"truncated stream at {off:#x}")
    n = rom[off]
    if n != LANES:
        raise ValueError(f"unsupported lane count {n} at {off:#x}")
    pos = off + 1
    lanes = []
    for _ in range(n):
        lane = bytearray()
        while True:
            if pos >= len(rom):
                raise ValueError(f"truncated stream at {off:#x} (missing terminator)")
            c = rom[pos]
            pos += 1
            if c == 0:
                break
            if c & 0x80:
                count = (c & 0x7F) or 0x100
                chunk = rom[pos:pos + count]
            else:
                count = 1
                chunk = rom[pos:pos + 1] * c
            if pos + count > len(rom):
                raise ValueError(f"truncated stream at {off:#x}")
            lane += chunk
            pos += count
        lanes.append(lane)
    if len({len(l) for l in lanes}) != 1:
        raise ValueError(f"lane lengths differ at {off:#x}: {[len(l) for l in lanes]}")
    out = bytearray(len(lanes[0]) * n)
    for i, lane in enumerate(lanes):
        out[i::n] = lane
    if expected_size is not None and len(out) != expected_size:
        raise ValueError(f"output size {len(out)} != expected {expected_size} at {off:#x}")
    return bytes(out), pos - off, [len(l) for l in lanes]


def encode_lane(lane):
    """Shortest stream for one lane (runs 1..MAX_RUN, literals 1..MAX_LITERAL), ending with 0x00."""
    n = len(lane)
    cost = [0] + [None] * n  # cost[i] = bytes to encode lane[:i]
    step = [None] * (n + 1)  # step[i] = (start, is_run) of the last segment
    for i in range(1, n + 1):
        same = True
        for start in range(i - 1, max(i - MAX_RUN, 0) - 1, -1):
            same = same and lane[start] == lane[i - 1]
            for is_run, c in ((True, 2), (False, 1 + i - start)):
                if (same or not is_run) and (cost[i] is None or cost[start] + c < cost[i]):
                    cost[i], step[i] = cost[start] + c, (start, is_run)
    segs = []
    i = n
    while i:
        start, is_run = step[i]
        segs.append(bytes([i - start, lane[start]]) if is_run else bytes([0x80 | (i - start)]) + lane[start:i])
        i = start
    return b"".join(reversed(segs)) + b"\0"


def encode(data):
    """Encode tile bytes (length a multiple of LANES) into a stream that decode() maps back to data."""
    if not data or len(data) % LANES:
        raise ValueError(f"data length {len(data)} is not a positive multiple of {LANES}")
    return bytes([LANES]) + b"".join(encode_lane(data[i::LANES]) for i in range(LANES))


def main():
    rom = open(sys.argv[1], "rb").read()
    off = int(sys.argv[2], 0)
    out, used, lanes = decode(rom, off)
    print(f"stream {off:#07x}: in={used} lanes={lanes} out={len(out)} ({len(out) // 32} tiles)")


if __name__ == "__main__":
    main()
