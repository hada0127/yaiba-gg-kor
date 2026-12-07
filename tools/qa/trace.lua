-- QA follow-up: per-frame trace (frame hscroll vscroll Y X state) of the player to trace.txt; INV=1 pokes invincibility; CK_LOAD loads a state first.
dofile(os.getenv("QA_DIR") .. "/ckpt.lua")
local W = emu.memType.smsWorkRam
local f = io.open(RUN.out .. "/trace.txt", "w")
emu.addEventCallback(function()
  local s = emu.getState()
  if os.getenv("INV") == "1" then emu.write(0x0AA0, 15, W); emu.write(0x0AA7, 15, W); emu.write(0x0B77, 6, W) end
  f:write(string.format("%d h=%d v=%d y=%d x=%d st=%02x\n", RUN.frame, s["vdp.horizontalScroll"], s["vdp.verticalScroll"], emu.read(0x0B6A, W), emu.read(0x0B6D, W), emu.read(0x0B6F, W))); f:flush()
end, emu.eventType.endFrame)
