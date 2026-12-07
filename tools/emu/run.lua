-- In-emulator side of tools/emu/run.py (Mesen 2 --testrunner).
-- Reads its parameters from environment variables, runs FRAMES frames,
-- replays the input schedule, then writes screenshot / VRAM / name table /
-- probe report into OUT and stops Mesen with exit code 0.
local OUT = os.getenv("RUN_OUT")
local FRAMES = tonumber(os.getenv("RUN_FRAMES"))
local INPUTS = os.getenv("RUN_INPUTS") or ""   -- "start:hold:btn+btn;..."
local EXEC_ADDR = tonumber(os.getenv("RUN_EXEC_ADDR") or "56")  -- default $0038 (IRQ)

local schedule = {}
for start, hold, buttons in INPUTS:gmatch("(%d+):(%d+):([%w+]+)") do
  local pressed = {}
  for b in buttons:gmatch("[^+]+") do pressed[b] = true end
  schedule[#schedule + 1] = { first = tonumber(start), last = tonumber(start) + tonumber(hold) - 1, pressed = pressed }
end

local frame = 0
local exec_hits = 0
RUN = { frame = 0, out = OUT }  -- read by an optional --probe script

local function current_input()
  local input = {}
  for _, s in ipairs(schedule) do
    if frame >= s.first and frame <= s.last then
      for b in pairs(s.pressed) do input[b] = true end
    end
  end
  return input
end

local function write_file(name, data)
  local f = assert(io.open(OUT .. "/" .. name, "wb"))
  f:write(data)
  f:close()
end

local function read_bytes(memtype, base, size)
  local t = {}
  for i = 0, size - 1 do t[#t + 1] = string.char(emu.read(base + i, memtype)) end
  return table.concat(t)
end

local function capture()
  local mt = emu.memType.smsVideoRam
  local st = emu.getState()
  local nt = st["vdp.effectiveNametableAddress"] or st["vdp.nametableAddress"]
  write_file("screen.png", emu.takeScreenshot())
  write_file("vram.bin", read_bytes(mt, 0, 0x4000))
  write_file("nametable.bin", read_bytes(mt, nt, 32 * 28 * 2))
  write_file("cram.bin", read_bytes(emu.memType.smsPaletteRam, 0, 0x40))
  write_file("report.txt", table.concat({
    "frame=" .. frame,
    "cpu.cycleCount=" .. tostring(st["cpu.cycleCount"]),
    "masterClock=" .. tostring(st["masterClock"]),
    "vdp.scanline=" .. tostring(st["vdp.scanline"]),
    "vdp.cycle=" .. tostring(st["vdp.cycle"]),
    "vdp.nametable=" .. string.format("0x%04x", nt),
    "cpu.pc=" .. string.format("0x%04x", st["cpu.pc"]),
    string.format("exec_hits[0x%04x]=%d", EXEC_ADDR, exec_hits),
  }, "\n") .. "\n")
end

emu.addMemoryCallback(function() exec_hits = exec_hits + 1 end,
  emu.callbackType.exec, EXEC_ADDR, EXEC_ADDR, emu.cpuType.sms, emu.memType.smsMemory)

emu.addEventCallback(function() emu.setInput(current_input(), 0) end, emu.eventType.inputPolled)

emu.addEventCallback(function()
  if frame >= FRAMES then return end  -- emu.stop may land a frame late; capture once
  frame = frame + 1
  RUN.frame = frame
  if frame == FRAMES then
    capture()
    emu.stop(0)
  end
end, emu.eventType.endFrame)

local PROBE = os.getenv("RUN_PROBE") or ""
if PROBE ~= "" then dofile(PROBE) end
