-- G1 note check (T8): every frame, if the dialogue window shows a slot tile (name table rows 0-4, cols 11-24 contain tile 0xC8..0xFF),
-- list sprites whose pattern tile (SAT tile, +256 when sprite pattern base is 0x2000, +1 for the 2nd half of 8x16) is in 0xC8..0xFF.
-- Output sat.txt: summary line per run + one line per conflict frame. env SAT_FROM = first frame to look at.
local OUT = RUN.out
local V = emu.memType.smsVideoRam
local f = io.open(OUT .. "/sat.txt", "w")
local selvals, larges = {}, {}
local win, conflict, anyslot, sprites_total, frames_seen = 0, 0, 0, 0, 0
local first_win, last_win
emu.addEventCallback(function()
  local s = emu.getState()
  local nt = s["vdp.effectiveNametableAddress"] or s["vdp.nametableAddress"]
  local shows = false
  for r = 0, 4 do for c = 11, 24 do
    local a = nt + 2 * (32 * r + c)
    local hi = emu.read(a + 1, V)
    local t = emu.read(a, V) + 256 * (hi & 1)
    if t >= 0xC8 and t <= 0xFF and (hi & 0x09) == 0x08 then shows = true end   -- slot tile with palette-1 attribute (dialogue window word)
  end end
  local sat = s["vdp.spriteTableAddress"] & 0x3F00   -- Mesen reports 0x3F80 for reg5=0xFF; the SAT (Y table) starts at 0x3F00
  local large = s["vdp.useLargeSprites"]
  local base = (s["vdp.spritePatternSelector"] & 0x2000) ~= 0 and 256 or 0
  local hits, n = {}, 0
  if shows then selvals[s["vdp.spritePatternSelector"]] = true; larges[tostring(large)] = true end
  for i = 0, 63 do
    local y = emu.read(sat + i, V)
    if y == 0xD0 then break end                       -- 192-line mode terminator
    local visible = y < 0xC0 or y >= 0xF0              -- 0xC0..0xEF = below the 192-line screen (the game parks sprites at 0xE0)
    if visible then n = n + 1 end
    local t = emu.read(sat + 0x80 + 2 * i + 1, V)
    local tl = { base + t }
    if large then tl = { base + (t & 0xFE), base + (t | 1) } end
    for _, x in ipairs(tl) do if visible and x >= 0xC8 and x <= 0xFF then hits[#hits + 1] = string.format("spr%d:tile%x", i, x) end end
  end
  if shows then
    win = win + 1; sprites_total = sprites_total + n
    first_win = first_win or RUN.frame; last_win = RUN.frame
    if #hits > 0 then conflict = conflict + 1; f:write(string.format("f=%d window-shows-slot sprites-on-slot: %s\n", RUN.frame, table.concat(hits, " "))) end
  elseif #hits > 0 then anyslot = anyslot + 1 end
  frames_seen = RUN.frame
end, emu.eventType.endFrame)
emu.addEventCallback(function() end, emu.eventType.endFrame)
-- summary written at stop via a final callback on the last frame
local FRAMES = tonumber(os.getenv("RUN_FRAMES"))
emu.addEventCallback(function()
  if RUN.frame == FRAMES - 1 then
    local sv, lv = {}, {}
    for k in pairs(selvals) do sv[#sv + 1] = string.format("%x", k) end
    for k in pairs(larges) do lv[#lv + 1] = k end
    f:write(string.format("SUMMARY patsel=%s large=%s window_frames=%d first=%s last=%s sprites_in_window_frames=%d conflict_frames=%d slot_sprites_outside_window=%d\n",
      table.concat(sv, "/"), table.concat(lv, "/"), win, tostring(first_win), tostring(last_win), sprites_total, conflict, anyslot)); f:close()
  end
end, emu.eventType.endFrame)
