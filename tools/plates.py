"""Court/character speaker nameplates in env_sub_chara.dat. OAM stores right sprite first."""
import json
import string
from check_rom import ROOT
from lettering import SHAPES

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

NARROW = {"E":"fe88e88f","b":"88e9999e","i":"10111111","s":"0078e117",
          "u":"00999997","a":"00e17997","r":"00bc8888"}
# Suzu has one 16px sprite. Match the other labels' mixed-case proportions:
# a 4px capital S and 3px lowercase u/z with x-height (rows 0-1 blank).
SMALL = {"S": ("78861196", 4), "u": ("00555557", 3), "z": ("00712447", 3)}
TINY = {
    "Guest":[("6888eaa6",4),("00aaaaae",4),("00eae886",4),("01f9855d",4)],
    "Bushi":[("65565556",3),("00555557",3),("00322113",2),("44655555",3),("10111111",1)],
}
CONDENSED = dict(zip(string.ascii_lowercase,
    ("00036157","44655556","00034443","11355553","00075743","12372222",
     "00355316","44655555","10111111","10111112","44556465","11111111",
     "000brlll","00065555","00025552","00655644","00355311","00034444",
     "00034216","22722221","00055557","00055552","000lllle","00055255",
     "00555316","00071247")))

DIGITS = "0123456789abcdefghijklmnopqrstuv"


def _compact_width(ch):
    if ch == " ":
        return 2
    if ch in "ilI.,'!:;":
        return 1
    if ch in "mwMW":
        return 4
    if ch in string.ascii_lowercase:
        return 3
    return 4


def _compact_rows(ch, w):
    if ch in CONDENSED and ch not in "jmw":
        return CONDENSED[ch]
    rows = [int(c, 32) for c in SHAPES[ch].ljust(8, "0")]
    out = []
    for val in rows:
        v = 0
        for x in range(w):
            a = x*5//w
            b = max(a+1, (x+1)*5//w)
            if any(val & (1 << (4-sx)) for sx in range(a, min(5, b))):
                v |= 1 << (w-1-x)
        out.append(v)
    return "".join(DIGITS[v] for v in out)


def _layout(name, width):
    ys = [0, 1, 1, 2, 3, 4, 5, 5, 6, 7]
    if width == 16:
        if name in TINY:
            return TINY[name], ys, 0 if name == "Guest" else 1
        if not all(ch in SMALL for ch in name):
            raise ValueError(name)
        return [(SMALL[ch][0], SMALL[ch][1]) for ch in name], ys, 1
    if name == "Ebisumaru":
        lay = []
        for ch in name:
            if ch in NARROW:
                lay.append((NARROW[ch], 1 if ch == "i" else 4))
            else:
                lay.append((SHAPES[ch], 5))
        return lay, ys, 1
    # Prefer the normal 5px glyphs with generous spacing, then tight spacing.
    for gap in (2, 1):
        if len(name)*5 + gap*(len(name)-1) <= width:
            return [(SHAPES[ch], 5) for ch in name], ys, gap
    compact = [(_compact_rows(ch, _compact_width(ch)), _compact_width(ch)) for ch in name]
    total = sum(w for r, w in compact)
    for gap in (2, 1, 0):
        if total + gap*(len(name)-1) <= width:
            return compact, ys, gap
    raise ValueError((name, width, total))


def _grid(name, width):
    lay, ys, gap = _layout(name, width)
    ink = {}
    x = 0
    for rows, w in lay:
        for y, j in enumerate(ys):
            v = int(rows.ljust(8, "0")[j], 32)
            for dx in range(w):
                if v & (1 << (w-dx-1)):
                    ink[x+dx, y] = 1
        x += w + gap
    left = (width-max(i for i, j in ink)-1)//2
    top = (16-len(ys))//2
    grid = [[0]*width for _ in range(16)]
    for i, j in ink:
        for y in range(top+j-1, top+j+2):
            for xx in range(max(0, left+i-1), min(width, left+i+2)):
                grid[y][xx] = 15
    for i, j in ink:
        grid[top+j][left+i] = 1
        if width > 16 and name != "Ebisumaru" and (i+1, j) not in ink and left+i+1 < width:
            grid[top+j][left+i+1] = 5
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
    if name.startswith("Hyottoko ") and name[-1].isdigit():
        # Six labels share the same left sprite.
        return [plate("No. "+name[-1],32),plate("Hyottoko",32)]
    grid = _grid(name, width)
    assert sum(piece_widths) == width
    parts = []
    x = width
    for pw in piece_widths:
        x -= pw
        parts.append(_serialize(grid, x, pw))
    return parts


def plate(name, width):
    widths = (width-32, 32) if width > 32 else (width,)
    return b"".join(plate_parts(name, width, widths))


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


def court_sign():
    # Only this location uses the two old reading sprites. Reuse their tiles
    # for the bottom letters because the original 所 is shared with other signs.
    edits = {0xd0: b"\x2c\x01", 0xd8: b"\x2c\x01", 0xe4: b"\xd8\x00"}
    for offset, letters in [(0x3b30, "COU"), (0x3930, "RT"), (0x3530, "")]:
        grid = [[0]*32 for _ in range(32)]
        if not letters:
            for y in range(11):
                for x in range(11):
                    if abs(x-5)+abs(y-5) in (1, 2, 5):
                        grid[4+y][14+x] = 15
        for j, ch in enumerate(letters):
            top = j*12 if len(letters) == 3 else 1+j*12
            for y, k in enumerate(range(8)):
                bits = int(SHAPES[ch][k], 32)
                for x in range(5):
                    if bits & (16 >> x):
                        grid[top+y][15+2*x:17+2*x] = [15]*2
        edits[offset] = bytes(row[x]+16*row[x+1] for ty in range(0, 32, 8)
            for tx in range(0, 32, 8) for row in grid[ty:ty+8] for x in range(tx, tx+8, 2))
    return edits
