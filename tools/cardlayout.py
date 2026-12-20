"""Chapter-card title rows and spacing compiled into the ARM9 tables.

Each chapter has two title lines.  Row records in the ARM9 table at 0xdec5c
hold nine words: up to eight pointers to env_eyecatch.dat object entries and
a zero terminator.  Bytes at 0xbcb34 hold the per-chapter/line base X for the
three 64x64 chapter labels.  Patch only those tables (and the label start
coordinate) so the English titles are laid out by the game's own renderer.
"""
from functools import lru_cache
import struct

import cardlabels
from fontrender import _font, DEFAULT_FONT, recommended_size

# (chapter title lines) top to bottom.  The integer is the number of 32x32
# sprites used for the line, matching the cell allocation in storyart.py.
TITLES = [
    [("GOEMON", 4), ("RETURNS?", 5)],
    [("RAID", 3), ("TENGU CULT", 3)],
    [("CAPTIVE", 4), ("SISTER", 3)],
    [("FESTIVAL", 4), ("MYSTERY", 4)],
    [("YAMATAI", 5), ("MASAKADO", 5)],
    [("LUCKY GODS", 5), ("HIDE AND SEEK", 4)],
    [("GREAT TENGU", 3), ("ADMIRAL PERRY", 4)],
    [("DUEL", 3), ("EDO CASTLE", 5)],
]

TABLE = 0xdec5c       # 8 chapters * 2 lines * 9 words
XOFF = 0xbcb34        # 8 chapters * 2 lines * 1 byte
LABEL_START = 0x6b58  # mov r8, #imm (centres the ordinal label windows)
LABEL_TABLE = 0xdeb5c  # 8 chapters * 3 label object pointers
ROW_STRIDE = 0x66fc   # add r6, r6, #0x3c -> #0x43 (32px cell spacing)
# Double-size title text is used only when it fits in 154px; wider lines fall
# back to regular 16px so every card fits the 64-cell / 1024-tile budget.
TITLE_DOUBLE_MAX_WIDTH = 154


def _fits_double(text):
    box = _font(DEFAULT_FONT, recommended_size(DEFAULT_FONT) * 2).getbbox(text)
    return (box[2] - box[0] if box else 0) <= TITLE_DOUBLE_MAX_WIDTH


@lru_cache(maxsize=32)
def title_size(text):
    # Both lines of a card share one size: double only when both fit.
    lines = next(l for l in TITLES if text in (t for t, n in l))
    double = all(_fits_double(t) for t, n in lines)
    return recommended_size(DEFAULT_FONT) * (2 if double else 1)


def banners():
    """Return [(first_cell, count, text)] for the sequential cell layout."""
    result = []
    first = 0
    for lines in TITLES:
        for text, count in lines:
            assert 1 <= count <= 8
            result.append((first, count, text))
            first += count
    assert first == 64, first
    return result


def cell_entries(env):
    """Map cell index -> env_eyecatch.dat object-entry file offset."""
    result = {}
    for off in range(0x112a0, 0x11760, 16):
        _, _, ident, ptr = struct.unpack_from("<4I", env, off)
        so = ptr - 0x80000000
        tile, _, flags = struct.unpack_from("<III", env, so)
        if flags == 0x10200:
            cell = (tile - 0x80000000 - 0x178e0) // 512
            # Cell 0 has two entries (ids 71 and 11); the original card rows
            # use the one at 0x116f0 (id 11).
            if cell not in result or ident == 11:
                result[cell] = off
    assert sorted(result) == list(range(64))
    return result


def centred_x(count):
    # 32px cells at 32px stride; object pointer arg = OAM left + 16.
    return 144 - 16 * count


def writes(env):
    entries = cell_entries(env)
    layout = bytearray()
    xoff = bytearray()
    first = 0
    for lines in TITLES:
        for text, count in lines:
            row = [0x80000000 + entries[first + j] for j in range(count)]
            row += [0] * (9 - len(row))
            layout += struct.pack("<9I", *row)
            xoff.append(centred_x(count))
            first += count
    assert len(layout) == 16 * 0x24 and len(xoff) == 16
    # Ordinal labels: each row uses its own prefix sprite, the shared
    # "Chapter" suffix sprite and a blank third window.
    label_table = bytearray()
    slots = cardlabels.row_slots()
    assert len(slots) == 8
    for prefix_slot, suffix_slot, blank_slot in slots:
        row = [0x80000000 + cardlabels.LABEL_ENTRIES[s]
               for s in (prefix_slot, suffix_slot, blank_slot)]
        label_table += struct.pack("<3I", *row)
    assert len(label_table) == 8 * 12
    start = struct.pack("<I", cardlabels.start_instruction())
    stride = struct.pack("<I", 0xE2866043)  # add r6, r6, #0x43
    assert env is not None
    return {TABLE: bytes(layout), XOFF: bytes(xoff),
            LABEL_TABLE: bytes(label_table), LABEL_START: start,
            ROW_STRIDE: stride}
