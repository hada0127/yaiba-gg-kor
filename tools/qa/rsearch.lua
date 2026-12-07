-- QA follow-up: random input search from a savestate (does ANY input sequence get past a spot alive?). env CK_LOAD, RS_N sequences, RS_F frames each, RS_SEED, RS_OUT.
-- Dead = $CB6F==0x0A or Y $CB6A in 0xC8..0xEF. Alive-and-far sequences are written to RS_OUT (input lines relative to the loaded state).
local M, CPU, W = emu.memType.smsMemory, emu.cpuType.sms, emu.memType.smsWorkRam
local N, F = tonumber(os.getenv("RS_N") or "500"), tonumber(os.getenv("RS_F") or "150")
math.randomseed(tonumber(os.getenv("RS_SEED") or "1"))
local logf = io.open(RUN.out .. "/rs.log", "w")
local function once(fn)
  local ref
  ref = emu.addMemoryCallback(function() emu.removeMemoryCallback(ref, emu.callbackType.exec, 0, 0xFFFF, CPU, M); fn() end,
    emu.callbackType.exec, 0, 0xFFFF, CPU, M)
end
local function rd(a) return emu.read(a - 0xC000, W) end
local base, n, seq, sf, running, dead, prog, lh = nil, 0, nil, 0, false, false, 0, nil
local best = -1
local keys = { "right", "left", "up", "down", "one", "two" }
local function gen()
  local s = {}
  local cur = {}
  for t = 0, F - 1 do
    if t % 6 == 0 then
      cur = { right = math.random() < 0.8, left = math.random() < 0.1, up = math.random() < 0.1, down = math.random() < 0.1, one = math.random() < 0.3, two = math.random() < 0.4 }
    end
    s[t] = cur
  end
  return s
end
local function launch()
  n = n + 1
  if n > N then logf:write("DONE best=" .. best .. "\n"); logf:close(); emu.stop(0); return end
  seq = gen(); sf, dead, prog, lh = 0, false, 0, nil
  emu.loadSavestate(base); running = true
end
emu.addEventCallback(function() if running then emu.setInput(seq[sf] or {}, 0) end end, emu.eventType.inputPolled)
emu.addEventCallback(function()
  if not running then return end
  emu.write(0x0AA0, 15, W); emu.write(0x0AA7, 15, W); emu.write(0x0B77, 6, W)
  local hs = emu.getState()["vdp.horizontalScroll"]
  if lh then local d = (lh - hs) % 256; if d < 8 then prog = prog + d end end
  lh = hs
  local y, st = rd(0xCB6A), rd(0xCB6F)
  if st == 0x0A or (y >= 0xC8 and y < 0xF0) then dead = true end
  sf = sf + 1
  if dead or sf >= F then
    running = false
    if not dead and prog > best then
      best = prog
      logf:write(string.format("n=%d alive prog=%d y=%d st=%02x\n", n, prog, y, st)); logf:flush()
      local o = io.open(RUN.out .. "/best.txt", "w")
      for t = 0, F - 1 do for _, k in ipairs(keys) do if seq[t][k] then o:write(string.format("%d 1 %s\n", t + 1, k)) end end end
      o:close()
    end
    once(launch)
  end
end, emu.eventType.endFrame)
once(function()
  local h = assert(io.open(os.getenv("CK_LOAD"), "rb")); base = h:read("a"); h:close()
  emu.loadSavestate(base); n = 0; launch()
end)
