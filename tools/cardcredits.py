"""Replace the two chapter credits on the grayscale mountain backdrop."""
from interface import bitmap, pack, paste, unpack
from fontrender import FALLBACK_FONT, recommended_size


def credits(files):
    data = files[975]
    assert len(data) == 0x1f94c
    # The 32-column map references tiles in reverse order, starting at
    # 0xe1a0 for (96,152). Keep all four rows of the original mountain art.
    grid = [[0]*160 for _ in range(32)]
    tiles = [(0xe1a0 - (y*32+x)*32, x*8, y*8)
             for y in range(4) for x in range(20)]
    for offset, x, y in tiles:
        paste(grid, x, y, unpack(data, offset, 8, 8))

    # Reconstruct the gray behind the white lettering from nearby pixels.
    # The upper credit ends sooner, leaving an untouched patch of sky.
    base = [row[:] for row in grid]
    for y, row in enumerate(grid):
        for x, v in enumerate(row):
            if v < 8 or (y < 16 and x >= 126):
                continue
            nearby = [p for line in base[max(0, y-3):y+4]
                      for p in line[max(0, x-4):x+5] if p < 8]
            row[x] = round(sum(nearby)/len(nearby)) if nearby else 6
    for top, label in [(0, "Script: Madoka Yamauchi"),
                       (16, "Goemon Production Committee")]:
        ink = bitmap(label, 160, 16, 15, 1, scale=1, font=FALLBACK_FONT,
                     size=recommended_size(FALLBACK_FONT))
        for y, row in enumerate(ink):
            for x, value in enumerate(row):
                if value:
                    grid[top+y][x] = value
    return {(975, offset): pack(grid, x, y) for offset, x, y in tiles}
