"""Brush lettering for the title, menus, banners and chapter cards.

GrapeSoda is enlarged with Scale2x, which rounds the pixel corners.  The
chapter cards use it at exactly double size.  Labels that must fill a plaque go
through an eight-fold enlargement and back down to any size, so the letters
stay smooth instead of gaining uneven pixels.
"""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from fontrender import _font, PRIMARY_FONT, recommended_size

SIZE = recommended_size(PRIMARY_FONT)
HALO = 3                     # 2 px white border and 1 px black edge
EDGE, BORDER = 1, 15         # palette indices shared by both card palettes
RED = (2, 3, 4, 5, 6, 7)     # labels
PURPLE = (5, 5, 3, 2)        # first title line
GREEN = (4, 6, 8, 10)        # second title line


def _scale2x(mask):
    w, h = mask.size
    src = mask.load()
    out = Image.new("L", (w * 2, h * 2))
    dst = out.load()

    def at(x, y):
        return src[x, y] if 0 <= x < w and 0 <= y < h else 0

    for y in range(h):
        for x in range(w):
            p = at(x, y)
            up, right, left, down = at(x, y-1), at(x+1, y), at(x-1, y), at(x, y+1)
            dst[2*x, 2*y] = up if left == up != down and up != right else p
            dst[2*x+1, 2*y] = right if up == right != left and right != down else p
            dst[2*x, 2*y+1] = left if down == left != right and left != up else p
            dst[2*x+1, 2*y+1] = down if right == down != up and down != left else p
    return out


def lettering(text):
    """Return a double-size mask cropped sideways, with the full line height."""
    font = _font(PRIMARY_FONT, SIZE)
    mask = Image.new("L", (int(font.getlength(text)) + 8, SIZE * 2))
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "1"
    draw.text((4, SIZE // 2), text, font=font, fill=255)
    mask = _scale2x(mask)
    left, _, right, _ = mask.getbbox()
    return mask.crop((left, 0, right, mask.height))


def shade(mask, ramp, top, bottom):
    """Colour a mask with ramp between rows top and bottom, plus the halo."""
    border = mask.filter(ImageFilter.MaxFilter(5))
    edge = border.filter(ImageFilter.MaxFilter(3))
    m, b, e = mask.load(), border.load(), edge.load()
    grid = []
    for y in range(mask.height):
        step = (y - top) * len(ramp) // (bottom - top)
        ink = ramp[max(0, min(len(ramp) - 1, step))]
        grid.append([ink if m[x, y] else BORDER if b[x, y] else
                     EDGE if e[x, y] else 0 for x in range(mask.width)])
    return grid


# --- lettering at any size -----------------------------------------------------
CAP = 10                     # height of a GrapeSoda capital at its native size


@lru_cache(maxsize=256)
def _large(text):
    """Eight-fold smoothed mask of a line, cropped sideways, and its cap rows."""
    font = _font(PRIMARY_FONT, SIZE)
    mask = Image.new("L", (int(font.getlength(text)) + 8, SIZE * 2))
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "1"
    draw.text((4, SIZE), text, font=font, anchor="ls", fill=255)
    left, _, right, _ = mask.getbbox()
    mask = mask.crop((left - 1, 0, right + 1, mask.height))
    for _ in range(3):
        mask = _scale2x(mask)
    return mask.crop((8, 0, mask.width - 8, mask.height))


def native_width(text):
    return _large(text).width / 8


def line(text, sx, sy):
    """Return (mask, baseline row) for one line scaled by sx and sy."""
    big = _large(text)
    size = max(1, round(big.width * sx / 8)), max(1, round(big.height * sy / 8))
    mask = big.resize(size, Image.Resampling.BOX)
    return mask.point(lambda v: 255 if v >= 116 else 0), round(SIZE * sy)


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
                    (height - 2 * halo) / (len(rows) * (CAP + 3) - 3))
    return scale


def brush_mask(text, width, height, scale, halo=2):
    """Centre a label ('|' = new line) in a width x height mask."""
    out = Image.new("L", (width, height))
    rows = text.split("|")
    cap, pitch = round(CAP * scale), round((CAP + 3) * scale)
    base = (height - cap - pitch * (len(rows) - 1)) // 2 + cap
    for n, row in enumerate(rows):
        sx = min(scale, (width - 2 * halo) / native_width(row))
        mask, at = line(row, sx, scale)
        out.paste(255, ((width - mask.width) // 2, base + n * pitch - at), mask)
    return out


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
