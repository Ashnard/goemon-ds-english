"""Location signs (env_sub_ko04f.dat) and town signs (env_sub_ko05f.dat) in one style.

Every sign letters its name as stacked white brush capitals (brushfont.py) on
the black board, like the original vertical Japanese.  During dialogue the text
box covers the lower third of the location signs, so names are fitted into the
part above it; the longest use small pixel capitals.  A name with '|' uses two
columns (left column first), split where the Japanese compound splits
(HAKONE|GATE, NIHON|BASHI). A name that appears on both kinds of sign uses the
same split on both.

Location signs (file 1007): 96 OAM groups at 0..0x1a30, 8-byte records
(s16 x, s16 y, u16 tile, u16 shape << 14 | size << 6 | 4, or | 5 on the last
record of a group). Records with x == 0 and tile 0x48 or 0x58 are the board
frame and stay. The other records of a group are re-pointed at new lettering
cells: 16x32 cells for one column, 32x32 for two; spare records show the
blank tile. Tiles are 32-byte units from 0x1a30; the whole tile area (4057
tiles) is resident, so cells are allocated freely around the frame tiles.

Town signs (file 1009): seven 32x64 sprites, one per town, at tile 0x20 * n
(env_sub_ko05c.dat cells); the eighth cell points past the file and is unused.
Each keeps its white frame; the black interior is repainted.

    python -X utf8 tools/signs.py preview    # work/signs/*.png, original | English
"""
import struct
import sys

from check_rom import ROOT
from cardstyle import CAP, line
from pottery import decode_sprite, encode_sprite

LOCATIONS, TOWNS = 1007, 1009
FIRST = 0x1a30                  # first tile of env_sub_ko04f.dat
FRAME_TILES = (0x48, 0x68)      # board frame tiles, never reused
TOWN_COUNT = 7
PITCH = 7, 14                   # smallest and largest distance between rows
GAP = 1.5                       # space between two letters
MARKED = 1.3                    # rows taken by a capital with an accent
SHORT = {"'": 0, " ": .6} | dict.fromkeys("ÁÉÍÓÚÑ", MARKED)   # an apostrophe sits beside its letter
COLUMN = 13                     # distance between the two column centres
SMALL = 9                       # rows closer than this use the pixel capitals
# 5x6 capitals for the long names: brush letters blur together at this size.
PIXELS = {ch: rows.split("/") for ch, rows in (
    ("A", ".###./#...#/#...#/#####/#...#/#...#"), ("B", "####./#...#/####./#...#/#...#/####."),
    ("C", ".####/#..../#..../#..../#..../.####"), ("D", "####./#...#/#...#/#...#/#...#/####."),
    ("W", "#...#/#...#/#...#/#.#.#/##.##/#...#"), ("E", "#####/#..../####./#..../#..../#####"),
    ("F", "#####/#..../####./#..../#..../#...."), ("G", ".####/#..../#..../#..##/#...#/.####"),
    ("H", "#...#/#...#/#####/#...#/#...#/#...#"), ("I", "###/.#./.#./.#./.#./###"),
    ("J", "..###/...#./...#./...#./#..#./.##.."), ("K", "#...#/#..#./###../#..#./#...#/#...#"),
    ("L", "#..../#..../#..../#..../#..../#####"), ("M", "#...#/##.##/#.#.#/#...#/#...#/#...#"),
    ("N", "#...#/##..#/#.#.#/#..##/#...#/#...#"), ("O", ".###./#...#/#...#/#...#/#...#/.###."),
    ("P", "####./#...#/#...#/####./#..../#...."), ("R", "####./#...#/#...#/####./#..#./#...#"),
    ("S", ".####/#..../.###./....#/....#/####."), ("T", "#####/..#../..#../..#../..#../..#.."),
    ("U", "#...#/#...#/#...#/#...#/#...#/.###."), ("V", "#...#/#...#/#...#/#...#/.#.#./..#.."),
    ("Y", "#...#/#...#/.#.#./..#../..#../..#.."), ("'", "#/#"))}
for _new, _plain in zip("ÁÉÍÓÚÑ", "AEIOUN"):
    PIXELS[_new] = [".##.#", "#..#."] + PIXELS[_plain] if _new == "Ñ" else [
        "...#."[-len(PIXELS[_plain][0]):], "..#.."[-len(PIXELS[_plain][0]):]] + PIXELS[_plain]
VISIBLE = 61                    # part of a location sign above the dialogue box
INK, PAPER = 15, 1              # white lettering on the black board


def names(path):
    rows = (ROOT / path).read_text(encoding="utf8").splitlines()[1:]
    out = []
    for n, row in enumerate(rows):
        cols = row.split("\t")
        assert int(cols[0]) == n, row
        out.append(cols[-1])
    return out


