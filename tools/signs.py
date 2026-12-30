"""Location signs (env_sub_ko04f.dat) and town signs (env_sub_ko05f.dat) in one style.

Location boards face horizontally, anchored at the original top right.
File 1007 has 96 sprite groups before 0x1a30. Each 8-byte record holds
s16 x, s16 y, u16 tile, u16 attributes (low nibble 5 ends the group).
Tile indices are in 32-byte units. Frame and ink share the same sprites.
Town signs use seven 64x32 sprites. File 1008 holds their cell records,
file 1009 the corresponding tiles (32 per sign) and two palettes.

    python -X utf8 tools/signs.py preview    # work/signs/*.png, original | Spanish
"""
import struct
import sys

from PIL import Image

from check_rom import ROOT
from cardstyle import line
from pottery import decode_sprite, encode_sprite

LOCATIONS, TOWNS = 1007, 1009
FIRST = 0x1a30                  # first tile of env_sub_ko04f.dat
MAX_WIDTH = 96
TOWN_COUNT = 7
TOWN_CELLS = 1008
# Menu task 0x14 places seven centres at (20 + 36*n, 48) and lifts
# the selection by 12 pixels. Wrap after YUI in left/right input order.
# Keep inside the screen mask (x=4..251) and clear the location board.
TOWN_RIGHT = (59, 119, 150, 53, 119, 185, 251)
TOWN_LIMIT = (54, 58, 29, 64, 64, 64, 64)
RIGHT = 30                     # original right border at x=29 (inclusive)
INK, PAPER = 15, 1
# Both sign palettes run from the board colour to the brush colour.
# Boost contrast around the old 120 cutoff so thin strokes stay legible
# in the dimmed town menu too. Index zero is reserved for transparency.
SHADES = tuple(round(PAPER + (INK - PAPER) * max(0, min(1, (a - 28) / 184)))
               for a in range(256))


def names(path):
    rows = (ROOT / path).read_text(encoding="utf8").splitlines()[1:]
    out = []
    for n, row in enumerate(rows):
        cols = row.split("\t")
        assert int(cols[0]) == n, row
        out.append(cols[-1])
    return out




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


def ink_box(mask):
    """Keep the original layout bounds, ignoring faint edge pixels."""
    return mask.point(lambda v: 255 if v >= 120 else 0).getbbox()


def sign_mask(text, sx, sy):
    mask = line(text, sx, sy, soft=True)[0]
    left, _, right, _ = ink_box(mask)
    return mask.crop((left, 0, right, mask.height))


def town_line(name, limit):
    """Keep a clear pixel between letters even on the eight-letter signs."""
    for sx in range(95, 37, -2):
        letters = [sign_mask(ch, sx / 100, 1.1) for ch in name]
        width = sum(m.width + 1 for m in letters) - 1
        if width <= limit - 8:
            mask = Image.new("L", (width, letters[0].height))
            x = 0
            for letter in letters:
                mask.paste(letter, (x, 0))
                x += letter.width + 1
            return mask.crop(ink_box(mask))
    raise ValueError(f"Town name too wide: {name}")


def horizontal_board(name, limit=MAX_WIDTH):
    """Make a black board with the original transparent one-pixel inset."""
    def render(text, scale):
        mask = sign_mask(text, scale * .86, scale)
        return mask.crop(ink_box(mask))

    masks = [render(name.replace("|", " "), 1.25)]
    if limit <= 64 and masks[0].width > limit - 12:
        masks = [town_line(name, limit)]
    elif masks[0].width > limit - 12 or masks[0].height > 18:
        # Accented capitals need headroom above both the baseline and the
        # second line. Check the actual ink before accepting a scale.
        for scale in (1.0, .95, .9, .85):
            masks = [render(word, scale) for word in name.split("|")]
            if (max(m.width for m in masks) <= limit - 12 and
                    sum(m.height for m in masks) <= (24 if len(masks)==2 else 18)):
                break
    width = min(limit, max(m.width for m in masks) + 12)
    assert max(m.width for m in masks) <= width - 8, name
    height = 24 if len(masks) == 1 else 32
    ink_height = sum(m.height for m in masks) + 2 * (len(masks) - 1)
    assert width <= limit and ink_height <= height - 6, name
    grid = [[0] * width for _ in range(32)]
    for y in range(height):
        for x in range(width):
            if min(x, y, width - x - 1, height - y - 1) != 1:
                grid[y][x] = PAPER
    top = (height - ink_height) // 2
    for mask in masks:
        left = (width - mask.width) // 2
        for y in range(mask.height):
            for x in range(mask.width):
                grid[top + y][left + x] = SHADES[mask.getpixel((x, y))]
        top += mask.height + 2
    return grid


