"""Chapter-clear banner, boss-gauge label and map exit seals.

Clear banner (env_main_clear.dat, file 979): eight 32x32 sprites in one row at
x = 24 + 32 * slot (centres), so slot n covers screen x 8 + 32n .. 40 + 32n.
The original reads 第 N 話 ク リ ア ー ！ with the chapter number in slot 1.
English is one line cut across the sprites, CHAPTER N CLEAR!, with the number
in slot 4: arm9_writes() swaps slots 1 and 4 in the switch at 0x207b24c.
Numbers have their own sprite for chapters 1-7, which also holds the parts of
the neighbouring letters that reach into it.

Boss gauge (env_main_km01.dat, file 982): one 32x16 sprite at 0x8e8 (ぼす).

Map seals (env_sub_ko01f.dat, file 1002): 32x32 sprites, 入口, 出口, 出入.
The two other seals there (tiles 41 and 73) are building pictograms, not text.

    python -X utf8 tools/hudart.py preview    # work/hudart.png, original / English
"""
import struct
import sys

from cardstyle import line, native_width
from check_rom import ROOT
from platefont import lettering as plate_letters
from pottery import blank, decode_sprite, encode_sprite, letter

CLEAR, GAUGE, SEALS = 979, 982, 1002
RING, EDGE = 15, 1

# cell file offsets by role; slot order after the jump-table swap
CELL = {"dai": 0x1198, "ri": 0x2598, "wa": 0x2198, "ku": 0x2398,
        "a": 0x2798, "bar": 0x2998, "bang": 0x2b98}
NUMBER = {n: 0x1198 + 0x200 * n for n in range(1, 8)}
SLOTS = ["dai", "ri", "wa", "ku", None, "a", "bar", "bang"]
NUMBER_SLOT = 4
CENTRE = 125                    # row x of the visible screen's centre
BEFORE, AFTER = "CAPÍTULO", "¡LISTO!"
LETTER, GAP, SPACE = 13, 3, 9   # widest letter, gaps between letters and words

FIRST_X = 0x7b1e0                # ARM9 offset: mov r8, #0x18 (slot 0 centre x)
BRANCH_TABLE = 0x7b24c          # ARM9 offset: `b` per slot, slots 0-7
SEAL_TEXT = {0: "ENTRA", 16: "SALE", 57: "ENTRA|SALE"}


def tall(ch):
    """A brush capital 22 pixels high and at most LETTER wide: ink points from (0, 0)."""
    wide = LETTER
    while True:
        mask, _ = line(ch, min(1.8, wide / native_width(ch)), 2.2, 1.0)
        mask = mask.crop(mask.getbbox())
        if mask.width <= LETTER:
            break
        wide -= .5            # broad stroke ends reach past the letter's width
    limit = 26 if ch in "ÁÉÍÓÚ" else 22
    if mask.height > limit:
        mask = mask.resize((mask.width, limit))
    px = mask.load()
    return {(x, y) for y in range(mask.height) for x in range(mask.width) if px[x, y]}


def shade(y):
    """Ink index for a sprite row: the original lettering's top-to-bottom gradient."""
    return 7 if y < 12 else 6 if y < 17 else 5 if y < 20 else 4 if y < 24 else 3


def grow(points):
    return {(x + i, y + j) for x, y in points for i in (-1, 0, 1) for j in (-1, 0, 1)}


def banner(number):
    """The 256x32 row for one chapter, BEFORE N AFTER: gradient ink, white ring, dark edge.
    Only slot NUMBER_SLOT depends on the number."""
    def size(ch):
        return max(x for x, y in tall(ch)) + 1

    def width(word):
        return sum(map(size, word)) + GAP * (len(word) - 1)

    total = width(BEFORE) + width(AFTER) + 2 * SPACE + LETTER
    x = CENTRE - total // 2
    middle = x + width(BEFORE) + SPACE + LETTER / 2
    ink = set()

    def put(ch, x):
        points = tall(ch)
        high = max(y for _, y in points) + 1
        ink.update((x + i, 27 - high + j) for i, j in points)
        return x + size(ch) + GAP

    for ch in BEFORE:
        x = put(ch, x)
    x += 2 * SPACE + LETTER - GAP
    for ch in AFTER:
        x = put(ch, x)
    left = round(middle - size(number) / 2)
    assert 32 * NUMBER_SLOT + 2 <= left <= 32 * NUMBER_SLOT + 30 - size(number), left
    put(number, left)
    ring = grow(ink)
    grid = blank(256, 32)
    for points, value in ((grow(ring), EDGE), (ring, RING), (ink, None)):
        for x, y in points:
            if 0 <= x < 256 and 0 <= y < 32:
                grid[y][x] = value if value is not None else shade(y)
    return grid


def banner_cell(number, slot):
    return [row[32 * slot:32 * slot + 32] for row in banner(number)]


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
    words = text.split("|")
    for n, word in enumerate(words):
        ink, wide = plate_letters(word, 26)
        left, top = 3 + (26 - wide) // 2, (32 - 9 - 12 * (len(words) - 1)) // 2 + 12 * n
        for x, y in ink:
            grid[top + y][left + x] = 3
    return grid


def writes(files):
    """{(file index, offset): bytes} for tools/build.py and tools/verify.py."""
    out = {}
    for slot, role in enumerate(SLOTS):
        if role:
            out[(CLEAR, CELL[role])] = encode_sprite(banner_cell("1", slot))
    for n, off in NUMBER.items():
        out[(CLEAR, off)] = encode_sprite(banner_cell(str(n), NUMBER_SLOT))
    label = blank(32, 16)
    letter(label, "JEFE", (0, 0, 32, 15), 2, 9, "Comicoro.ttf", 16)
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
