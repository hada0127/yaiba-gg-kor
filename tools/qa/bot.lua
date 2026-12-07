-- T13 route bot: assisted play from a debug-menu entry. Registered after run.lua so its setInput wins from BOT_FROM on.
-- env: BOT_FROM (frame), BOT_N0 (entry ROUND), BOT_POST (frames to keep running after the round index passes N0; default 400),
--  BOT_MAX (absolute frame limit), BOT_STOP_AT (stop when $C013 reaches this index + POST), CLEAR_AFTER (in-stage frames before the stage-clear flag
--  poke $C000 |= 0x10; 0 = never), INV=1 (invincibility pokes $CAA0/$CAA7/$CB77), RESCUE_Y (192, pit rescue), CAP_EV_START (renderer entry),
--  SHOTS_DIR (shots written there: txt_<id>_f<frame>.png after each text finishes, scr_f<frame>.png periodically), SCR_EVERY (script rounds, 20),
--  STG_EVERY (stage rounds, 240), BOT_NOATK=1 (never press buttons in stage = die test), BOT_HOLD (stage hold dir, default right).
local W, M, CPU = emu.memType.smsWorkRam, emu.memType.smsMemory, emu.cpuType.sms
local E = function(n, d) return tonumber(os.getenv(n) or d) end
local FROM, N0, POST, MAXF = E("BOT_FROM", "0"), E("BOT_N0", "0"), E("BOT_POST", "400"), E("BOT_MAX", "30000")
local STOPAT = E("BOT_STOP_AT", "-1")
local CLEAR = E("CLEAR_AFTER", "0")
local INV, NOATK = os.getenv("INV") == "1", os.getenv("BOT_NOATK") == "1"
local RY = E("RESCUE_Y", "192")
local EVA = E("CAP_EV_START", "0x6dda")
local SD = os.getenv("SHOTS_DIR")
local SCR, STG = E("SCR_EVERY", "20"), E("STG_EVERY", "240")
local HOLD = os.getenv("BOT_HOLD") or "right"
local lg = io.open(RUN.out .. "/bot.txt", "w")
local function log(s) lg:write(string.format("f=%d %s\n", RUN.frame, s)); lg:flush() end
local function rd(a) return emu.read(a - 0xC000, W) end
local function shot(name) if SD then local h = io.open(SD .. "/" .. name, "wb"); h:write(emu.takeScreenshot()); h:close() end end
-- events
local pend = {}
emu.addMemoryCallback(function()
  local id = emu.getState()["cpu.a"]; log(string.format("TEXT id=%02x", id)); pend.id = id
end, emu.callbackType.exec, EVA, EVA, CPU, M)
emu.addMemoryCallback(function()
  if emu.getState()["cpu.a"] == 0 then log("TEXTEND"); pend.at = RUN.frame + 3 end
end, emu.callbackType.exec, 0x6e06, 0x6e06, CPU, M)
emu.addMemoryCallback(function() log(string.format("SCRIPT %02x", emu.getState()["cpu.a"])) end, emu.callbackType.exec, 0x6866, 0x6866, CPU, M)
local lastr, lastt, lastc0, rfrm, instage, cleared = -1, -1, -1, 0, 0, false
local prog, stuck, mode, lsig = 0, 0, 0, ""
local passf = nil
emu.addEventCallback(function()
  local f = RUN.frame
  if f < FROM then return end
  local r, t, c0 = rd(0xC013), rd(0xC014), rd(0xC000)
  if r ~= lastr then log(string.format("ROUND %d type=%d id=%d", r, t, rd(0xC015))); lastr = r; rfrm = f; instage = 0; cleared = false; stuck = 0; mode = 0
    if r > N0 and not passf then passf = f end
    if STOPAT >= 0 and r >= STOPAT and not passf then passf = f end end
  if t ~= lastt then log(string.format("TYPE %d", t)); lastt = t end
  if c0 & 0x10 ~= lastc0 & 0x10 then log(string.format("C000 bit4=%d", (c0 >> 4) & 1)) end
  lastc0 = c0
  local st = rd(0xCB6F)
  if st ~= (pend.st or -1) then pend.st = st end
  if INV then emu.write(0x0AA0, 15, W); emu.write(0x0AA7, 15, W); emu.write(0x0B77, 6, W) end
  if t ~= 3 and r == lastr then
    instage = instage + 1
    local y = rd(0xCB6A)
    if y >= RY and y < 0xF0 and st ~= 0x0A then emu.write(0x0B6A, 160, W); log("rescue") end
    if CLEAR > 0 and not cleared and instage >= CLEAR then emu.write(0x0000, c0 | 0x10, W); cleared = true; log("CHEAT stage-clear flag") end
  end
  if pend.at and f >= pend.at then shot(string.format("txt_%02x_f%d.png", pend.id or 0, f)); pend.at = nil end
  local every = (t == 3) and SCR or STG
  if SD and every > 0 and f % every == 0 then shot(string.format("scr_f%d.png", f)) end
  if passf and f >= passf + POST then log("DONE"); lg:close(); emu.stop(0) end
  if f >= MAXF then log("MAXF"); lg:close(); emu.stop(2) end
end, emu.eventType.endFrame)
emu.addEventCallback(function()
  local f = RUN.frame
  if f < FROM then return end
  local t = rd(0xC014)
  local b = {}
  if t == 3 then
    if f % 12 < 3 then b.one = true end
  elseif t == 1 and os.getenv("SUB_MASH") ~= "0" then
    if f % 6 < 3 then b.one = true end   -- sub-game (type 1): mash button 1 at 6-frame period
  elseif not NOATK then
    -- progress signature (scroll + player x/y)
    local s = emu.getState()
    local sig = string.format("%d,%d,%d", s["vdp.horizontalScroll"], s["vdp.verticalScroll"], rd(0xCB6D))
    if sig ~= lsig then stuck = 0; lsig = sig else stuck = stuck + 1 end
    if stuck > 0 and stuck % 100 == 0 then mode = (mode + 1) % 6; log("stuck mode " .. mode) end
    b[HOLD] = true
    if f % 8 < 3 then b.one = true end
    if mode == 0 then if f % 56 < 14 then b.two = true end
    elseif mode == 1 then if f % 30 < 25 then b.two = true end
    elseif mode == 2 then b.up = true; if f % 40 < 10 then b.two = true end
    elseif mode == 3 then b.right = nil; b.left = true; if f % 50 < 12 then b.two = true end
    elseif mode == 4 then b.down = true; if f % 60 < 10 then b.two = true end
    else if f % 90 < 40 then b.two = true end end
  end
  local sf, st2 = tonumber(os.getenv("BOT_START_FROM") or "0"), tonumber(os.getenv("BOT_START_TO") or "-1")
  if f >= sf and f <= st2 and f % 20 < 3 then b[os.getenv("BOT_START_BTN") or "pause"] = true end
  emu.setInput(b, 0)
end, emu.eventType.inputPolled)
