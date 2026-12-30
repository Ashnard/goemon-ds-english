"""Layout and colouring of the brush lettering on menus, banners and cards.

The letters come from brushfont.py and are drawn at the size each place needs,
so no enlarged pixel font is involved.  stamp() paints hard-edged letters where
the palette has only the lettering's own colours; soften() blends the edges
like the original wherever the palette allows it.
"""
from functools import lru_cache
import struct

from PIL import Image, ImageFilter

import brushfont

HALO = 3                     # 2 px white border and 1 px black edge
EDGE, BORDER = 1, 15         # palette indices shared by both card palettes
RED = (2, 3, 4, 5, 6, 7)     # labels
PURPLE = (5, 5, 3, 2)        # first title line
GREEN = (4, 6, 8, 10)        # second title line
CAP = 10                     # height of a capital at scale 1
MARK = 3.5                   # room for an accent above the first line, at scale 1
UNITS = 96                   # the same height in brushfont's units


def accented(text):
    """True if the line's capitals carry marks above them."""
    return not brushfont.TALL.keys().isdisjoint(text)


@lru_cache(maxsize=512)
def line(text, sx, sy, weight=None, soft=False):
    """Return (mask, baseline row) for one line scaled by sx and sy."""
    high = CAP * sy * 100 / UNITS
    narrow = sx / sy
    if weight is None:
        # Narrowed and small lines need lighter strokes to stay open.
        weight = max(.85, min(1.2, .55 + .65 * narrow)) * (1 if high > 15 else .96)
    top = 2 + (round(high * brushfont.ACCENT / 100) if accented(text) else 0)
    size = round(brushfont.natural_width(text) * narrow * high / 100) + 8, round(high * 1.3) + 2 + top
    mask = brushfont.draw(size, brushfont.row(text, 4, top, high, narrow), weight, .3,
                          brushfont.GLYPHS | brushfont.TALL)
    if not soft:
        mask = mask.point(lambda v: 255 if v >= 120 else 0)
    left, _, right, _ = mask.getbbox()
    return mask.crop((left, 0, right, mask.height)), round(top + high * .96)


def lettering(text, scale=2.0, narrow=.9):
    """Return a card-size mask cropped sideways, with the full line height."""
    return line(text, scale * narrow, scale, 1.08, soft=True)[0]


