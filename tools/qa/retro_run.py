#!/usr/bin/env python3
"""Minimal headless libretro runner (final QA, plan section 6 cross smoke): boots a ROM in a libretro core via ctypes,
replays a tools/emu/run.py style input script and saves PNG screenshots of chosen frames.

  retro_run.py ROM --frames N --out DIR [--input FILE] [--caps 1,2,...] [--core /usr/lib/libretro/genesis_plus_gx_libretro.so]
                   [--swap-buttons]

Input script lines: "<start_frame> <hold_frames> <buttons>" with up/down/left/right/one/two/start joined by '+'.
Game Gear button 1 / 2 map to libretro B / A (Genesis Plus GX 2-button pad order); --swap-buttons flips them.
Screenshots: DIR/cap<frame>.png (frame = number of retro_run calls so far, first call = frame 0, same counting as
Mesen's testrunner frame counter within a few frames). No video/audio device is opened.
"""
import argparse
import ctypes as C
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RETRO_ENV_GET_SYSTEM_DIR, RETRO_ENV_GET_SAVE_DIR, RETRO_ENV_SET_PIXEL_FORMAT = 9, 31, 10
RETRO_ENV_GET_VARIABLE_UPDATE = 17
JOY = {"one": 0, "two": 8, "up": 4, "down": 5, "left": 6, "right": 7, "start": 3}


class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class AvInfo(C.Structure):
    _fields_ = [("base_w", C.c_uint), ("base_h", C.c_uint), ("max_w", C.c_uint), ("max_h", C.c_uint), ("aspect", C.c_float),
                ("fps", C.c_double), ("rate", C.c_double)]


def parse_inputs(path, swap):
    items = []
    for line in Path(path).read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            s, h, b = line.split()
            names = b.split("+")
            if swap:
                names = [{"one": "two", "two": "one"}.get(n, n) for n in names]
            items.append((int(s), int(h), [JOY[n] for n in names]))
    return items


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--input")
    ap.add_argument("--caps", default="")
    ap.add_argument("--core", default="/usr/lib/libretro/genesis_plus_gx_libretro.so")
    ap.add_argument("--swap-buttons", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    saved = set()
    caps = {int(x) for x in a.caps.split(",") if x}
    presses = parse_inputs(a.input, a.swap_buttons) if a.input else []
    core = C.CDLL(a.core)
    state = {"frame": 0, "fmt": 0, "shot": None}

    ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
    VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
    AUD = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
    AUDB = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
    POLL = C.CFUNCTYPE(None)
    INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
    keep = []
    sysdir = str(out).encode()

    def env(cmd, data):
        cmd &= 0xFFFF
        if cmd in (RETRO_ENV_GET_SYSTEM_DIR, RETRO_ENV_GET_SAVE_DIR):
            keep.append(C.c_char_p(sysdir))
            C.cast(data, C.POINTER(C.c_char_p))[0] = keep[-1]
            return True
        if cmd == RETRO_ENV_SET_PIXEL_FORMAT:
            state["fmt"] = C.cast(data, C.POINTER(C.c_uint))[0]
            return True
        if cmd == RETRO_ENV_GET_VARIABLE_UPDATE:
            C.cast(data, C.POINTER(C.c_bool))[0] = False
            return True
        return False

    def video(data, w, h, pitch):
        if not data or state["frame"] not in caps:
            return
        raw = np.frombuffer(C.string_at(data, pitch * h), dtype=np.uint8).reshape(h, pitch)
        if state["fmt"] == 2:   # RGB565
            v = raw[:, :2 * w].copy().view("<u2")
            rgb = np.stack([(v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31], axis=2)
        else:                   # XRGB8888 (fmt 1); the libretro default 0RGB1555 (fmt 0) is not decoded
            v = raw[:, :4 * w].reshape(h, w, 4)
            rgb = v[:, :, [2, 1, 0]]
        state["shot"] = Image.fromarray(rgb.astype(np.uint8))

    def pressed(frame):
        return {b for s, h, bs in presses if s <= frame < s + h for b in bs}

    cur = {"keys": set()}
    cbs = (ENV(env), VID(video), AUDB(lambda l, r: None), AUD(lambda d, n: n), POLL(lambda: cur.update(keys=pressed(state["frame"]))),
           INP(lambda p, d, i, idx: int(p == 0 and d == 1 and idx in cur["keys"])))
    keep.append(cbs)
    core.retro_set_environment(cbs[0])
    core.retro_set_video_refresh(cbs[1])
    core.retro_set_audio_sample(cbs[2])
    core.retro_set_audio_sample_batch(cbs[3])
    core.retro_set_input_poll(cbs[4])
    core.retro_set_input_state(cbs[5])
    core.retro_init()
    rom = Path(a.rom).read_bytes()
    buf = C.create_string_buffer(rom, len(rom))
    info = GameInfo(a.rom.encode(), C.cast(buf, C.c_void_p), len(rom), None)
    if not core.retro_load_game(C.byref(info)):
        print("retro_load_game failed", file=sys.stderr)
        return 2
    av = AvInfo()
    core.retro_get_system_av_info(C.byref(av))
    print(f"core loaded: {av.base_w}x{av.base_h} fps {av.fps:.3f} pixel_format {state['fmt']}")
    for f in range(a.frames):
        state["frame"] = f
        core.retro_run()
        if f in caps and state["shot"] is not None:
            state["shot"].save(out / f"cap{f:05d}.png")
            saved.add(f)
            state["shot"] = None
    core.retro_unload_game()
    core.retro_deinit()
    print(f"done {a.frames} frames, {len(list(out.glob('cap*.png')))} screenshots in {out}")
    if saved != caps:
        print(f"missing screenshots for frames {sorted(caps - saved)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
