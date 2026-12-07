-- QA follow-up: per-frame record of sprites that reference tile numbers 0xC8..0xFF (VRAM 0x1900-0x1FFF region = dialogue glyph slots in the patch).
-- Output sprslot.txt lines: "f=<frame> slotH=<hash of VRAM 0x1900..0x1FFF> win=<0/1 dialogue renderer active> n=<visible sprites> hits=<i:x,y,tile,hash;...>"
-- hash = FNV of the 32 pattern bytes of that tile (8x16: both tiles hashed together). Run on original (CAP_EV_START=0x6de8) and patched, then compare with tools/qa/sprslot_cmp.py.
-- env SS_FROM first frame (default 0), CAP_EV_START renderer entry (0x6dda patched / 0x6de8 original).
local OUT = RUN.out
local V = emu.memType.smsVideoRam
local M = emu.memType.smsMemory
local f = io.open(OUT .. "/sprslot.txt", "w")
local FROM = tonumber(os.getenv("SS_FROM") or "0")
local EVA = tonumber(os.getenv("CAP_EV_START") or "0x6dda")
local active = 0
emu.addMemoryCallback(function() active = 1 end, emu.callbackType.exec, EVA, EVA, emu.cpuType.sms, M)
emu.addMemoryCallback(function() if emu.getState()["cpu.a"] == 0 then active = 0 end end, emu.callbackType.exec, 0x6e06, 0x6e06, emu.cpuType.sms, M)
local P = emu.memType.smsPaletteRam
local function fnv(base, len, mt)
  local h = 2166136261
  for i = 0, len - 1 do h = ((h ~ emu.read(base + i, mt or V)) * 16777619) & 0xFFFFFFFF end
  return h
end
-- dialogue window visible: name table rows 0-4, cols 11-24 contain a palette-1 tile (same test as tools/qa/sat.lua)
local function winvis(s)
  local nt = s["vdp.effectiveNametableAddress"] or s["vdp.nametableAddress"]
  for r = 0, 4 do for c = 11, 24 do
    local a = nt + 2 * (32 * r + c)
    local hi = emu.read(a + 1, V)
    local t = emu.read(a, V) + 256 * (hi & 1)
    if t >= 0xC8 and t <= 0xFF and (hi & 0x09) == 0x08 then return 1 end
  end end
  return 0
end
emu.addEventCallback(function()
  if RUN.frame < FROM then return end
  local s = emu.getState()
  local sat = s["vdp.spriteTableAddress"] & 0x3F00
  local large = s["vdp.useLargeSprites"]
  local base = (s["vdp.spritePatternSelector"] & 0x2000) ~= 0 and 256 or 0
  local hits, n = {}, 0
  for i = 0, 63 do
    local y = emu.read(sat + i, V)
    if y == 0xD0 then break end
    local visible = y < 0xC0 or y >= 0xF0
    if visible then n = n + 1 end
    local x = emu.read(sat + 0x80 + 2 * i, V)
    local t = emu.read(sat + 0x80 + 2 * i + 1, V)
    local lo, hi = base + t, base + t
    if large then lo, hi = base + (t & 0xFE), base + (t | 1) end
    if visible and hi >= 0xC8 and lo <= 0xFF then
      local h = fnv(lo * 32, (hi - lo + 1) * 32)
      hits[#hits + 1] = string.format("%d:%d,%d,%x,%08x", i, x, (y + 1) & 0xFF, t, h)
    end
  end
  f:write(string.format("f=%d slotH=%08x win=%d n=%d hits=%s crH=%08x wv=%d\n", RUN.frame, fnv(0x1900, 0x700), active, n, table.concat(hits, ";"), fnv(0x20, 0x20, P), winvis(s)))
end, emu.eventType.endFrame)