def shade(mask, ramp, top, bottom):
    """Colour a mask with ramp between rows top and bottom, plus the halo."""
    # env_eyecatch palettes 0x1f8e0 and 0x1f900. Keep the transitions
    # within the ink's hue. Neither palette has a neutral grey ramp.
    blends = {RED: (15, 13, 12, 11, 9), PURPLE: (15, 13, 11, 7),
              GREEN: (15, 14, 12, 9)}
    tints = blends[ramp]
    # Muted colours for partial outline coverage against the pale sky.
    outline = {RED: (12, 10, 8), PURPLE: (13, 11, 7), GREEN: (14, 9, 4)}[ramp]
    border = brushfont.grow(mask, 1.75)
    edge = brushfont.grow(mask, HALO)
    m, b, e = mask.load(), border.load(), edge.load()
    grid = []
    for y in range(mask.height):
        step = (y - top) * len(ramp) // (bottom - top)
        ink = ramp[max(0, min(len(ramp) - 1, step))]
        row = []
        for x in range(mask.width):
            coverage = m[x, y]
            if coverage:
                # Bias towards solid ink to retain the narrow brush tips.
                v = ink if coverage >= 185 else tints[coverage * len(tints) // 185]
            elif b[x, y] >= 208:
                v = BORDER
            else:
                dark = e[x, y] - b[x, y]
                if dark < 40:
                    v = BORDER if b[x, y] else 0
                elif dark >= 192:
                    v = EDGE
                else:
                    v = outline[(dark - 40) * 3 // 152]
            row.append(v)
        grid.append(row)
    return grid


def native_width(text):
    """Width of a line at scale 1."""
    return brushfont.natural_width(text) * CAP / UNITS


def fit(labels, halo=2, limit=2.0, squeeze=0.75):
    """Largest shared height scale for [(text, width, height)] labels.

    A long line may be narrowed to `squeeze` of its natural proportions
    before the whole group is made smaller.
    """
    scale = limit
    for text, width, height in labels:
        rows = text.split("|")
        widest = max(native_width(r) for r in rows)
        scale = min(scale, (width - 2 * halo) / widest / squeeze,
                    (height - 2 * halo) / (len(rows) * (CAP + 3) - 3 + MARK * accented(rows[0])))
    return scale


def brush_mask(text, width, height, scale, halo=2, soft=False, weight=None):
    """Centre a label ('|' = new line) in a width x height mask."""
    out = Image.new("L", (width, height))
    rows = text.split("|")
    mark = MARK * accented(rows[0])
    if mark:
        scale = min(scale, height / (len(rows) * (CAP + 3) - 3 + mark))
    cap, pitch = round(CAP * scale), round((CAP + 3) * scale)
    base = (height - cap - pitch * (len(rows) - 1)) // 2 + cap
    if mark:                 # lower the text only as far as its accent needs
        base = max(base, min(cap + round(mark * scale) + halo, height - pitch * (len(rows) - 1) - halo))
    for n, row in enumerate(rows):
        sx = min(scale, (width - 2 * halo) / native_width(row))
        mask, at = line(row, sx, scale, weight, soft)
        out.paste(mask, ((width - mask.width) // 2, base + n * pitch - at), mask)
    return out


def menu_mask(text, width, height, scale, halo=1, weight=None):
    """Recover linear coverage from brush_mask's self-masked paste.

    Favor solid ink on the small menu labels so thin stems survive.
    """
    mask = brush_mask(text, width, height, scale, halo, soft=True, weight=weight)
    return mask.point([round(255 * (v / 255) ** .40) for v in range(256)])


def paint_menu(grid, mask, ramp, x=0, y=0):
    """Blend through a shared palette ramp, including dimmed button states."""
    levels = {v: i for i, v in enumerate(ramp)}
    px = mask.load()
    for j in range(mask.height):
        row = grid[y+j]
        for i in range(mask.width):
            a = px[i, j]
            if a:
                start = levels.get(row[x+i], 0)
                row[x+i] = ramp[start + round((len(ramp)-1-start)*a/255)]


def grown(mask, n):
    """Grow a mask by n pixels with rounded corners."""
    for step in range(n):
        if step % 2:
            wide, tall = Image.new("L", mask.size), mask.load()
            put = wide.load()
            for y in range(mask.height):
                for x in range(mask.width):
                    if (tall[x, y] or x and tall[x-1, y] or y and tall[x, y-1]
                            or x + 1 < mask.width and tall[x+1, y]
                            or y + 1 < mask.height and tall[x, y+1]):
                        put[x, y] = 255
            mask = wide
        else:
            mask = mask.filter(ImageFilter.MaxFilter(3))
    return mask


def stamp(grid, mask, ink, rims=(), x=0, y=0):
    """Paint mask on grid at (x, y).  ink is an index or a function of the row;
    rims are (index, thickness) pairs from the lettering outwards."""
    layers = [(grown(mask, sum(n for _, n in rims[:k + 1])), index)
              for k, (index, _) in enumerate(rims)]
    for layer, value in [*reversed(layers), (mask, ink)]:
        px = layer.load()
        for j in range(layer.height):
            if not 0 <= y + j < len(grid):
                continue
            v = value(j) if callable(value) else value
            for i in range(layer.width):
                if px[i, j] and 0 <= x + i < len(grid[0]):
                    grid[y + j][x + i] = v


def palette(data, offset):
    """The sixteen colours stored at offset as (r, g, b)."""
    return [tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10))
            for c in struct.unpack_from("<16H", data, offset)]


def soften(grid, mask, ink, rim, thick, colours, x=0, y=0):
    """Paint a soft-edged mask and its rim on grid, matching blended edges to
    the palette.  Index 0 stays transparent, so edges against it are crisp."""
    edge = brushfont.grow(mask, thick).load()
    core = mask.load()
    found = {}
    mix = lambda a, b, t: tuple(p + (q - p) * t / 255 for p, q in zip(a, b))
    for j in range(mask.height):
        for i in range(mask.width):
            a, b = edge[i, j], core[i, j]
            if not a or not (0 <= y + j < len(grid) and 0 <= x + i < len(grid[0])):
                continue
            under = grid[y + j][x + i]
            if not under and a < 128:
                continue
            index = ink(j) if callable(ink) else ink
            colour = mix(colours[under or rim], colours[rim], a)
            colour = mix(colour, colours[index], b)
            if colour not in found:
                found[colour] = min(range(1, 16), key=lambda k: sum(
                    (p - q) ** 2 for p, q in zip(colour, colours[k])))
            grid[y + j][x + i] = found[colour]
