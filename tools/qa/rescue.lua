-- QA follow-up (cheat/debug route "pit rescue"): cap.lua + invincibility + when the player falls to Y >= RESCUE_Y ($CB6A, below any floor) lift Y to RESCUE_TO.
-- The game's own physics/scroll/stage logic run otherwise. env RESCUE_Y (192), RESCUE_TO (160), INV=1, RESCUE_FROM/RESCUE_TO_F frame window (all by default), WL_* wram log, CK_SAVE/CK_LOAD.
dofile(os.getenv("QA_DIR") .. "/cap.lua")
dofile(os.getenv("QA_DIR") .. "/ckpt.lua")
local W = emu.memType.smsWorkRam
local RY, RT = tonumber(os.getenv("RESCUE_Y") or "192"), tonumber(os.getenv("RESCUE_TO") or "160")
local F0, F1 = tonumber(os.getenv("RESCUE_FROM") or "0"), tonumber(os.getenv("RESCUE_TO_F") or "99999999")
local INV = os.getenv("INV") == "1"
local INVTO = tonumber(os.getenv("INV_TO") or "99999999")
local lg = io.open(RUN.out .. "/rescue.txt", "w")
local n = 0
local lastst = -1
emu.addEventCallback(function()
  local f = RUN.frame
  if INV and f >= F0 and f <= INVTO then emu.write(0x0AA0, 15, W); emu.write(0x0AA7, 15, W); emu.write(0x0B77, 6, W) end
  local st0 = emu.read(0x0B6F, W)
  if st0 ~= lastst and (st0 == 0x0A or lastst == 0x0A) then lg:write(string.format("f=%d state %02x->%02x y=%d h=%d\n", f, lastst, st0, emu.read(0x0B6A, W), emu.getState()["vdp.horizontalScroll"])); lg:flush() end
  lastst = st0
  if f >= F0 and f <= F1 then
    local y = emu.read(0x0B6A, W)
    if y >= RY and y < 0xF0 and emu.read(0x0B6F, W) ~= 0x0A then
      emu.write(0x0B6A, RT, W); n = n + 1; lg:write(string.format("f=%d rescue y=%d->%d\n", f, y, RT)); lg:flush()
    end
  end
end, emu.eventType.endFrame)
if os.getenv("WL_EVERY") then dofile(os.getenv("QA_DIR") .. "/wramlog.lua") end
