-- QA follow-up (cheat/debug route): cap.lua + invincibility pokes + player-Y floor clamp.
-- env FLOOR_Y (decimal, default 148 = 0x94 ground sprite-Y), FLOOR_FROM/FLOOR_TO frame window (clamp only inside it), INV=1 invincibility ($CAA0/$CAA7=15).
-- Player object (ROUND 1): $CB6A = Y, $CB6D = X (SMS coords, GG window offset 48/24).
dofile(os.getenv("QA_DIR") .. "/cap.lua")
local W = emu.memType.smsWorkRam
local FY = tonumber(os.getenv("FLOOR_Y") or "148")
local FF, FT = tonumber(os.getenv("FLOOR_FROM") or "0"), tonumber(os.getenv("FLOOR_TO") or "0")
local WIN = {}
for a, b in (os.getenv("FLOOR_WINDOWS") or ""):gmatch("(%d+)-(%d+)") do WIN[#WIN + 1] = { tonumber(a), tonumber(b) } end
local function in_win(f)
  if #WIN == 0 then return f >= FF and f <= FT end
  for _, w in ipairs(WIN) do if f >= w[1] and f <= w[2] then return true end end
  return false
end
local INV = os.getenv("INV") == "1"
local log = io.open(RUN.out .. "/floor.txt", "w")
local clamped = 0
emu.addEventCallback(function()
  local f = RUN.frame
  if INV and f >= FF then emu.write(0x0AA0, 15, W); emu.write(0x0AA7, 15, W); emu.write(0x0B77, 6, W) end
  if in_win(f) then
    local y = emu.read(0x0B6A, W)
    if y > FY and y < 0xF0 then emu.write(0x0B6A, FY, W); emu.write(0x0B69, 0, W); clamped = clamped + 1; log:write(string.format("f=%d clamp y=%d\n", f, y)); log:flush() end
  end
end, emu.eventType.endFrame)
if os.getenv("WL_EVERY") then dofile(os.getenv("QA_DIR") .. "/wramlog.lua") end
dofile(os.getenv("QA_DIR") .. "/ckpt.lua")
