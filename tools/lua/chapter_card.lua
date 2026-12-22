-- QA only: with tools/routes/chapter-card.txt, New Game shows the card of chapter CH (1-8).
local ch = tonumber(CH or "2")
local set_flag = tonumber(CHAPTER_FLAG or "0")
L.on_frame(function(n)
  if n == 1900 then
    memory.writebyte(0x0210f216, ch)
    memory.writebyte(0x0210f217, set_flag)
    L.log('set chapter byte ' .. ch .. ' flag ' .. set_flag)
  end
end)
