-- T13 ROUND 35 (dragon-sword sub-game) aligned test. The sub-game uses Z80 `LD A,R` as its RNG (sites 0x6444/645e/6543/656b/660d/6627/6706/6737) and the text renderer
-- (different instruction count in the patched ROM) advances R. FORCE_R=1 replaces R before each such LD with a counter-derived value (same sequence in both ROMs).
-- Alignment event T0 = first `LD A,R` (0x656b, sub-game init). Input after T0 = button 1 pressed SUB_DOWN frames every SUB_P frames starting SUB_PHASE; before T0 button 1 every 12f (text advance).
-- Logs TEXT ids, SCRIPT ids, ROUND changes, per-frame $C1E2 (sub-game state) changes with frame offsets from T0 to sub.txt. env BOT_FROM, BOT_MAX, CAP_EV_START.
local W, M, CPU = emu.memType.smsWorkRam, emu.memType.smsMemory, emu.cpuType.sms
local E = function(n, d) return tonumber(os.getenv(n) or d) end
local FROM, MAXF, P, DN, PH = E("BOT_FROM", "0"), E("BOT_MAX", "9000"), E("SUB_P", "6"), E("SUB_DOWN", "3"), E("SUB_PHASE", "0")
local EVA, FORCE = E("CAP_EV_START", "0x6dda"), os.getenv("FORCE_R") == "1"
local lg = io.open(RUN.out .. "/sub.txt", "w")
local T0
local function rd(a) return emu.read(a - 0xC000, W) end
local function log(s) lg:write(string.format("f=%d t=%s %s\n", RUN.frame, T0 and tostring(RUN.frame - T0) or "-", s)); lg:flush() end
local n = 0
for _, a in ipairs({0x6444,0x645e,0x6543,0x656b,0x660d,0x6627,0x6706,0x6737}) do
  emu.addMemoryCallback(function() local okk, ee = pcall(function()
    if not T0 then T0 = RUN.frame; log("ALIGN") end
    log(string.format("RNG site %04x r=%s", a, tostring(emu.getState()["cpu.r"])))
    if FORCE then local s = emu.getState(); s["cpu.r"] = (n * 37 + 5) & 0x7f; n = n + 1; local ok, err = pcall(emu.setState, s); if not ok then log("setState err " .. tostring(err)) end end
  end); if not okk then lg:write("ERR " .. tostring(ee) .. "\n"); lg:flush() end end, emu.callbackType.exec, a, a, CPU, M)
end
emu.addMemoryCallback(function() log(string.format("TEXT id=%02x", emu.getState()["cpu.a"])) end, emu.callbackType.exec, EVA, EVA, CPU, M)
emu.addMemoryCallback(function() log(string.format("SCRIPT %02x", emu.getState()["cpu.a"])) end, emu.callbackType.exec, 0x6866, 0x6866, CPU, M)
local lr, l2, lh = -1, -1, -1
local REACT, DELAY = os.getenv('SUB_MODE') == 'react', E('SUB_DELAY', '0')
local win_at = nil
emu.addEventCallback(function()
  local r = rd(0xC013); if r ~= lr then log("ROUND " .. r); lr = r end
  local s2 = rd(0xC1E2); if s2 ~= l2 then log(string.format("C1E2 %d->%d", l2, s2)); l2 = s2; if s2 == 2 then win_at = RUN.frame + DELAY end end
  local hp = rd(0xCB77); if hp ~= lh then log("HP " .. hp); lh = hp end
  if RUN.frame >= MAXF then log("MAXF"); emu.stop(0) end
end, emu.eventType.endFrame)
emu.addEventCallback(function()
  local f = RUN.frame
  if f < FROM then return end
  local b = {}
  if not T0 then if f % 12 < 3 then b.one = true end
  elseif REACT then
    if rd(0xC1E2) == 0 and f % 12 < 3 then b.one = true end
    if win_at and f >= win_at and f < win_at + 3 then b.one = true end
  else local o = f - T0 - PH; if o >= 0 and o % P < DN then b.one = true end end
  emu.setInput(b, 0)
end, emu.eventType.inputPolled)
