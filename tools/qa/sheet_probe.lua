-- Probe for tools/qa/sheet_check.py (runs inside tools/emu/run.py --probe).
-- Logs into RUN.out/events.txt:
--   script <frame> <n>                    scene script start (0x6866)
--   text <frame> <id> / end <frame>       dialogue renderer entry (0x6dda) and string end (0x6e06, A=0)
--   slot <frame> <vram addr>              body data write into slot tiles 0xC8-0xCB (patched ROM only)
--   present <frame> <name> 0|1            a watched word map appeared in / left the name table
--   load <frame> / staffram <frame>       sheet captures (files load_<frame>.bin / staffram_<frame>.bin)
-- Env: PROBE_WATCH = "name|addr|hex;..." (addr hex VRAM address, or * = anywhere in the name table;
--      entries with the same name must all match), PROBE_FROM = first frame to watch,
--      PROBE_BODY_OUT = hex address of the body's OUT (VDP data) instruction, PROBE_CAPS = frames.
-- Captures (screenshot .png + VRAM .vram): <name>_<frame> when a map appears and <name>_shot
-- PROBE_SHOT frames later (if it is still there); cap_<frame> at PROBE_CAPS.
local OUT = RUN.out
local M = emu.memType.smsMemory
local V = emu.memType.smsVideoRam
local FROM = tonumber(os.getenv("PROBE_FROM") or "0")
local BODY_OUT = tonumber(os.getenv("PROBE_BODY_OUT") or "0", 16)
local SHEET_VRAM, SHEET_SIZE = 0x12A0, 1760
local STAFF_VRAM = 0x1C00
local ev = io.open(OUT .. "/events.txt", "w")
local function log(fmt, ...) ev:write(string.format(fmt .. "\n", ...)); ev:flush() end

local function bytes(mt, base, n)
  local t = {}
  for i = 0, n - 1 do t[#t + 1] = string.char(emu.read(base + i, mt)) end
  return table.concat(t)
end
local function save(name, data) local f = assert(io.open(OUT .. "/" .. name, "wb")); f:write(data); f:close() end
local function on(pc, fn) emu.addMemoryCallback(fn, emu.callbackType.exec, pc, pc, emu.cpuType.sms, M) end

local watches, names = {}, {}
for name, addr, hex in (os.getenv("PROBE_WATCH") or ""):gmatch("([^|;]+)|([^|;]+)|([^|;]+)") do
  local data = {}
  for b in hex:gmatch("%x%x") do data[#data + 1] = tonumber(b, 16) end
  watches[#watches + 1] = { name = name, addr = addr ~= "*" and tonumber(addr, 16) or nil, data = data }
  if names[name] == nil then names[name] = false; names[#names + 1] = name end
end

local function match_at(nt, base, data)
  for i = 1, #data do
    if nt:byte(base + i) ~= data[i] then return false end
  end
  return true
end

local function present(nt, w)
  if w.addr then return match_at(nt, w.addr - 0x3800, w.data) end
  for base = 0, #nt - #w.data, 2 do
    if match_at(nt, base, w.data) then return true end
  end
  return false
end

on(0x6866, function() log("script %d %02x", RUN.frame, emu.getState()["cpu.a"]) end)
on(0x6dda, function() log("text %d %02x", RUN.frame, emu.getState()["cpu.a"]) end)
on(0x6e06, function() if emu.getState()["cpu.a"] == 0 then log("end %d", RUN.frame) end end)
if BODY_OUT > 0 then
  on(BODY_OUT, function()
    if emu.read(0xdcbe, M) ~= 0x1d then return end
    local a = emu.getState()["vdp.addressReg"] & 0x3fff
    if a >= 0x1900 and a < 0x1980 then log("slot %d %04x", RUN.frame, a) end
  end)
end
-- Font loader: the stream after the sheet (06:8ce1) starts -> tiles 0x95-0xCB were just loaded.
on(0x3a0f, function()
  local s = emu.getState()
  if emu.read(0xdcbe, M) == 0x06 and (s["cpu.h"] << 8 | s["cpu.l"]) == 0x8ce1 then
    save(string.format("load_%05d.bin", RUN.frame), bytes(V, SHEET_VRAM, SHEET_SIZE))
    log("load %d", RUN.frame)
  end
end)
-- Staff roll: lz_ram returned (0x6c71) after decoding the sheet into RAM 0xCA00 (VRAM target 0x5C00).
on(0x6c71, function()
  if (emu.read(0xc1fd, M) | emu.read(0xc1fe, M) << 8) == 0x5c00 then
    save(string.format("staffram_%05d.bin", RUN.frame), bytes(M, 0xca00, SHEET_SIZE))
    log("staffram %d", RUN.frame)
  end
end)

local SHOT = tonumber(os.getenv("PROBE_SHOT") or "60")
local shots = {}
local CAPS = {}
for f in (os.getenv("PROBE_CAPS") or ""):gmatch("%d+") do CAPS[tonumber(f)] = true end

local function capture(tag)
  save(tag .. ".png", emu.takeScreenshot())
  save(tag .. ".vram", bytes(V, 0, 0x4000))
end

emu.addEventCallback(function()
  local f = RUN.frame
  if CAPS[f] then capture(string.format("cap_%05d", f)) end
  if f < FROM or #names == 0 then return end
  local nt = bytes(V, 0x3800, 0x700)
  local now = {}
  for _, w in ipairs(watches) do
    if now[w.name] == nil then now[w.name] = true end
    now[w.name] = now[w.name] and present(nt, w)
  end
  for _, name in ipairs(names) do
    if shots[name] == f and now[name] then capture(name .. "_shot"); log("shot %d %s", f, name) end
    if now[name] ~= names[name] then
      names[name] = now[name]
      log("present %d %s %d", f, name, now[name] and 1 or 0)
      if now[name] then
        capture(string.format("%s_%05d", name, f))
        if shots[name] == nil then shots[name] = f + SHOT end
      end
    end
  end
end, emu.eventType.endFrame)
