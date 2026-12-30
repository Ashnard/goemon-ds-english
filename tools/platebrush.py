"""Compact brush lettering for 16-pixel-high portrait sprites."""
from functools import lru_cache
from PIL import Image, ImageFilter
import brushfont
import platefont


def hinted(name, width):
    """Snap narrow stems and counters to the pixel grid before shading."""
    dots, advance = platefont.lettering(name, width)
    skeleton = Image.new("L", (width, 16))
    for x, y in dots:
        skeleton.putpixel((x + (width - advance)//2, y + 2), 255)
    # Keep a dark centre on one-pixel stems, with more weight on the
    # horizontal strokes and a softer edge on the downstroke side.
    soft = skeleton.filter(ImageFilter.Kernel(
        (3,3), (0, 1, 0, 2, 22, 1, 1, 4, 1), scale=25))
    # Fit each brush glyph to its hinted advance. Preserve narrow counters
    # even when the outline alone would merge both sides of a letter.
    widths = {"Guest": (3,3,3,2,1), "Bushi": (3,3,2,3,1), "Suzu": (4,3,3,3),
              "Boatman": (3,4,4,2,5,4,4), "Traveler": (3,3,4,4,4,1,4,3),
              "Mr. Imagawa": (5,3,1,0,3,5,4,4,4,5,4)}
    x = (width - advance)//2
    strokes = []
    for ch, size in zip(name, widths[name], strict=True):
        if name == "Traveler" and x == 4:
            x -= 1
        if ch != " ":
            narrow = size * 10 / brushfont.GLYPHS[ch][0]
            strokes.append((ch, x, 1.45, 10, narrow, 0))
        x += size + 1
    assert x - 1 == width, (name, x-1)
    brush = brushfont.draw((width, 16), strokes, .82, .2)
    return Image.blend(soft, brush, .40).point(lambda v: min(255, round(v*1.2)))


@lru_cache(maxsize=256)
def ink_mask(name, width):
    # Keep the origin identical for all six Hyottoko numbers. The first
    # 32 pixels are one physical sprite shared by those six portraits.
    numbered = name.startswith("Hyottoko ") and name[-1].isdigit()
    reference = "Hyottoko 2" if numbered else name
    high = 10.5
    gap = 9
    aspect = min(.89, (width - 2) * 100 / (high * brushfont.natural_width(reference, gap)))
    if aspect < .53:
        return hinted(name, width)
    # Thin the vertical stems as the available advance shrinks.
    weight = min(.88, .39 + .55 * aspect)
    if aspect < .60:
        weight = .24 + .76 * aspect
    letters = brushfont.row(name, 3, 1.65, high, aspect, gap=gap)
    ink = brushfont.draw((width + 6, 16), letters, weight, .20)
    ink = ink.point(lambda a: max(0, min(255, round((a - 31) * 1.33))))
    left, top, right, bottom = ink.getbbox()
    assert top >= 1 and bottom <= 15 and right-left <= width, name
    x = 2 if numbered else left - (width - (right-left)) // 2
    assert x <= left and right <= x + width, name
    return ink.crop((x, 0, x + width, 16))


def grid(name, width):
    ink = ink_mask(name, width)
    # Index 0 is transparent, 1..15 are black through white. Antialias
    # the ink against the rim. Round off faint diagonal rim pixels at
    # the transparent edge, where the hardware only has binary coverage.
    rim = ink.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(.38))
    return [[15 - round(ink.getpixel((x, y)) * 14 / 255)
             if rim.getpixel((x, y)) >= 95 else 0 for x in range(width)] for y in range(16)]