# --- lettering -----------------------------------------------------------------
def layout(name, limit):
    """Rows of a name as [(column, char, position in rows)], the number of rows
    and the row pitch that fits them in limit pixels."""
    rows, longest = [], 0
    for c, word in enumerate(name.split("|")):
        at = 0
        for ch in word:
            if ch == "'":
                rows.append((c, ch, at - 1))
            elif ch != " ":
                rows.append((c, ch, at))
            at += SHORT.get(ch, 1)
        longest = max(longest, at)
    return rows, longest, max(PITCH[0], min(PITCH[1], (limit + GAP) / longest))


def brush(ch, cap, wide):
    """A brush capital `cap` pixels tall and at most `wide` pixels across."""
    scale = cap / CAP
    while True:
        mask, _ = line(ch, scale, cap / CAP, 1.15)
        mask = mask.crop(mask.getbbox())
        if mask.width <= wide:
            break
        scale *= .96
    cap *= max(1, SHORT.get(ch, 1))
    if ch != "'" and mask.height > cap:
        mask = mask.resize((mask.width, round(cap)))
    px = mask.load()
    return [[px[x, y] >= 128 for x in range(mask.width)] for y in range(mask.height)]


def letter_sign(grid, name, box, visible):
    """Draw `name` in box=(x0, y0, x1, y1) of grid; returns the ink box.  Names
    are centred in the upper `visible` pixels, above the dialogue box."""
    x0, y0, x1, y1 = box
    rows, longest, pitch = layout(name, visible)
    columns = name.count("|") + 1
    height = round(longest * pitch - GAP)
    assert columns <= 2 and height <= visible + 1, f"{name}: too long for its sign"
    top = y0 + max(0, (visible - height) // 2)
    mid = (x0 + x1) / 2
    centres = [mid] if columns == 1 else [mid - COLUMN / 2, mid + COLUMN / 2]
    wide = 15 if columns == 1 else COLUMN - 2
    cap = pitch - GAP
    ink = [x1, y1, x0, y0]
    for c, ch, at in rows:
        if pitch < SMALL:
            shape = [[dot == "#" for dot in row] for row in PIXELS[ch]]
        else:
            shape = brush(ch, cap, wide)
        ox, oy = round(centres[c] - len(shape[0]) / 2), top + round(at * pitch)
        if ch == "'":
            ox = right + 1
        right = ox + len(shape[0])
        for y, row in enumerate(shape, oy):
            for x, dot in enumerate(row, ox):
                if dot:
                    assert x0 <= x < x1 and y0 <= y < y1, (name, ch)
                    grid[y][x] = INK
                    ink = [min(ink[0], x), min(ink[1], y), max(ink[2], x + 1), max(ink[3], y + 1)]
    return ink


# --- location signs --------------------------------------------------------------
def groups(d):
    out, cur = [], []
    for p in range(0, FIRST, 8):
        x, y, t, s = struct.unpack_from("<hhHH", d, p)
        cur.append((p, x, y, t, s))
        if s & 0xf == 5:
            out.append(cur)
            cur = []
    assert not cur and len(out) == 96
    return out


def is_frame(entry):
    p, x, y, t, s = entry
    return x == 0 and t in (0x48, 0x58)


def board_box(group):
    """Black interior of the board drawn by the group's frame records."""
    bottom = max(y for p, x, y, t, s in group if is_frame((p, x, y, t, s))) + 32
    # Frame lines sit at x 2 and 29 (gaps at 3 and 28), so the black runs
    # over x 4..27 and from y 2 to 2 px above the frame's bottom edge.
    return 4, 4, 28, bottom - 4


def locations(d):
    labels = names("translation/locations.tsv")
    tiles_total = (len(d) - FIRST) // 32
    yield FIRST, bytes(512)                     # tiles 0-15: the blank cell
    cursor = 16
    cells = {}

    def allocate(data):
        nonlocal cursor
        if not any(data):
            return 0
        if data in cells:
            return cells[data]
        n = len(data) // 32
        if cursor < FRAME_TILES[1] and cursor + n > FRAME_TILES[0]:
            cursor = FRAME_TILES[1]
        assert cursor + n <= tiles_total, "location sign tiles full"
        cells[data] = at = cursor
        cursor += n
        return at

    out = []
    for group, name in zip(groups(d), labels):
        x0, y0, x1, y1 = board_box(group)
        canvas = [[0] * 32 for _ in range(y1 + 8)]
        ix0, iy0, ix1, iy1 = letter_sign(canvas, name, (x0, y0, x1, y1), VISIBLE)
        two = "|" in name
        cw, cx = (32, 0) if two else (16, 8)
        assert two or (cx <= ix0 and ix1 <= cx + cw), name
        free = [e for e in group if not is_frame(e)]
        rows = (iy1 - iy0 + 31) // 32
        assert rows <= len(free), f"{name}: needs {rows} cells, sign has {len(free)} records"
        for k, (p, x, y, t, s) in enumerate(free):
            if k < rows:
                top = iy0 + 32 * k
                part = [row[cx:cx + cw] for row in canvas[top:top + 32]]
                part += [[0] * cw for _ in range(32 - len(part))]
                tile = allocate(encode_sprite(part))
                shape = 0x0084 if two else 0x8084            # 32x32 or 16x32
                out.append((p, struct.pack("<hhHH", cx, top, tile, shape | (s & 0x0f00) | 4)))
                if tile:
                    out.append((FIRST + 32 * tile, encode_sprite(part)))
            else:
                out.append((p + 4, struct.pack("<H", 0)))   # spare record: blank
    for off, data in out:
        yield off, data


# --- town signs ------------------------------------------------------------------
def towns(d):
    labels = names("translation/towns.tsv")
    assert len(labels) == TOWN_COUNT
    for n, name in enumerate(labels):
        off = 32 * 0x20 * n
        g = decode_sprite(d, off, 32, 64)
        assert g[1][1] == 15 and g[62][30] == 15, "town sign frame moved"
        for y in range(2, 62):
            for x in range(2, 30):
                g[y][x] = PAPER
        for row in g:            # the readings cut into the right frame line: mirror the left
            row[30], row[31] = row[1], row[0]
        g[62], g[63] = g[1][:], g[0][:]
        letter_sign(g, name, (3, 4, 29, 62), 56)
        yield off, encode_sprite(g)


def writes(files):
    out = {}
    for off, data in locations(files[LOCATIONS]):
        assert out.setdefault((LOCATIONS, off), data) == data
    for off, data in towns(files[TOWNS]):
        out[(TOWNS, off)] = data
    return out


# --- preview -------------------------------------------------------------------
def compose(d, group):
    """The sign as the game draws it: later records first, earlier on top."""
    sizes = {(0, 1): (16, 16), (0, 2): (32, 32), (2, 2): (16, 32)}
    canvas = [[0] * 40 for _ in range(124)]
    for p, x, y, t, s in reversed(group):
        w, h = sizes[(s >> 14, (s >> 6) & 3)]
        g = decode_sprite(d, FIRST + 32 * t, w, h)
        for j in range(h):
            for i in range(w):
                if g[j][i] and 0 <= y + j + 2 < 124 and 0 <= x + i + 4 < 40:
                    canvas[y + j + 2][x + i + 4] = g[j][i]
    return canvas


def preview(out_dir=ROOT / "work/signs"):
    from ndspy.rom import NintendoDSRom
    from PIL import Image, ImageDraw
    out_dir.mkdir(parents=True, exist_ok=True)
    files = NintendoDSRom.fromFile(str(ROOT / "rom/goemon.nds")).files
    new = {k: bytearray(files[k]) for k in (LOCATIONS, TOWNS)}
    for (k, off), data in writes(files).items():
        new[k][off:off + len(data)] = data
    pal = [(150, 80, 150)] + [(v * 17,) * 3 for v in range(1, 16)]   # magenta = transparent

    def img(grid, z=3):
        h, w = len(grid), len(grid[0])
        im = Image.new("RGB", (w, h))
        im.putdata([pal[v] for row in grid for v in row])
        return im.resize((w * z, h * z), Image.NEAREST)

    labels = names("translation/locations.tsv")
    old, built = groups(files[LOCATIONS]), groups(new[LOCATIONS])
    per = 12
    for page in range(0, 96, 24):
        sheet = Image.new("RGB", (per * 2 * 126, 2 * (124 * 3 + 16)), (60, 20, 60))
        draw = ImageDraw.Draw(sheet)
        for k, i in enumerate(range(page, page + 24)):
            r, c = divmod(k, per)
            X, Y = c * 2 * 126, r * (124 * 3 + 16)
            draw.text((X, Y), f"{i} {labels[i]}", fill=(255, 255, 0))
            sheet.paste(img(compose(files[LOCATIONS], old[i])), (X, Y + 14))
            sheet.paste(img(compose(new[LOCATIONS], built[i])), (X + 124, Y + 14))
        sheet.save(out_dir / f"locations{page // 24}.png")
    sheet = Image.new("RGB", (TOWN_COUNT * 2 * 104, 64 * 3 + 8), (60, 20, 60))
    for n in range(TOWN_COUNT):
        off = 32 * 0x20 * n
        sheet.paste(img(decode_sprite(files[TOWNS], off, 32, 64)), (n * 208, 4))
        sheet.paste(img(decode_sprite(new[TOWNS], off, 32, 64)), (n * 208 + 100, 4))
    sheet.save(out_dir / "towns.png")
    print("wrote", out_dir)


if __name__ == "__main__":
    if sys.argv[1:] == ["preview"]:
        preview()
    else:
        print(__doc__)
