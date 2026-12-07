#!/usr/bin/env python3
"""Independent BPS applier (all four actions, CRC checks), used to re-apply the built patch.

  apply_bps.py <source> <patch.bps> <out>
"""
import struct
import sys
import zlib


def read_varint(buf, pos):
    value, shift = 0, 1
    while True:
        x = buf[pos]
        pos += 1
        value += (x & 0x7F) * shift
        if x & 0x80:
            return value, pos
        shift <<= 7
        value += shift


def signed(n):
    return -(n >> 1) if n & 1 else n >> 1


def crc(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def apply_bps(src, patch):
    """Return the target; raises ValueError on a bad header, size or CRC."""
    if patch[:4] != b"BPS1":
        raise ValueError("not a BPS1 patch")
    src_crc, tgt_crc, patch_crc = struct.unpack("<III", patch[-12:])
    if crc(patch[:-4]) != patch_crc:
        raise ValueError("patch CRC mismatch")
    if crc(src) != src_crc:
        raise ValueError("source CRC mismatch")
    src_size, pos = read_varint(patch, 4)
    tgt_size, pos = read_varint(patch, pos)
    meta_size, pos = read_varint(patch, pos)
    pos += meta_size
    if src_size != len(src):
        raise ValueError(f"source size {len(src)} != {src_size}")
    out = bytearray()
    src_rel = tgt_rel = 0
    while pos < len(patch) - 12:
        data, pos = read_varint(patch, pos)
        action, length = data & 3, (data >> 2) + 1
        if action == 0:      # SourceRead
            out += src[len(out):len(out) + length]
        elif action == 1:    # TargetRead
            out += patch[pos:pos + length]
            pos += length
        elif action == 2:    # SourceCopy
            rel, pos = read_varint(patch, pos)
            src_rel += signed(rel)
            out += src[src_rel:src_rel + length]
            src_rel += length
        else:                # TargetCopy (may overlap the bytes it produces)
            rel, pos = read_varint(patch, pos)
            tgt_rel += signed(rel)
            for _ in range(length):
                out.append(out[tgt_rel])
                tgt_rel += 1
    if len(out) != tgt_size:
        raise ValueError(f"target size {len(out)} != {tgt_size}")
    if crc(out) != tgt_crc:
        raise ValueError("target CRC mismatch")
    return bytes(out)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__.strip().splitlines()[-1])
    src, patch = (open(p, "rb").read() for p in sys.argv[1:3])
    out = apply_bps(src, patch)
    with open(sys.argv[3], "wb") as f:
        f.write(out)
    print(f"wrote {sys.argv[3]} ({len(out)} B)")


if __name__ == "__main__":
    main()
