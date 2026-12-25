"""Shared chapter-card labels: Capítulo 1 ... Capítulo 7, Capítulo final.

The game draws three 64x64 label sprites per card, but the lettering is under
32 pixels tall.  The label sprites are reshaped to 64x32, which frees half of
their tiles for the title lines (see cardlayout.py).  All cards share "Capítulo",
split across the two left windows, and have their own ending ("1".."7", "final")
in the right one.
"""
from functools import lru_cache
import struct

from PIL import Image

from cardstyle import HALO, RED, lettering, shade

ENDINGS = ("1", "2", "3", "4", "5", "6", "7", "final")
WORD = "Capítulo"
WINDOW, HEIGHT = 64, 32
WORD_LEFT_SLOT, WORD_RIGHT_SLOT, SPARE_SLOT = 8, 9, 10
SLOTS = 11
WORD_RIGHT = 2 * WINDOW - HALO - 6   # the word ends here
ENDING_X = 2 * WINDOW + HALO         # the halo starts at the window edge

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
    masks = [lettering(t, 1.9, .78 if t == "final" else .9) for t in (*ENDINGS, WORD)]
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
    ending, word = masks[index], masks[-1]
    assert word.width + HALO <= WORD_RIGHT, word.width
    assert ENDING_X + ending.width + HALO <= WINDOW * 3, ending.width
    strip.paste(word, (WORD_RIGHT - word.width, y))
    strip.paste(ending, (ENDING_X, y))
    return shade(strip, RED, top, baseline)


@lru_cache(maxsize=1)
def sprites():
    """Return the eleven 64x32 label grids."""
    strips = [_strip(i) for i in range(len(ENDINGS))]
    left, middle, right = ([[row[x:x + WINDOW] for row in s] for s in strips]
                           for x in range(0, WINDOW * 3, WINDOW))
    assert all(m == middle[0] for m in middle), "shared sprites differ"
    assert all(m == left[0] for m in left), "shared sprites differ"
    result = [*right, left[0], middle[0], [[0] * WINDOW for _ in range(HEIGHT)]]
    assert len(result) == SLOTS
    return result


def start_instruction():
    """mov r8, #x: the sprite origin that centres the average label."""
    masks = _layout()[0]
    average = sum(m.width for m in masks[:-1]) / len(ENDINGS)
    centre = (WORD_RIGHT - masks[-1].width + ENDING_X + average) / 2
    imm = round(128 - centre) + WINDOW // 2
    assert 0 <= imm <= 255
    return 0xe3a08000 | imm


def row_slots():
    """Return the (word_left, word_right, ending) slots per chapter row."""
    return [(WORD_LEFT_SLOT, WORD_RIGHT_SLOT, i) for i in range(len(ENDINGS))]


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
