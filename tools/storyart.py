"""English chapter card OBJ tiles in env_eyecatch.dat."""
from interface import bitmap, pack, paste
from cardcredits import credits


def writes(files):
    assert len(files[975]) == 0x1f94c
    out = credits(files)

    def emit(offset, grid):
        out[975, offset] = b"".join(pack(grid, x, y)
            for y in range(0, len(grid), 8) for x in range(0, len(grid), 8))

    # The last card uses two sprites, 'final' and 'chapter'.
    for i, label in enumerate(["CHAPTER", "1", "2", "3", "4", "5", "6", "7",
                               "FINAL", "CHAPTER", ""]):
        emit(0x120e0 + i*2048, bitmap(label, 64, 64, 6, 1, scale=3))

    # The game spaces 32px sprites 25px apart. Keep the 7px overlap clear.
    # Shared punctuation and the Japanese chapter suffix are silent.
    cells = [[[0]*32 for _ in range(32)] for _ in range(64)]
    def banner(first, count, label):
        strip = bitmap(label, count*25, 32, 5, 1, scale=2)
        for j in range(count):
            paste(cells[first+j], 3, 0, [r[j*25:j*25+25] for r in strip])

    banner(3, 5, "GOEMON")
    banner(8, 5, "RETURNS?")
    banner(13, 2, "RAID")
    banner(16, 3, "TENGU CULT")
    banner(19, 4, "FESTIVAL")
    banner(24, 1, "?!")
    banner(25, 4, "CAPTIVE")
    banner(29, 2, "SISTER")
    banner(31, 5, "YAMATAI")
    banner(36, 1, "AND")
    banner(37, 5, "MASAKADO")
    banner(42, 3, "LUCKY GODS")
    banner(45, 5, "HIDE AND SEEK")
    banner(50, 3, "TENGU")
    banner(53, 5, "PERRY")
    banner(58, 2, "DUEL")
    banner(60, 3, "EDO CASTLE")
    for i, grid in enumerate(cells):
        emit(0x178e0+i*512, grid)
    return out
