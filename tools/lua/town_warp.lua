-- QA only. Override the destination before the opening map loads.
local id = tonumber(MAP)
L.on_frame(function(n)
  if n == tonumber(AT or 20) then
    memory.writebyte(0x0210f216, math.floor(id / 10000))
    memory.writebyte(0x0210f217, math.floor(id / 100) % 100)
    memory.writebyte(0x0210f218, id % 100)
    L.log("Destination " .. id)
  end
end)
