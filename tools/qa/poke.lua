-- cap.lua + RAM pokes (QA cheat, recorded as "cheat/debug route"): env POKE="addr=val:from:to;addr=val:from:to" (hex addr), written each endFrame.
dofile(os.getenv("QA_DIR") .. "/cap.lua")
local pokes = {}
for a, v, f, t in (os.getenv("POKE") or ""):gmatch("(%x+)=(%d+):(%d+):(%d+)") do
  pokes[#pokes + 1] = { tonumber(a, 16), tonumber(v), tonumber(f), tonumber(t) }
end
emu.addEventCallback(function()
  for _, p in ipairs(pokes) do
    if RUN.frame >= p[3] and RUN.frame <= p[4] then emu.write(p[1] >= 0xC000 and p[1] - 0xC000 or p[1], p[2], emu.memType.smsWorkRam) end
  end
end, emu.eventType.endFrame)
