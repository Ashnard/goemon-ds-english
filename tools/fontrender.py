"""Render replacement text graphics with the project's pixel TTF fonts.

GrapeSoda is the primary display face chosen to match the game's chunky
original graphics lettering.  It is used at sizes where its pixel glyphs stay
clean; Comicoro is the secondary fallback for larger boxes, and Microserif at
10 px is used for small label boxes.  All rendering is binary (no
antialiasing) and goes through the integer pixel grid used by the original
4bpp graphics.
"""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
PRIMARY_FONT = "GrapeSoda.ttf"
FALLBACK_FONT = "Comicoro.ttf"
SMALL_FONT = "Microserif.ttf"
DEFAULT_FONT = PRIMARY_FONT
MIN_FONT_SIZE = 14
SMALL_FONT_SIZE = 10
SMALL_ROW_HEIGHT = 32

# Pixel-perfect 1x font sizes inferred from each TTF's glyph grid (and the
# official size listings where they match the file).  Rendering at another
# size distorts these monochrome outlines.
RECOMMENDED_SIZES = {
    "04B_03__.TTF": 8,
    "Attomic.ttf": 14,
    "BlockyPixel.ttf": 12,
    "BlockyPixelB.ttf": 12,
    "BoldPixels.ttf": 16,
    "Bonefish.ttf": 16,
    "CannedPixels.ttf": 10,
    "ChibiMono.ttf": 11,
    "Comicoro.ttf": 16,
    "GrapeSoda.ttf": 16,
    "ImpactfulBits.ttf": 13,
    "MicroPixel.ttf": 9,
    "Microserif.ttf": 10,
    "monogram-extended-italic.ttf": 16,
    "monogram-extended.ttf": 16,
    "monogram.ttf": 16,
    "NanoBits.ttf": 10,
    "NanoPlus.ttf": 13,
    "NanoSquare.ttf": 9,
    "NanoSquareO.ttf": 11,
    "NarrowPixel.ttf": 15,
    "Piacevoli.ttf": 16,
    "PixelSans.ttf": 11,
    "Poco.ttf": 10,
    "QuestSquare.ttf": 15,
    "RetroSans.ttf": 17,
    "RoyaltyMono.ttf": 14,
    "RuneMono.ttf": 12,
    "ScrollPixel.ttf": 11,
    "Superwide.ttf": 10,
}


def recommended_size(font=None):
    return RECOMMENDED_SIZES.get(font or DEFAULT_FONT, 16)


@lru_cache(maxsize=256)
def _font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), size)


def _line_bbox(line, font):
    if not line:
        return None
    box = font.getbbox(line)
    if not box or box[2] <= box[0] or box[3] <= box[1]:
        return None
    return box


def line_mask(text, size, font=None):
    """Return a crisp binary PIL mask cropped to its ink box, or None."""
    name = font or DEFAULT_FONT
    pil_font = _font(name, size)
    box = _line_bbox(text, pil_font)
    if box is None:
        return None
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    mask = Image.new("L", (bw, bh), 0)
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "1"
    draw.text((-x0, -y0), text, font=pil_font, fill=255)
    return mask, bw, bh


def _fit_size(lines, max_w, max_h, outline, font_name, max_size=None):
    """Largest integer font size fitting every line in max_w x max_h, or 0."""
    best = 0
    lo = 4
    hi = max(8, max(max_w, max_h) * 2)
    if max_size is not None:
        hi = min(hi, max_size)
    while lo <= hi:
        mid = (lo + hi) // 2
        font = _font(font_name, mid)
        ok = True
        for line in lines:
            box = _line_bbox(line, font)
            if box is None:
                continue
            ink_w = box[2] - box[0] + 2 * outline
            ink_h = box[3] - box[1] + 2 * outline
            if ink_w > max_w or ink_h > max_h:
                ok = False
                break
        if ok:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def _measure(lines, size, outline, font_name):
    font = _font(font_name, size)
    max_w = max_h = 0
    for line in lines:
        box = _line_bbox(line, font)
        if box is None:
            continue
        max_w = max(max_w, box[2] - box[0] + 2 * outline)
        max_h = max(max_h, box[3] - box[1] + 2 * outline)
    return max_w, max_h


def _small_fits(max_size):
    return max_size is None or max_size >= SMALL_FONT_SIZE


# Faces tried, in order, when a caller names none.  Each is drawn only at its
# native size or an exact multiple: any other size distorts the glyph grid
# (FILE read as FZLE, KUNAI as RUMAI).
AUTO_FONTS = (PRIMARY_FONT, SMALL_FONT, "04B_03__.TTF", "NanoBits.ttf")
NATIVE_ONLY = {SMALL_FONT, "04B_03__.TTF", "NanoBits.ttf"}


