-- QA follow-up: savestate checkpoints for fast route exploration (createSavestate/loadSavestate need an exec-callback context).
-- env CK_SAVE="frame:path[;frame:path]" (RUN.frame, this process) writes state files; env CK_LOAD=path loads one at the first instruction.
local M, CPU = emu.memType.smsMemory, emu.cpuType.sms
local function once(fn)
  local ref
  ref = emu.addMemoryCallback(function() emu.removeMemoryCallback(ref, emu.callbackType.exec, 0, 0xFFFF, CPU, M); fn() end,
    emu.callbackType.exec, 0, 0xFFFF, CPU, M)
end
local load = os.getenv("CK_LOAD")
if load and load ~= "" then
  once(function() local h = assert(io.open(load, "rb")); local d = h:read("a"); h:close(); emu.loadSavestate(d) end)
end
local saves = {}
for f, p in (os.getenv("CK_SAVE") or ""):gmatch("(%d+):([^;]+)") do saves[tonumber(f)] = p end
emu.addEventCallback(function()
  local p = saves[RUN.frame]
  if p then once(function() local h = assert(io.open(p, "wb")); h:write(emu.createSavestate()); h:close() end) end
end, emu.eventType.endFrame)
-- env CK_RELOAD=<frame>: at that frame save and immediately reload the state (same alignment as replaying from a checkpoint file).
local rl = tonumber(os.getenv("CK_RELOAD") or "-1")
emu.addEventCallback(function()
  if RUN.frame == rl then once(function() emu.loadSavestate(emu.createSavestate()) end) end
end, emu.eventType.endFrame)
-- env CK_RELOAD_EVERY=N: save+reload every N frames counted from the process start (replays a beam-search chain exactly: search.lua reloads a state per segment).
local rev = tonumber(os.getenv("CK_RELOAD_EVERY") or "0")
if rev > 0 then
  emu.addEventCallback(function()
    if RUN.frame > 0 and RUN.frame % rev == 0 then once(function() emu.loadSavestate(emu.createSavestate()) end) end
  end, emu.eventType.endFrame)
end
