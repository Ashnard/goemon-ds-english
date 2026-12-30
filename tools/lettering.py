"""Dialogue letters: the brush alphabet at text size, each with its own width.

A letter is one sprite, 8 or 16 px wide and 16 px high.  The original table has
a single width for the sprite and for the step to the next letter; here its low
byte is the sprite and its high byte the step.  CODE makes the game read them so.
"""
from functools import lru_cache
import string
import struct

import brushfont

INDENT = "\u2003"                # blank, as wide as a speaker's head in the storybook
CHARS = (" " + string.ascii_uppercase + string.ascii_lowercase + "0123456789.,!?'-:;()/+" + '"'
         + "&" + INDENT + "áéíóúüñ¿¡ÁÉÍÓÚÜÑ")
BLANKS = {" ": 4, INDENT: 24}
HIGH, NARROW, TOP = 11.5, .86, 1.4  # capitals' height, narrowing, top edge

# A dialogue box: pixels in each line (the advance icon sits in the third) and
# letters on a page, the most that has been seen in the game.
LINES = (160, 160, 144)
PAGE = 58
# Video memory for a page.  The game has 5,024 bytes; the rest is for a Yes/No or a
# number added to the page.
MEMORY = 4352

# ARM9 offset: (old, new) instruction.  ldrh rX, [rY, #2] becomes ldrb of the low
# byte where the sprite is made and of the high byte where the text moves on.
CODE = {
    0x916ac: (0xe1da20b2, 0xe5da2002),
    0x9178c: (0xe1da20b2, 0xe5da2002),
    0x9188c: (0xe1da30b2, 0xe5da3002),
    0x91c28: (0xe1d520b2, 0xe5d52003),
    0x923fc: (0xe1d520b2, 0xe5d52003),
    0x925cc: (0xe1d520b2, 0xe5d52003),
    0x92c40: (0xe1d520b2, 0xe5d52003),
    0x92db0: (0xe1d620b2, 0xe5d62003),
    0x9355c: (0xe1d420b2, 0xe5d42003),
}


def arm9_writes(arm9):
    for at, (old, new) in CODE.items():
        assert struct.unpack_from("<I", arm9, at)[0] == old, hex(at)
    return {at: struct.pack("<I", new) for at, (old, new) in CODE.items()}


@lru_cache(maxsize=None)
def glyph(ch):
    """(step to the next letter, 16 rows of ink levels 0-15)."""
    if ch in BLANKS:
        return BLANKS[ch], ((0,) * 8,) * 16
    strokes = [(ch, 3, TOP, HIGH, NARROW, 0)]
    # Keep the established advances independent of the softer edge pixels.
    layout = brushfont.draw((24, 16), strokes, soft=.3)
    left, _, right, _ = layout.point(lambda v: 255 if v > 70 else 0).getbbox()
    left -= 1                    # a blank column first keeps lines clear of the portraits
    step = right - left
    cell = 8 if step <= 8 else 16
    assert step <= cell, ch
    # Filter at 16x before reducing coverage to the dialogue palette.
    # Use the full brush width with no extra darkening after filtering.
    image = brushfont.draw((24, 16), strokes, weight=1.0, soft=.25, detail=16, feather=.24)
    rows = tuple(tuple(
        round(image.getpixel((x, y)) * 15 / 255) if left < x < right else 0
        for x in range(left, left + cell)) for y in range(16))
    return step, rows


def width(text):
    """Pixels a line takes up."""
    return sum(glyph(ch)[0] for ch in text)


def metrics(ch):
    """The table's width entry."""
    step, rows = glyph(ch)
    return len(rows[0]) | step << 8


def both_widths(table, start, count):
    """Give original letters their old width in both bytes."""
    for at in range(start + 2, start + 2 + 6 * count, 6):
        wide, = struct.unpack_from("<H", table, at)
        assert wide in (8, 16)
        struct.pack_into("<H", table, at, wide | wide << 8)


def tile(ch):
    """8x8 tiles, left to right and top to bottom, low nibble first."""
    rows = glyph(ch)[1]
    return bytes(rows[y][x] | rows[y][x + 1] << 4
                 for top in (0, 8) for left in range(0, len(rows[0]), 8)
                 for y in range(top, top + 8) for x in range(left, left + 8, 2))


def page_problem(lines):
    """Why a dialogue page does not fit its box, or None."""
    if len(lines) > len(LINES):
        return f"{len(lines)} lines"
    for line, room in zip(lines, LINES):
        if any(ch not in CHARS for ch in line):
            return f"unknown letter in {line!r}"
        if width(line) > room:
            return f"{line!r} is {width(line)} px wide, the line holds {room}"
    if sum(map(len, lines)) > PAGE:
        return f"{sum(map(len, lines))} letters, the page holds {PAGE}"
    if sum(len(tile(ch)) for line in lines for ch in line) > MEMORY:
        return f"too many wide letters: over {MEMORY} bytes"
