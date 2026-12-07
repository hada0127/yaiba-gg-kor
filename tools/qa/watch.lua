-- watch.lua: log reads/writes of WRAM addresses. env WATCH="c006,c007" ; logs f, pc, rw, value to watch.txt (first WATCH_MAX lines)
local M, CPU = emu.memType.smsMemory, emu.cpuType.sms
local lg = io.open(RUN.out .. "/watch.txt", "w")
local n, MAX = 0, tonumber(os.getenv("WATCH_MAX") or "4000")
local dedupe = {}
for a in (os.getenv("WATCH") or ""):gmatch("%x+") do
  local addr = tonumber(a, 16)
  local function cb(kind) return function(v)
    if n >= MAX then return end
    local pc = emu.getState()["cpu.pc"]
    local key = kind .. addr .. pc .. v
    if kind == "R" and dedupe[key] then return end
    dedupe[key] = true; n = n + 1
    lg:write(string.format("f=%d %s %04x pc=%04x v=%02x\n", RUN.frame, kind, addr, pc, v or -1)); lg:flush()
  end end
  emu.addMemoryCallback(cb("W"), emu.callbackType.write, addr, addr, CPU, M)
  emu.addMemoryCallback(cb("R"), emu.callbackType.read, addr, addr, CPU, M)
end
