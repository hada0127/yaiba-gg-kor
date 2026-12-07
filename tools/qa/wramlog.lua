-- QA follow-up: append 8KB work RAM every WL_EVERY frames in [WL_FROM,WL_TO] to wram.log (binary: u32 frame + 8192 B). Optional POKE like poke.lua.
local OUT = RUN.out
local W = emu.memType.smsWorkRam
local FROM, TO, EV = tonumber(os.getenv("WL_FROM") or "0"), tonumber(os.getenv("WL_TO") or "999999"), tonumber(os.getenv("WL_EVERY") or "4")
local h = assert(io.open(OUT .. "/wram.log", "wb"))
emu.addEventCallback(function()
  local f = RUN.frame
  if f >= FROM and f <= TO and (f - FROM) % EV == 0 then
    local t = { string.pack("<I4", f) }
    for i = 0, 0x1FFF do t[#t + 1] = string.char(emu.read(i, W)) end
    h:write(table.concat(t))
  end
end, emu.eventType.endFrame)