def _native_fit(lines, max_w, max_h, outline, font_name, max_size=None):
    """Largest native multiple of font_name that fits, or 0."""
    native = recommended_size(font_name)
    # Only GrapeSoda survives enlargement with an outline; the small faces
    # turn blocky or doubled, so they stay at 1x.
    top = 1 if font_name in NATIVE_ONLY else 8
    for k in range(top, 0, -1):
        size = native * k
        if max_size is not None and size > max_size:
            continue
        w, h = _measure(lines, size, outline, font_name)
        if w <= max_w and h <= max_h:
            return size
    return 0


def _best(fits):
    """fits: [(font, size)] in AUTO_FONTS order, size 0 for no fit.  The first
    face that fits wins, so GrapeSoda is kept wherever it fits at all."""
    for name, size in fits:
        if size:
            return name, size
    return None


def choose_font(lines, max_w, max_h, outline=0, font=None, max_size=None):
    """Choose a face and a size that is a whole multiple of its native size.

    With no font named, the first face of AUTO_FONTS that fits is used.
    """
    names = (font,) if font else AUTO_FONTS
    pick = _best([(n, _native_fit(lines, max_w, max_h, outline, n, max_size))
                  for n in names])
    if pick:
        return pick
    # Nothing fits whole: keep the smallest face at native size and let the
    # caller clip, rather than distort it.
    name = font or AUTO_FONTS[-1]
    return name, recommended_size(name)


def fit_line_mask(text, max_w, max_h, font=None, max_size=None):
    """Return the largest crisp line mask fitting max_w x max_h."""
    chosen_font, size = choose_font([text], max_w, max_h, 0, font, max_size)
    return line_mask(text, size or 4, chosen_font)


@lru_cache(maxsize=4096)
def _bitmap_cached(text, width, height, fg, rim, bg, scale, font, pad, fixed_size):
    lines = text.split("|")
    margin = (2 if rim else 0) + pad
    outline = 1 if rim else 0
    grid = [[bg] * width for _ in range(height)]
    if not text.strip():
        return tuple(tuple(row) for row in grid)
    row_h = height // len(lines)
    avail_w = width - 2 * margin
    avail_h = row_h - 2 * margin
    if fixed_size is not None:
        chosen_font, size = font or DEFAULT_FONT, fixed_size
    else:
        chosen_font, size = choose_font(lines, avail_w, avail_h, outline, font)
    pil_font = _font(chosen_font, size)
    for li, line in enumerate(lines):
        if not line.strip():
            continue
        box = _line_bbox(line, pil_font)
        if box is None:
            continue
        x0, y0, x1, y1 = box
        bw, bh = x1 - x0, y1 - y0
        mask = Image.new("L", (bw, bh), 0)
        draw = ImageDraw.Draw(mask)
        draw.fontmode = "1"
        draw.text((-x0, -y0), line, font=pil_font, fill=255)
        ox = (width - bw) // 2
        oy = li * row_h + (row_h - bh) // 2
        mp = mask.load()
        points = [(x, y) for y in range(bh) for x in range(bw) if mp[x, y]]
        if rim:
            # Outline every stroke edge, including inside enclosed counters
            # (the holes in A, p, o, etc.).
            for x, y in points:
                gx, gy = ox + x, oy + y
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        xx, yy = gx + dx, gy + dy
                        if (0 <= xx < width and 0 <= yy < height
                                and grid[yy][xx] != fg):
                            grid[yy][xx] = rim
        for x, y in points:
            gx, gy = ox + x, oy + y
            if 0 <= gx < width and 0 <= gy < height:
                grid[gy][gx] = fg
    return tuple(tuple(row) for row in grid)


def bitmap(text, width, height, fg=1, rim=15, bg=0, scale=2, font=None, pad=0,
           size=None):
    grid = _bitmap_cached(text, width, height, fg, rim, bg, scale, font, pad, size)
    return [list(row) for row in grid]


def group_font(items):
    """One face and size for labels shown together.

    items: (text, width, height, rim, pad) as passed to bitmap().  Every face
    of AUTO_FONTS is sized to the largest native multiple that fits all items;
    the first that fits is used, so labels on one screen share a face and size.
    """
    fits = []
    for name in AUTO_FONTS:
        sizes = []
        for text, width, height, rim, pad in items:
            if not text.strip() or text == "-":
                continue
            lines = text.split("|")
            margin = (2 if rim else 0) + pad
            outline = 1 if rim else 0
            sizes.append(_native_fit(lines, width - 2*margin,
                                     height // len(lines) - 2*margin, outline, name))
        fits.append((name, min(sizes) if sizes else 0))
    return _best(fits) or (AUTO_FONTS[-1], recommended_size(AUTO_FONTS[-1]))
