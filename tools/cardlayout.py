"""Chapter-card title rows and spacing compiled into the ARM9 tables.

Each chapter has two title lines.  Row records in the ARM9 table at 0xdec5c
hold nine words: up to eight pointers to env_eyecatch.dat object entries and
a zero terminator.  Bytes at 0xbcb34 hold the base X of each line.  Only those
tables, the label table and two instructions are patched, so the titles are
laid out by the game's own renderer.

The file has 64 title cells of 32x32.  The lines need more, so the rest go in
the space freed by cardlabels.py, with new object entries beside them.
"""
from functools import lru_cache
import struct

import cardlabels
from cardstyle import GREEN, HALO, PURPLE, lettering, shade

TITLES = [
    ("GOEMON", "¿HA VUELTO?"),
    ("INFILTRADOS", "CULTO TENGU"),
    ("LA HERMANA", "CAUTIVA"),
    ("MISTERIO", "DEL FESTIVAL"),
    ("YAMATAI Y", "MASAKADO"),
    ("ESCONDITE", "DE DIOSES"),
    ("DAITENGU", "PERRY"),
    ("¡DUELO FINAL!", "CASTILLO EDO"),
]
# Sprites per line that an edited PNG in graphics/chapters may use.
MANUAL_CELLS = [(4, 5), (3, 3), (4, 3), (4, 4), (5, 5), (5, 4), (3, 4), (3, 5)]

TABLE = 0xdec5c       # 8 chapters * 2 lines * 9 words
XOFF = 0xbcb34        # 8 chapters * 2 lines * 1 byte
LABEL_START = 0x6b58  # mov r8, #imm (centres the ordinal label windows)
LABEL_TABLE = 0xdeb5c  # 8 chapters * 3 label object pointers
ROW_STRIDE = 0x66fc   # add r6, r6, #0x3c -> #0x43 (32px cell spacing)
CELL = 32
CELL_BYTES = 512
CELL_TILES = 0x178e0
SHARED_CELLS = 64
MARGIN = 14                   # first line starts here, second ends here


@lru_cache(maxsize=1)
def lines():
    """Return [(first_cell, count, x, grid)] for the sixteen title lines."""
    result = []
    first = 0
    masks = [[lettering(t) for t in pair] for pair in TITLES]
    boxes = [m.getbbox() for pair in masks for m in pair]
    top, bottom = min(b[1] for b in boxes), max(b[3] for b in boxes)
    ink = bottom - top
    assert ink + 2 * HALO <= CELL, ink
    y = (CELL - ink) // 2
    for pair in masks:
        for line, mask in enumerate(pair):
            width = mask.width + 2 * HALO
            count = -(-width // CELL)
            strip = mask.crop((-HALO, top - y, count * CELL - HALO, top - y + CELL))
            grid = shade(strip, GREEN if line else PURPLE, y, y + ink)
            x = 256 - MARGIN - width if line else MARGIN
            assert count <= 8 and x >= 0
            result.append((first, count, x, grid))
            first += count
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


def _extra():
    """Return [(entry, record, tiles)] offsets for the cells past the 64th."""
    count = sum(line[1] for line in lines()) - SHARED_CELLS
    start, end = cardlabels.FREE
    entries = start + count * CELL_BYTES
    records = entries + count * 16
    assert records + count * 24 <= end, "chapter titles are too wide"
    return [(entries + i * 16, records + i * 24, start + i * CELL_BYTES)
            for i in range(count)]


def env_writes(env):
    """Return the title cells and their extra records as {offset: data}."""
    from interface import pack
    out = {}
    extra = _extra()
    source = cell_entries(env)[0]
    kind, one, ident, _ = struct.unpack_from("<4I", env, source)
    for entry, record, tiles in extra:
        # Every title entry has the same 32x32 shape, so the id can repeat.
        out[entry] = struct.pack("<4I", kind, one, ident, 0x80000000 + record)
        out[record] = struct.pack("<6I", 0x80000000 + tiles, 0, 0x10000 | CELL_BYTES,
                                  0, 0, 0)
    for first, count, _, grid in lines():
        for j in range(count):
            cell = first + j
            at = (CELL_TILES + cell * CELL_BYTES if cell < SHARED_CELLS
                  else extra[cell - SHARED_CELLS][2])
            out[at] = b"".join(pack(grid, j * CELL + x, y)
                               for y in range(0, CELL, 8) for x in range(0, CELL, 8))
    return out


def writes(env):
    """Return the ARM9 table and instruction patches as {offset: data}."""
    entries = cell_entries(env)
    pointers = [entries[i] for i in range(SHARED_CELLS)] + [e[0] for e in _extra()]
    layout = bytearray()
    xoff = bytearray()
    for first, count, x, _ in lines():
        row = [0x80000000 + p for p in pointers[first:first + count]]
        layout += struct.pack("<9I", *row, *[0] * (9 - count))
        xoff.append(x + 16)
    assert len(layout) == 16 * 0x24 and len(xoff) == 16
    label_table = b"".join(
        struct.pack("<3I", *(0x80000000 + cardlabels.LABEL_ENTRIES[s] for s in row))
        for row in cardlabels.row_slots())
    assert len(label_table) == 8 * 12
    return {TABLE: bytes(layout), XOFF: bytes(xoff), LABEL_TABLE: label_table,
            LABEL_START: struct.pack("<I", cardlabels.start_instruction()),
            ROW_STRIDE: struct.pack("<I", 0xE2866043)}  # add r6, r6, #0x43
