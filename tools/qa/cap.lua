-- T8 capture probe for tools/emu/run.py --probe.
-- env CAP_FRAMES="f1,f2,..." : at each endFrame save cap<f>_{screen.png,vram.bin,cram.bin,nt.bin,state.txt}
-- env CAP_PSG=1               : per-frame PSG registers -> psg.txt
-- env CAP_EVENTS=1            : renderer entry (0x6dda, A=id) / end (0x6e06,A=0) -> events.txt
local OUT = RUN.out
local M = emu.memType.smsMemory
local CAPS = {}
for f in (os.getenv("CAP_FRAMES") or ""):gmatch("%d+") do CAPS[tonumber(f)] = true end
local EVERY, FROM, TO = tonumber(os.getenv("CAP_EVERY") or "0"), tonumber(os.getenv("CAP_FROM") or "0"), tonumber(os.getenv("CAP_TO") or "999999")
local LITE = os.getenv("CAP_LITE") == "1"   -- screenshot only
local PSG_ON, EV_ON = os.getenv("CAP_PSG") == "1", os.getenv("CAP_EVENTS") == "1"
local psgf = PSG_ON and io.open(OUT .. "/psg.txt", "w")
local evf = EV_ON and io.open(OUT .. "/events.txt", "w")
local EVA = tonumber(os.getenv("CAP_EV_START") or "0x6dda")   -- text renderer entry: 0x6dda patched, 0x6de8 original
local PSG = { "psg.tone[0].reloadValue", "psg.tone[0].volume", "psg.tone[1].reloadValue", "psg.tone[1].volume",
  "psg.tone[2].reloadValue", "psg.tone[2].volume", "psg.noise.control", "psg.noise.volume", "psg.gameGearPanningReg" }
local function rd(mt, base, size)
  local t = {}
  for i = 0, size - 1 do t[#t + 1] = string.char(emu.read(base + i, mt)) end
  return table.concat(t)
end
local function put(name, data) local h = assert(io.open(OUT .. "/" .. name, "wb")); h:write(data); h:close() end
if EV_ON then
  emu.addMemoryCallback(function() evf:write(string.format("f=%d text id=%02x\n", RUN.frame, emu.getState()["cpu.a"])); evf:flush() end,
    emu.callbackType.exec, EVA, EVA, emu.cpuType.sms, M)
  emu.addMemoryCallback(function() if emu.getState()["cpu.a"] == 0 then evf:write(string.format("f=%d text end\n", RUN.frame)); evf:flush() end end,
    emu.callbackType.exec, 0x6e06, 0x6e06, emu.cpuType.sms, M)
end
emu.addEventCallback(function()
  local f = RUN.frame
  local s = emu.getState()
  if PSG_ON then
    local p = {}
    for _, k in ipairs(PSG) do p[#p + 1] = tostring(s[k]) end
    psgf:write(string.format("f=%d %s\n", f, table.concat(p, ","))); 
  end
  if EVERY > 0 and f >= FROM and f <= TO and (f - FROM) % EVERY == 0 then CAPS[f] = true end
  if CAPS[f] and LITE then put(string.format("cap%05d_screen.png", f), emu.takeScreenshot())
  elseif CAPS[f] then
    local p = string.format("cap%05d_", f)
    local nt = s["vdp.effectiveNametableAddress"] or s["vdp.nametableAddress"]
    put(p .. "screen.png", emu.takeScreenshot())
    put(p .. "vram.bin", rd(emu.memType.smsVideoRam, 0, 0x4000))
    put(p .. "cram.bin", rd(emu.memType.smsPaletteRam, 0, 0x40))
    put(p .. "nt.bin", rd(emu.memType.smsVideoRam, nt, 32 * 28 * 2))
    put(p .. "wram.bin", rd(emu.memType.smsWorkRam, 0, 0x2000))
    -- scroll = the latched values the frame was drawn with (read by tools/qa/gfxcheck.py)
    put(p .. "state.txt", string.format("frame=%d nt=%d sat=%d spsel=%d large=%s dbl=%s hscroll=%d vscroll=%d hlock=%s vlock=%s shiftleft=%s lineirq=%s\n",
      f, nt, s["vdp.spriteTableAddress"], s["vdp.spritePatternSelector"], tostring(s["vdp.useLargeSprites"]),
      tostring(s["vdp.enableDoubleSpriteSize"]), s["vdp.horizontalScrollLatch"], s["vdp.verticalScrollLatch"],
      tostring(s["vdp.horizontalScrollLock"]), tostring(s["vdp.verticalScrollLock"]), tostring(s["vdp.shiftSpritesLeft"]),
      tostring(s["vdp.enableScanlineIrq"])))
  end
end, emu.eventType.endFrame)
