#!/usr/bin/env python3
"""Minimal BPS encoder (ported from aw-kor tools/make_bps.py, plan 2.8).

Emits only SourceRead and TargetRead actions and needs source and target of the same size.
Applying is tools/apply_bps.py (a separate, independent implementation).

  make_bps.py <source> <target> <out.bps>
"""
import struct
import sys
import zlib


def varint(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def crc(data):
    return struct.pack("<I", zlib.crc32(data) & 0xFFFFFFFF)


def make_bps(src, tgt):
    if len(src) != len(tgt):
        raise ValueError("this minimal encoder needs equal sizes")
    p = bytearray(b"BPS1") + varint(len(src)) + varint(len(tgt)) + varint(0)
    i, n = 0, len(src)
    while i < n:
        same = src[i] == tgt[i]
        j = i
        while j < n and (src[j] == tgt[j]) == same:
            j += 1
        if same:
            p += varint((j - i - 1) << 2 | 0)            # SourceRead
        else:
            p += varint((j - i - 1) << 2 | 1) + tgt[i:j]  # TargetRead
        i = j
    p += crc(src) + crc(tgt)
    p += crc(bytes(p))
    return bytes(p)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__.strip().splitlines()[-1])
    src, tgt = (open(p, "rb").read() for p in sys.argv[1:3])
    patch = make_bps(src, tgt)
    with open(sys.argv[3], "wb") as f:
        f.write(patch)
    print(f"wrote {sys.argv[3]} ({len(patch)} B)")


if __name__ == "__main__":
    main()
