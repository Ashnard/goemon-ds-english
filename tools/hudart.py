"""Chapter-clear banner, boss-gauge label and map exit seals.

Clear banner (env_main_clear.dat, file 979): eight 32x32 sprites in one row at
x = 24 + 32 * slot (centres), so slot n covers screen x 8 + 32n .. 40 + 32n.
The original reads 第 N 話 ク リ ア ー ！ with the chapter number in slot 1.
English puts two letters in each sprite, CH AP TE R# 1 CL EA R!, which needs
the number in slot 4: arm9_writes() swaps those two entries of the slot
switch at 0x207b24c. Numbers have their own sprite for chapters 1-7.

Boss gauge (env_main_km01.dat, file 982): one 32x16 sprite at 0x8e8 (ぼす).

Map seals (env_sub_ko01f.dat, file 1002): 32x32 sprites, 入口, 出口, 出入.
The two other seals there (tiles 41 and 73) are building pictograms, not text.

    python -X utf8 tools/hudart.py preview    # work/hudart.png, original / English
"""
import struct
import sys

from cardstyle import line, native_width
from check_rom import ROOT
from pottery import blank, decode_sprite, encode_sprite, letter

CLEAR, GAUGE, SEALS = 979, 982, 1002
RING, EDGE = 15, 1

# cell file offsets by role; slot order after the jump-table swap
CELL = {"dai": 0x1198, "ri": 0x2598, "wa": 0x2198, "ku": 0x2398,
        "a": 0x2798, "bar": 0x2998, "bang": 0x2b98}
NUMBER = {n: 0x1198 + 0x200 * n for n in range(1, 8)}
SLOTS = ["dai", "ri", "wa", "ku", None, "a", "bar", "bang"]
NUMBER_SLOT = 4
# (slot, centre x inside the sprite, character)
TITLE = [(0, 8, "C"), (0, 24, "H"), (1, 8, "A"), (1, 24, "P"), (2, 8, "T"), (2, 24, "E"),
         (3, 8, "R"), (5, 8, "C"), (5, 24, "L"), (6, 8, "E"), (6, 24, "A"), (7, 8, "R"),
         (7, 19, "!")]
NUMBER_X = 8

FIRST_X = 0x7b1e0                # ARM9 offset: mov r8, #0x18 (slot 0 centre x)
BRANCH_TABLE = 0x7b24c          # ARM9 offset: `b` per slot, slots 0-7
SEAL_TEXT = {0: "IN", 16: "OUT", 57: "IN|OUT"}


def tall(ch):
    """A brush capital 22 pixels high and at most 14 wide: ink points from (0, 0)."""
    wide = 14
    while True:
        mask, _ = line(ch, min(1.8, wide / native_width(ch)), 2.2, 1.0)
        mask = mask.crop(mask.getbbox())
        if mask.width <= 14:
            break
        wide -= .5            # broad stroke ends reach past the letter's width
    if mask.height > 22:
        mask = mask.resize((mask.width, 22))
    px = mask.load()
    return {(x, y) for y in range(mask.height) for x in range(mask.width) if px[x, y]}


def shade(y):
    """Ink index for a sprite row: the original lettering's top-to-bottom gradient."""
    return 7 if y < 12 else 6 if y < 17 else 5 if y < 20 else 4 if y < 24 else 3


def grow(points):
    return {(x + i, y + j) for x, y in points for i in (-1, 0, 1) for j in (-1, 0, 1)}


def banner_cell(marks):
    """One 32x32 sprite with [(centre x, char)]: gradient ink, white ring, dark edge."""
    ink = set()
    for cx, ch in marks:
        pts = tall(ch)
        width = max(x for x, y in pts) + 1
        assert width <= 14 and max(y for x, y in pts) < 22, (ch, width)
        high = max(y for x, y in pts) + 1
        ox = cx - (width + 1) // 2
        ink |= {(ox + x, 27 - high + y) for x, y in pts}
    ring = grow(ink)
    grid = blank(32, 32)
    for points, value in ((grow(ring), EDGE), (ring, RING), (ink, None)):
        for x, y in points:
            if 0 <= x < 32 and 0 <= y < 32:
                grid[y][x] = value if value is not None else shade(y)
    return grid