def locations(d):
    labels = names("translation/locations.tsv")
    tiles_total = (len(d) - FIRST) // 32
    yield FIRST, bytes(512)                     # tiles 0-15: the blank cell
    cursor = 16
    for group, name in zip(groups(d), labels, strict=True):
        grid = horizontal_board(name)
        width = len(grid[0])
        assert width <= 32 * len(group)
        for i, (p, _, _, _, flags) in enumerate(group):
            start = i * 32
            tile = 0
            shape = 0x0080
            if start < width:
                w = 16 if width - start <= 16 else 32
                shape = 0x8080 if w == 16 else 0x0080
                part = [row[start:start + w] for row in grid]
                data = encode_sprite([row + [0] * (w - len(row)) for row in part])
                tile = cursor
                cursor += len(data) // 32
                assert cursor <= tiles_total, "location sign tiles full"
                yield FIRST + tile * 32, data
            x = RIGHT - width + start if tile else 0
            yield p, struct.pack("<hhHH", x, 0, tile, shape | (flags & 0x0f0f))


# --- town signs ------------------------------------------------------------------
def towns(cells, tiles):
    labels = names("translation/towns.tsv")
    assert len(labels) == TOWN_COUNT
    for n, name in enumerate(labels):
        tile = 32 * n
        assert struct.unpack_from("<hhHH", cells, n * 8) == (-16, -32, tile, 0x80c5)
        assert len(tiles) >= (tile + 32) * 32
        x = TOWN_RIGHT[n] - 64 - (20 + 36 * n)
        y = (15 if n < 3 else 53) - 48
        yield (TOWN_CELLS, n * 8), struct.pack("<hhHH", x, y, tile, 0x40c5)
        board = horizontal_board(name, TOWN_LIMIT[n])
        left = TOWN_RIGHT[n] - len(board[0])
        assert 4 <= left and TOWN_RIGHT[n] <= 252, name
        if n not in (0, 3):
            assert left >= TOWN_RIGHT[n-1] + 2, name
        padded = [[0] * (64 - len(row)) + row for row in board]
        yield (TOWNS, tile * 32), encode_sprite(padded)


def writes(files):
    out = {}
    for off, data in locations(files[LOCATIONS]):
        assert out.setdefault((LOCATIONS, off), data) == data
    out.update(towns(files[TOWN_CELLS], files[TOWNS]))
    return out


# --- preview -------------------------------------------------------------------
def compose(d, group, horizontal=False):
    """The sign as the game draws it: later records first, earlier on top."""
    sizes = {(0, 1): (16, 16), (0, 2): (32, 32), (2, 2): (16, 32)}
    width, height, dx = (MAX_WIDTH + 8, 36, MAX_WIDTH + 4 - RIGHT) if horizontal else (40, 124, 4)
    canvas = [[0] * width for _ in range(height)]
    for p, x, y, t, s in reversed(group):
        w, h = sizes[(s >> 14, (s >> 6) & 3)]
        g = decode_sprite(d, FIRST + 32 * t, w, h)
        for j in range(h):
            for i in range(w):
                if g[j][i] and 0 <= y + j + 2 < height and 0 <= x + i + dx < width:
                    canvas[y + j + 2][x + i + dx] = g[j][i]
    return canvas


def preview(out_dir=ROOT / "work/signs"):
    from ndspy.rom import NintendoDSRom
    from PIL import ImageDraw
    out_dir.mkdir(parents=True, exist_ok=True)
    files = NintendoDSRom.fromFile(str(ROOT / "rom/goemon.nds")).files
    new = {k: bytearray(files[k]) for k in (LOCATIONS, TOWN_CELLS, TOWNS)}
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
    per = 6
    for page in range(0, 96, 24):
        sheet = Image.new("RGB", (per * 300, 4 * 270), (60, 20, 60))
        draw = ImageDraw.Draw(sheet)
        for k, i in enumerate(range(page, page + 24)):
            r, c = divmod(k, per)
            X, Y = c * 300, r * 270
            draw.text((X, Y), f"{i} {labels[i]}", fill=(255, 255, 0))
            sheet.paste(img(compose(files[LOCATIONS], old[i]), 2), (X, Y + 14))
            # Verify the sprite positions and tile data across every seam.
            decoded = compose(new[LOCATIONS], built[i], horizontal=True)
            expected = horizontal_board(labels[i])
            pad = MAX_WIDTH + 4 - len(expected[0])
            assert decoded[2:34] == [[0] * pad + row + [0] * 4 for row in expected], labels[i]
            sheet.paste(img(decoded, 2), (X + 84, Y + 14))
        sheet.save(out_dir / f"locations{page // 24}.png")
    sheet = Image.new("RGB", (TOWN_COUNT * 204, 304), (60, 20, 60))
    for n, name in enumerate(names("translation/towns.tsv")):
        x, y, tile, flags = struct.unpack_from("<hhHH", new[TOWN_CELLS], n * 8)
        assert (tile, flags) == (32 * n, 0x40c5), name
        assert 20 + 36 * n + x + 64 == TOWN_RIGHT[n] and y + 48 >= 12
        off = 32 * tile
        decoded = decode_sprite(new[TOWNS], off, 64, 32)
        expected = horizontal_board(name, TOWN_LIMIT[n])
        assert decoded == [[0] * (64 - len(row)) + row for row in expected], name
        sheet.paste(img(decode_sprite(files[TOWNS], off, 32, 64)), (n * 204 + 54, 4))
        sheet.paste(img(decoded), (n * 204 + 6, 204))
    sheet.save(out_dir / "towns.png")
    print("wrote", out_dir)


if __name__ == "__main__":
    if sys.argv[1:] == ["preview"]:
        preview()
    else:
        print(__doc__)
