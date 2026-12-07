-- track.lua: per-frame change log of WRAM bytes. env TRACK="c000,c001,c013" (hex addrs) -> track.txt "f=N addr old->new". Include with dofile from other probes.
local W = emu.memType.smsWorkRam
local addrs, last = {}, {}
for a in (os.getenv("TRACK") or "c000,c001,c013,c014,c015"):gmatch("%x+") do addrs[#addrs + 1] = tonumber(a, 16) end
local lg = io.open(RUN.out .. "/track.txt", "w")
emu.addEventCallback(function()
  for _, a in ipairs(addrs) do
    local v = emu.read(a - 0xC000, W)
    if last[a] ~= v then lg:write(string.format("f=%d %04x %s->%02x\n", RUN.frame, a, last[a] and string.format("%02x", last[a]) or "--", v)); lg:flush(); last[a] = v end
  end
end, emu.eventType.endFrame)
