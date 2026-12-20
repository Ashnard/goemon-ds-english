"""English chapter card OBJ tiles in env_eyecatch.dat."""
import cardlabels
import cardlayout
from interface import bitmap, pack, paste, overridden_sections
from cardcredits import credits
from fontrender import DEFAULT_FONT, recommended_size


def writes(files):
    if "chapters" in overridden_sections():
        return {}
    assert len(files[975]) == 0x1f94c
    out = credits(files)

    def emit(offset, grid):
        out[975, offset] = b"".join(pack(grid, x, y)
            for y in range(0, len(grid), 8) for x in range(0, len(grid), 8))

    # Ordinal chapter labels (1st Chapter ... 7th Chapter, Final Chapter):
    # unique prefix sprites in the left 64px window and a shared Chapter
    # suffix in the right window, all at one consistent fitted font size.
    for i, grid in enumerate(cardlabels.sprites()):
        emit(0x120e0 + i*2048, [list(row) for row in grid])

    # The game spaces 32px sprites 25px apart. Keep the 7px overlap clear.
    # Cells are assigned sequentially to match the row pointers compiled
    # into the ARM9 title-row table by cardlayout.py.
    cells = [[[0]*32 for _ in range(32)] for _ in range(64)]
    for first, count, label in cardlayout.banners():
        strip = bitmap(label, count*32, 32, 5, 1, scale=2,
                       size=cardlayout.title_size(label))
        for j in range(count):
            paste(cells[first+j], 0, 0,
                  [r[j*32:j*32+32] for r in strip])
    for i, grid in enumerate(cells):
        emit(0x178e0+i*512, grid)
    return out
