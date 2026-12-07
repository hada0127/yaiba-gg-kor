-- In-emulator side of tools/qa/dump_all_strings.py (run through tools/emu/run.py --probe).
-- At the first dialogue renderer entry (0x6dda) a savestate is taken. For every string id 0..COUNT-1:
-- load that state, set A = id (string id injection), let the renderer draw the string, and HOLD frames
-- after its end (0x6e06 with A = 0) save cap_<id>.png / cap_<id>.vram / one line in dump.txt.
local OUT = RUN.out
local M = emu.memType.smsMemory
local COUNT = tonumber(os.getenv("DUMP_COUNT") or "225")
local HOLD = 2
local GIVE_UP = 3000         -- frames without a string end -> recorded as "timeout"
local state, cur, started, done_at = nil, 0, 0, nil
local reload = false
local log = io.open(OUT .. "/dump.txt", "w")

local function set_a(v)
  local s = emu.getState()
  s["cpu.a"] = v
  emu.setState(s)
end

local function read_bytes(memtype, base, size)
  local t = {}
  for i = 0, size - 1 do t[#t + 1] = string.char(emu.read(base + i, memtype)) end
  return table.concat(t)
end

local function put(name, data)
  local f = assert(io.open(OUT .. "/" .. name, "wb"))
  f:write(data)
  f:close()
end

emu.addMemoryCallback(function()
  if state == nil then
    state = emu.createSavestate()
    started = RUN.frame
  end
  set_a(cur)
end, emu.callbackType.exec, 0x6dda, 0x6dda, emu.cpuType.sms, M)

emu.addMemoryCallback(function()
  if state ~= nil and done_at == nil and emu.getState()["cpu.a"] == 0 then done_at = RUN.frame + HOLD end
end, emu.callbackType.exec, 0x6e06, 0x6e06, emu.cpuType.sms, M)

emu.addMemoryCallback(function()
  if not reload then return end
  reload = false
  cur = cur + 1
  emu.loadSavestate(state)
  set_a(cur)
  started, done_at = RUN.frame, nil
end, emu.callbackType.exec, 0x0038, 0x0038, emu.cpuType.sms, M)

emu.addEventCallback(function()
  if state == nil or reload then return end
  local f = RUN.frame
  local timeout = f - started > GIVE_UP
  if f ~= done_at and not timeout then return end
  put(string.format("cap_%03d.png", cur), emu.takeScreenshot())
  put(string.format("cap_%03d.vram", cur), read_bytes(emu.memType.smsVideoRam, 0, 0x4000))
  log:write(string.format("id=%d frames=%d speed=%02x result=%s\n", cur, f - started,
    emu.read(0xc1df, M), timeout and "timeout" or "end"))
  log:flush()
  if cur + 1 >= COUNT then emu.stop(0) else reload = true end
end, emu.eventType.endFrame)
