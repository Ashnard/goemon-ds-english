"""Court/character speaker nameplates in env_sub_chara.dat. OAM stores right sprite first."""
import json
from check_rom import ROOT
from platefont import lettering

OVERRIDES = ROOT / "translation/plate_overrides.json"

# offset: (English name, target width in pixels).  Widths 48/64 write the right
# sprite first and the left 32x16 sprite second, matching the original layout.
PLATES = {
    0x23c8: ("Goemon", 48),
    0x73d0: ("Ebisumaru", 48),
    0x14984: ("Suzu", 16),
    0x76e50: ("Kin'emon", 64),
    0xb698c: ("Officer", 48),
    0xa760: ("Yae", 32),
    0xcb518: ("Yae", 32),
    0x11004: ("Tokutaro", 48),
    0x129dc: ("Omitsu", 48),
    0x14518: ("Omitsu's Father", 64),
    0x1705c: ("Horohoro Monk", 64),
    0x17ff0: ("Mr. Goemon", 64),
}

def _grid(name, width):
    ink, wide = lettering(name, width)
    if name.startswith("Hyottoko ") and name[-1].isdigit():
        # Six labels share one left sprite, so they must start at the same x.
        wide = lettering("Hyottoko 2", width)[1]
    left = (width - wide) // 2
    grid = [[0]*width for _ in range(16)]
    for i, j in ink:
        for y in range(j+1, j+4):
            for x in range(max(0, left+i-1), min(width, left+i+2)):
                grid[y][x] = 15
    for i, j in ink:
        grid[j+2][left+i] = 1
    return grid


def _serialize(grid, begin, width):
    buf = bytearray()
    for ty in (0, 8):
        for tx in range(begin, begin+width, 8):
            for row in grid[ty:ty+8]:
                buf.extend(row[x]+16*row[x+1] for x in range(tx, tx+8, 2))
    assert len(buf) == width*8
    return bytes(buf)


def plate_parts(name, width, piece_widths):
    grid = _grid(name, width)
    assert sum(piece_widths) == width
    parts = []
    x = width
    for pw in piece_widths:
        x -= pw
        parts.append(_serialize(grid, x, pw))
    return parts


def plate_specs():
    for off, (name, width) in PLATES.items():
        widths = (width-32, 32) if width > 32 else (width,)
        offsets = [off]
        if len(widths) == 2:
            offsets.append(off + widths[0]*8)
        if off==0x17ff0:  # Mr. Goemon has left-first OAM entries.
            offsets.reverse()
        yield name, width, widths, offsets
    for row in (ROOT/"translation/plates.tsv").read_text(encoding="utf8").splitlines()[1:]:
        name, parts=row.split("\t")
        offsets, sizes=zip(*(tuple(int(s,16) for s in piece.split(":")) for piece in parts.split(",")))
        widths=tuple(size//8 for size in sizes)
        yield name,sum(widths),widths,offsets

def manual_overrides():
    if not OVERRIDES.exists():
        return {}
    data = json.loads(OVERRIDES.read_text(encoding="utf8"))
    return {int(offset, 16): bytes.fromhex(pixels)
            for offset, pixels in data.get("offsets", {}).items()}


def generated_plate_writes():
    tiles={}
    for name, width, widths, offsets in plate_specs():
        for offset, data in zip(offsets,plate_parts(name,width,widths),strict=True):
            assert tiles.setdefault(offset,data)==data, (name,offset)
    return tiles


def plate_writes():
    tiles = generated_plate_writes()
    for offset, data in manual_overrides().items():
        assert offset in tiles, hex(offset)
        assert len(data) == len(tiles[offset]), (hex(offset), len(data))
        tiles[offset] = data
    return tiles
