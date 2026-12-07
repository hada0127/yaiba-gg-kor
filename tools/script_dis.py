#!/usr/bin/env python3
"""Disassemble the scene-script bytecode (bank 0x11) of Kenyuu Densetsu Yaiba (GG).

Interpreter: 0x69de reads opcode at ($C1DD) with bank 0x11 in slot 2 and jumps through
the table at 0x69ff. Script start table: bank 0x11 $A5AF (file 0x465af), 50 entries,
selected by 0x6866 (A = script number).

  script_dis.py <rom>            -> listing on stdout (one block per script, following
                                    jumps/calls inside bank 0x11)
"""
import sys

BANK = 0x11
TABLE = 0xA5AF
COUNT = 50

# opcode -> (name, argument byte count). Lengths read from the handlers at 0x6a45..0x6dd9.
OPS = {
    0x00: ("end", 0), 0x01: ("tilemap", 8), 0x02: ("obj_init", 5), 0x03: ("obj_move", 8),
    0x04: ("clear_byte", 2), 0x05: ("vram_fill", 6), 0x06: ("wait", 1), 0x07: ("sfx_de05", 1),
    0x08: ("music_de04", 1), 0x09: ("yield", 0), 0x0A: ("text", 2), 0x0B: ("jump", 2),
    0x0C: ("poke", 3), 0x0D: ("poke16", 4), 0x0E: ("scroll_set", 2), 0x0F: ("scroll_move", 3),
    0x10: ("pal_fx_4735", 1), 0x11: ("pal_fx_473e", 1), 0x12: ("lz_vram", 5), 0x13: ("palette", 4),
    0x14: ("portrait", 1), 0x15: ("pal_entry", 4), 0x16: ("pal_fx_4750", 1), 0x17: ("pal_fx_4759", 1),
    0x18: ("call", 2), 0x19: ("ret", 0), 0x1A: ("loop_set", 1), 0x1B: ("loop", 2),
    0x1C: ("music_delay", 3), 0x1D: ("pal_cycle", 5), 0x1E: ("portrait2", 1), 0x1F: ("pal_calc", 0),
    0x20: ("lz_ram", 6), 0x21: ("number", 4), 0x22: ("wait_button", 0),
}


def file_off(bank, addr):
    return bank * 0x4000 + (addr - 0x8000)


def w(b, i):
    return b[i] | b[i + 1] << 8


def describe(op, a):
    if op == 0x01:
        src, dst, cols, rows, flags, bank = w(a, 0), w(a, 2), a[4], a[5], a[6], a[7]
        return f"src={bank:02x}:{src:04x}(file {file_off(bank, src):05x}) vram={dst & 0x3fff:04x} {cols}x{rows} flags={flags:02x}"
    if op == 0x12:
        dst, src, bank = w(a, 0), w(a, 2), a[4]
        return f"src={bank:02x}:{src:04x}(file {file_off(bank, src):05x}) vram={dst & 0x3fff:04x}"
    if op == 0x20:
        arg, src, b1, bank = w(a, 0), w(a, 2), a[4], a[5]
        return f"src={bank:02x}:{src:04x}(file {file_off(bank, src):05x}) c1fd={arg:04x} c1e7={b1:02x} -> ram ca00"
    if op == 0x13:
        bank, which, src = a[0], a[1], w(a, 2)
        return f"src={bank:02x}:{src:04x}(file {file_off(bank, src):05x}) set={which}"
    if op == 0x0A:
        return f"speed={a[0]:02x} id={a[1]:02x}"
    if op in (0x0B, 0x18):
        return f"-> {w(a, 0):04x}"
    if op == 0x1B:
        return f"-> {w(a, 0):04x} (while counter)"
    if op == 0x05:
        return f"src={w(a, 0):04x} vram={w(a, 2) & 0x3fff:04x} bc={w(a, 4):04x}"
    return a.hex(" ")


def disasm(rom, start, seen):
    """Linear listing from start until end/jump/ret; returns (lines, branch targets)."""
    lines, targets, pc = [], [], start
    while pc not in seen:
        seen.add(pc)
        op = rom[file_off(BANK, pc)]
        if op not in OPS:
            lines.append(f"  {pc:04x}: ?? {op:02x}  (unknown opcode, stop)")
            break
        name, n = OPS[op]
        a = rom[file_off(BANK, pc) + 1: file_off(BANK, pc) + 1 + n]
        lines.append(f"  {pc:04x}: {name:<12} {describe(op, a)}")
        if op in (0x0B, 0x18, 0x1B):
            targets.append(w(a, 0))
        pc += 1 + n
        if op in (0x00, 0x0B, 0x19):
            break
    return lines, targets


def main():
    rom = open(sys.argv[1], "rb").read()
    seen = set()
    for i in range(COUNT):
        start = w(rom, file_off(BANK, TABLE) + 2 * i)
        print(f"script {i:02x} @ {start:04x}")
        if not start:
            print("  (null)")
            continue
        todo = [start]
        while todo:
            pc = todo.pop(0)
            if pc in seen:
                continue
            lines, targets = disasm(rom, pc, seen)
            if pc != start:
                print(f" sub/branch {pc:04x}:")
            print("\n".join(lines))
            todo += [t for t in targets if 0x8000 <= t < 0xC000]


if __name__ == "__main__":
    main()
