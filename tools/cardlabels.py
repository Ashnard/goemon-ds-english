"""Shared chapter-card ordinal labels: 1st Chapter ... 7th Chapter, Final Chapter.

The game draws three 64x64 label sprites per card, but the lettering is under
32 pixels tall.  The label sprites are reshaped to 64x32, which frees half of
their tiles for the title lines (see cardlayout.py).  Each card uses its own
prefix ("1st".."7th", "Final") in the left window and the shared "Chapter"
split across the two right windows.  "Final" is 2 pixels too wide for its
window, so it reaches into a middle sprite of its own.
"""
from functools import lru_cache
import struct

from PIL import Image

from cardstyle import HALO, RED, lettering, shade

PREFIXES = ("1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "Final")
SUFFIX = "Chapter"
WINDOW, HEIGHT = 64, 32
SUFFIX_LEFT_SLOT, SUFFIX_RIGHT_SLOT, FINAL_MIDDLE_SLOT = 8, 9, 10
SLOTS = 11
PREFIX_RIGHT = WINDOW - HALO     # the halo ends at the window edge
SUFFIX_X = PREFIX_RIGHT + 12     # a normal word space

TILES = 0x120e0                  # first label tile
SLOT_BYTES = WINDOW * HEIGHT // 2
CELLS = 0x11e80                  # 8-byte OAM cells, indexed by entry id
SHAPE = struct.pack("<hhHH", -32, -16, 0, 0x40c7)   # 64x32

# env_eyecatch.dat object-entry offsets for the eleven label sprites.
LABEL_ENTRIES = {
    0: 0x11680, 1: 0x11690, 2: 0x11480, 3: 0x116a0, 4: 0x116b0,
    5: 0x11490, 6: 0x11380, 7: 0x116c0, 8: 0x116d0, 9: 0x114a0,
    10: 0x116e0,
}


@lru_cache(maxsize=1)
def _layout():
    """Return the masks, their y and the rows where the shading starts and ends."""
    masks = [lettering(t, 1.9) for t in (*PREFIXES, SUFFIX)]
    boxes = [m.getbbox() for m in masks]
    top, bottom = min(b[1] for b in boxes), max(b[3] for b in boxes)
    ink = bottom - top
    assert ink + 2 * HALO <= HEIGHT, ink
    y = (HEIGHT - ink) // 2 - top
    # Shade down to the baseline, not to the tail of the "p".
    return masks, y, y + top, y + max(b[3] for b in boxes[:-1])


def _strip(index):
    masks, y, top, baseline = _layout()
    strip = Image.new("L", (WINDOW * 3, HEIGHT))
    prefix, suffix = masks[index], masks[-1]
    right = max(PREFIX_RIGHT, prefix.width + HALO)
    assert SUFFIX_X - right >= 2 * HALO
    assert SUFFIX_X + suffix.width + HALO <= WINDOW * 3
    strip.paste(prefix, (right - prefix.width, y))
    strip.paste(suffix, (SUFFIX_X, y))
    return shade(strip, RED, top, baseline)


@lru_cache(maxsize=1)
def sprites():
    """Return the eleven 64x32 label grids."""
    strips = [_strip(i) for i in range(len(PREFIXES))]
    left, middle, right = ([[row[x:x + WINDOW] for row in s] for s in strips]
                           for x in range(0, WINDOW * 3, WINDOW))
    assert all(m == middle[0] for m in middle[:-1]), "shared sprites differ"
    assert all(r == right[0] for r in right), "shared sprites differ"
    result = [*left, middle[0], right[0], middle[-1]]
    assert len(result) == SLOTS
    return result


def start_instruction():
    """mov r8, #x: the sprite origin that centres the average label."""
    masks = _layout()[0]
    lefts = [PREFIX_RIGHT - m.width for m in masks[:-1]]
    centre = (sum(lefts) / len(lefts) + SUFFIX_X + masks[-1].width) / 2
    imm = round(128 - centre) + WINDOW // 2
    assert 0 <= imm <= 255
    return 0xe3a08000 | imm


def row_slots():
    """Return the (prefix, suffix_left, suffix_right) slots per chapter row."""
    last = len(PREFIXES) - 1
    return [(i, FINAL_MIDDLE_SLOT if i == last else SUFFIX_LEFT_SLOT,
             SUFFIX_RIGHT_SLOT) for i in range(len(PREFIXES))]


def writes(env):
    """Return the reshaped label records and tiles as {offset: data}."""
    from interface import pack
    out = {}
    for slot, grid in enumerate(sprites()):
        entry = LABEL_ENTRIES[slot]
        _, _, ident, pointer = struct.unpack_from("<4I", env, entry)
        assert ident == slot
        record = pointer - 0x80000000
        tile, _, flags = struct.unpack_from("<3I", env, record)
        assert (tile, flags) == (0x80000000 + TILES + slot * 2048, 0x10800)
        at = TILES + slot * SLOT_BYTES
        out[record] = struct.pack("<3I", 0x80000000 + at, 0, 0x10000 | SLOT_BYTES)
        out[CELLS + slot * 8] = SHAPE
        out[at] = b"".join(pack(grid, x, y) for y in range(0, HEIGHT, 8)
                           for x in range(0, WINDOW, 8))
    return out


FREE = (TILES + SLOTS * SLOT_BYTES, TILES + SLOTS * 2048)