def seal(text):
    """A 32x32 one-colour seal: the original's heavy rounded double frame, English inside."""
    grid = blank(32, 32)
    for y in range(32):
        for x in range(32):
            # distance from the edge of a rounded square with corner radius 8
            dx, dy = max(8 - x, x - 23, 0), max(8 - y, y - 23, 0)
            edge = 8 - (dx * dx + dy * dy) ** 0.5 if dx or dy else 8
            edge = min(edge, x, 31 - x, y, 31 - y) if not (dx and dy) else edge
            if 0 <= edge < 2:
                grid[y][x] = 3
    letter(grid, text, (3, 3, 26, 26), 3, pitch=12)
    return grid


def writes(files):
    """{(file index, offset): bytes} for tools/build.py and tools/verify.py."""
    out = {}
    for slot, role in enumerate(SLOTS):
        if role:
            cell = banner_cell([(x, ch) for s, x, ch in TITLE if s == slot])
            out[(CLEAR, CELL[role])] = encode_sprite(cell)
    for n, off in NUMBER.items():
        out[(CLEAR, off)] = encode_sprite(banner_cell([(NUMBER_X, str(n))]))
    label = blank(32, 16)
    letter(label, "BOSS", (0, 0, 32, 15), 2, 9, "Comicoro.ttf", 16)
    out[(GAUGE, 0x8e8)] = encode_sprite(label)
    for tile, text in SEAL_TEXT.items():
        out[(SEALS, 32 * tile)] = encode_sprite(seal(text))
    return out


def branch(at, target):
    return struct.pack("<I", 0xea000000 | ((target - at - 8) // 4 & 0xffffff))


def branch_target(word, at):
    assert word >> 24 == 0xea, hex(word)
    offset = word & 0xffffff
    return at + 8 + 4 * (offset - ((offset & 0x800000) << 1))


def arm9_writes(arm9):
    """Swap the sprite choice of slots 1 and 4 (the number follows CHAPTER) and shift the row."""
    a, b = BRANCH_TABLE + 4, BRANCH_TABLE + 4 * NUMBER_SLOT
    to_a, to_b = (branch_target(struct.unpack_from("<I", arm9, p)[0], p) for p in (a, b))
    assert (to_a, to_b) == (0x7b278, 0x7b318), (hex(to_a), hex(to_b))
    assert struct.unpack_from("<I", arm9, FIRST_X)[0] == 0xe3a08018
    # The scene hides 4 px at each screen edge: 5 px left keeps the whole line visible.
    return {a: branch(a, to_b), b: branch(b, to_a), FIRST_X: struct.pack("<I", 0xe3a08013)}


def preview(path=ROOT / "work/hudart.png"):
    from ndspy.rom import NintendoDSRom
    from PIL import Image
    files = NintendoDSRom.fromFile(str(ROOT / "rom/goemon.nds")).files
    new = {k: bytearray(files[k]) for k in (CLEAR, GAUGE, SEALS)}
    for (k, off), data in writes(files).items():
        new[k][off:off + len(data)] = data

    def img(grid, z=4):
        im = Image.new("L", (len(grid[0]), len(grid)))
        im.putdata([v * 17 for row in grid for v in row])
        return im.resize((im.width * z, im.height * z), Image.NEAREST)

    sheet = Image.new("L", (1040, 700), 60)
    old_slots = ["dai", None, "wa", "ku", "ri", "a", "bar", "bang"]
    for row, (src, slots) in enumerate(((files, old_slots), (new, SLOTS))):
        for n, role in enumerate(slots):
            off = CELL[role] if role else NUMBER[1 + row]
            sheet.paste(img(decode_sprite(src[CLEAR], off, 32, 32)), (n * 128, row * 136))
        for n in range(1, 8):
            sheet.paste(img(decode_sprite(src[CLEAR], NUMBER[n], 32, 32), 2), (n * 68, 280 + row * 70))
        sheet.paste(img(decode_sprite(src[GAUGE], 0x8e8, 32, 16)), (row * 140, 430))
        for n, tile in enumerate(SEAL_TEXT):
            sheet.paste(img(decode_sprite(src[SEALS], 32 * tile, 32, 32)), (300 + n * 134, 430 + row * 134))
    sheet.save(path)
    print("wrote", path)


if __name__ == "__main__":
    if sys.argv[1:] == ["preview"]:
        preview()
    else:
        print(__doc__)
