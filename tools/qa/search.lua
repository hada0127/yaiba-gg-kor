-- QA follow-up: beam route search with savestates. Only invincibility pokes ($CAA0/$CAA7=15) are applied; inputs are found by search
-- (recorded as "cheat/debug route"). env: CK_LOAD=<state> start; SRCH_H segment frames; SRCH_STEPS; SRCH_BEAM width; SRCH_OUT route file (input lines relative to loaded state).
-- Dead = player state $CB6F==0x0A or Y $CB6A in 0xC8..0xEF.  Score = horizontal scroll progress*100 + vertical scroll progress*40 + grounded bonus.
local M, CPU, W = emu.memType.smsMemory, emu.cpuType.sms, emu.memType.smsWorkRam
local H = tonumber(os.getenv("SRCH_H") or "40")
local STEPS = tonumber(os.getenv("SRCH_STEPS") or "60")
local BEAM = tonumber(os.getenv("SRCH_BEAM") or "4")
local WP, WV = tonumber(os.getenv("SRCH_WP") or "100"), tonumber(os.getenv("SRCH_WV") or "40")
local OUTF = os.getenv("SRCH_OUT") or (RUN.out .. "/route.txt")
local logf = io.open(RUN.out .. "/search.log", "w")
local function once(fn)
  local ref
  ref = emu.addMemoryCallback(function() emu.removeMemoryCallback(ref, emu.callbackType.exec, 0, 0xFFFF, CPU, M); fn() end,
    emu.callbackType.exec, 0, 0xFFFF, CPU, M)
end
local cands = {}
local function add(name, base, ev) cands[#cands + 1] = { name = name, base = base, ev = ev or {} } end
add("R", { right = true })
for _, o in ipairs({ 0, 10, 20 }) do for _, h in ipairs({ 6, 16, 40 }) do
  add(string.format("R+J@%d/%d", o, h), { right = true }, { { o, h, { two = true } } })
end end
add("stand", {})
add("L", { left = true })
add("L+J", { left = true }, { { 0, 16, { two = true } } })
add("J", {}, { { 0, 16, { two = true } } })
add("D", { down = true })
add("U", { up = true })
local function rd(a) return emu.read(a - 0xC000, W) end
local function buttons_for(c, t)
  local b = {}
  for k in pairs(c.base) do b[k] = true end
  for _, e in ipairs(c.ev) do if t >= e[1] and t < e[1] + e[2] then for k in pairs(e[3]) do b[k] = true end end end
  return b
end
-- beam items: { state, path = {{ci,frames},...}, score }
local beam, step, qi, ci = {}, 0, 1, 0
local nextbeam = {}
local running, sf, prog, vprog, dead, lh, lv, ly = false, 0, 0, 0, false, nil, nil, nil
local function fin_route(path, name)
  local o = io.open(OUTF, "w"); local t0 = 1
  for _, p in ipairs(path) do
    local cc = cands[p[1]]
    for k in pairs(cc.base) do o:write(string.format("%d %d %s\n", t0, p[2], k)) end
    for _, e in ipairs(cc.ev) do if e[1] < p[2] then for k in pairs(e[3]) do o:write(string.format("%d %d %s\n", t0 + e[1], math.min(e[2], p[2] - e[1]), k)) end end end
    t0 = t0 + p[2]
  end
  o:close()
end
local function start_run()
  sf, prog, vprog, dead, lh, lv, ly = 0, 0, 0, false, nil, nil, nil
  emu.loadSavestate(beam[qi].state); running = true
end
emu.addEventCallback(function()
  if running then emu.setInput(buttons_for(cands[ci], sf), 0) end
end, emu.eventType.inputPolled)
local function advance()
  ci = ci + 1
  if ci > #cands then ci = 1; qi = qi + 1 end
  if qi > #beam then
    -- level done: pick top BEAM
    table.sort(nextbeam, function(a, b) return a.score > b.score end)
    local nb, seen = {}, {}
    for _, it in ipairs(nextbeam) do
      local key = string.format("%d/%d/%d", it.prog, it.vprog, it.y)
      if not seen[key] and #nb < BEAM then seen[key] = true; nb[#nb + 1] = it end
    end
    nextbeam = {}
    if #nb == 0 then logf:write("ALL DEAD at step " .. step .. "\n"); logf:close(); emu.stop(3); return end
    beam = nb; qi = 1; ci = 1; step = step + 1
    local b = beam[1]
    logf:write(string.format("== step %d best score=%d prog=%d v=%d y=%d st=%02x path=%s\n", step, b.score, b.prog, b.vprog, b.y, b.st, #b.path)); logf:flush()
    fin_route(b.path)
    local sh = io.open(RUN.out .. "/best.state", "wb"); sh:write(b.state); sh:close()
    if step >= STEPS then logf:write("DONE steps\n"); logf:close(); emu.stop(0); return end
  end
  start_run()
end
emu.addEventCallback(function()
  if not running then return end
  if os.getenv("SRCH_INV") ~= "0" then emu.write(0x0AA0, 15, W); emu.write(0x0AA7, 15, W); emu.write(0x0B77, 6, W) end
  local s = emu.getState()
  local hs, vs = s["vdp.horizontalScroll"], s["vdp.verticalScroll"]
  local y0 = rd(0xCB6A)
  if lh then
    local d = (lh - hs) % 256; if d < 8 then prog = prog + d end
    local dv = (vs - lv) % 224; if dv > 112 then dv = dv - 224 end
    vprog = vprog - dv + (ly - y0)   -- up gain = camera moving up + sprite Y decreasing
  end
  lh, lv, ly = hs, vs, y0
  local y, st = y0, rd(0xCB6F)
  if st == 0x0A or (y >= 0xC8 and y < 0xF0) then dead = true end
  sf = sf + 1
  if sf >= H or dead then
    running = false
    once(function()
      local it = beam[qi]
      local gr = (st ~= 4 and st ~= 0x0A) and 1500 or 0
      local sc = it.prog + prog
      local item = { prog = it.prog + prog, vprog = it.vprog + vprog, y = y, st = st, frames = sf }
      item.score = (item.prog * WP + item.vprog * WV + gr) - (dead and 1e7 or 0)
      if not dead then
        item.state = emu.createSavestate()
        item.path = {}
        for i, p in ipairs(it.path) do item.path[i] = p end
        item.path[#item.path + 1] = { ci, sf }
        nextbeam[#nextbeam + 1] = item
      end
      advance()
    end)
  end
end, emu.eventType.endFrame)
once(function()
  local ld = os.getenv("CK_LOAD")
  local data
  if ld and ld ~= "" then local h = assert(io.open(ld, "rb")); data = h:read("a"); h:close(); emu.loadSavestate(data)
  else data = emu.createSavestate() end
  beam = { { state = data, path = {}, prog = 0, vprog = 0, score = 0 } }
  qi, ci, step = 1, 1, 1
  sf, prog, vprog, dead, lh, lv, ly = 0, 0, 0, false, nil, nil, nil
  running = true
end)
