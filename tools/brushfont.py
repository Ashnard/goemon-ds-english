"""Hand-drawn brush alphabet for dialogue, the title screen, menus and chapter cards.

The Japanese lettering is written with a flat, loaded brush: heavy level strokes,
thinner upright ones, blunt slanted ends and swollen tips.  The letters here
are drawn the same way.  Each glyph is a width and a list of strokes on a
square 100 units high; a stroke is a list of (x, y, thickness) points joined by
a smooth curve.  No font file is involved.
"""
from math import cos, hypot, radians, sin

from PIL import Image, ImageChops, ImageDraw, ImageFilter

DETAIL = 8                   # drawing size relative to the finished pixels

GLYPHS = {
    "A": (92, ["50,6,20 36,46,19 10,92,22", "46,8,18 62,48,20 84,92,24", "26,66,17 70,62,17"]),
    "B": (84, ["22,8,18 20,50,17 22,92,19", "12,14,22 54,10,22 72,28,17 56,46,17 28,50,18",
               "28,50,18 62,50,18 78,70,18 58,88,22 12,90,22"]),
    "C": (84, ["78,24,22 48,10,22 18,34,18 16,62,18 40,90,22 78,80,20"]),
    "D": (90, ["24,8,18 22,50,17 24,92,19", "10,14,22 52,12,22 80,40,18 72,72,18 44,88,22 10,90,22"]),
    "E": (82, ["26,10,18 23,50,17 24,90,19", "10,15,22 74,10,24", "24,51,18 66,48,19", "8,89,24 78,85,24"]),
    "G": (92, ["82,25,22 50,10,23 19,34,18 16,62,18 42,90,23 74,82,19", "48,56,19 90,52,21", "78,54,17 77,92,19"]),
    "H": (92, ["18,8,20 17,50,17 14,92,20", "76,6,20 75,50,17 78,93,21", "18,52,20 76,48,20"]),
    "I": (40, ["21,7,22 20,50,18 20,93,23"]),
    "K": (90, ["19,7,20 18,50,17 17,93,21", "80,12,22 52,38,18 24,54,17", "38,46,18 56,66,20 82,89,24"]),
    "L": (78, ["22,7,21 20,46,17 22,88,18", "12,88,23 72,84,25"]),
    "M": (112, ["24,10,19 20,52,17 12,93,21", "20,11,19 38,38,19 56,68,19", "90,9,19 74,38,17 56,68,17",
                "88,9,20 92,50,17 98,93,22"]),
    "N": (94, ["20,10,19 18,52,17 15,93,21", "17,11,20 46,50,20 76,88,21", "78,7,20 78,48,17 77,90,18"]),
    "O": (92, ["50,12,22 20,28,18 15,58,18 42,89,22", "34,13,20 68,14,22 79,46,18 70,78,18 38,89,22"]),
    "P": (82, ["22,8,19 20,50,17 20,93,21", "10,14,22 56,11,22 72,32,18 54,52,20 24,55,19"]),
    "R": (88, ["22,8,19 20,50,17 18,93,21", "10,14,22 56,11,22 71,30,18 54,48,19 24,52,18", "42,52,18 58,70,20 80,90,24"]),
    "S": (80, ["70,20,22 40,10,22 17,28,18 38,47,20 62,60,20 62,80,18 36,91,22 10,82,22"]),
    "T": (86, ["8,16,24 78,11,24", "45,14,18 43,54,17 42,93,21"]),
    "U": (90, ["18,7,21 16,52,17 28,84,18 52,90,22", "74,6,21 74,50,17 64,82,18 42,90,20"]),
    "Y": (88, ["14,9,21 28,34,19 46,52,18", "78,8,21 62,34,18 44,56,18", "45,50,18 43,72,17 42,93,21"]),
    "&": (92, ["82,90,22 52,60,18 26,28,18 40,9,19 58,22,17 42,44,17 15,66,18 32,90,21 62,80,17 78,52,18"]),
    "F": (80, ["24,10,18 21,50,17 20,93,21", "9,15,22 74,10,24", "22,53,18 65,49,20"]),
    "J": (70, ["50,7,21 51,52,17 40,84,19 8,82,20"]),
    "Q": (96, ["50,12,22 20,28,18 15,58,18 42,87,21", "34,13,20 68,14,22 79,46,18 70,76,18 38,87,21",
               "52,64,17 86,95,24"]),
    "V": (88, ["10,9,22 26,48,19 43,89,18", "78,8,22 62,48,18 45,89,18"]),
    "W": (120, ["10,9,21 20,50,18 34,88,18", "60,18,18 48,54,17 36,88,17", "60,18,18 72,54,17 84,88,17",
                "110,8,21 100,50,18 86,88,18"]),
    "X": (88, ["12,9,22 46,50,19 80,91,24", "76,8,21 42,52,18 10,93,22"]),
    "Z": (82, ["10,15,22 70,12,23", "64,18,17 40,50,17 14,82,18", "7,89,23 76,85,24"]),
    # Lower case and figures, for the chapter labels.
    "a": (70, ["54,48,15 32,42,18 14,66,17 30,90,19 54,74,14", "56,42,18 54,70,16 61,93,19"]),
    "d": (72, ["54,50,15 30,43,18 13,67,17 30,90,19 55,74,14", "57,6,19 56,50,16 59,93,20"]),
    "e": (68, ["16,67,14 54,62,15 48,44,16 30,42,18 13,66,17 30,91,20 60,84,18"]),
    "h": (72, ["16,6,19 15,50,16 14,93,20", "16,60,14 36,43,18 55,54,17 56,93,21"]),
    "i": (32, ["16,42,19 15,93,20", "9,17,20 23,14,20"]),
    "l": (32, ["17,6,20 15,50,17 16,93,20"]),
    "n": (72, ["15,40,19 14,93,20", "15,60,14 36,43,18 55,54,17 56,93,21"]),
    "p": (72, ["16,40,19 15,80,16 13,115,20", "16,52,14 40,42,18 58,65,17 42,90,19 17,82,14"]),
    "r": (54, ["15,40,19 14,93,20", "15,64,13 28,46,17 49,45,21"]),
    "s": (60, ["52,49,17 30,42,17 14,54,15 30,66,16 48,78,16 32,91,18 7,86,18"]),
    "t": (54, ["25,17,18 22,64,16 28,87,17 48,85,18", "5,44,17 48,41,19"]),
    "0": (82, ["44,12,21 18,30,18 15,60,18 38,89,21", "32,13,19 60,15,21 68,48,18 60,78,18 34,89,21"]),
    "1": (46, ["8,26,15 28,11,18", "29,7,20 26,50,18 26,93,22"]),
    "2": (76, ["11,28,18 34,11,20 61,25,18 46,54,17 14,82,18", "9,88,22 70,85,23"]),
    "3": (74, ["10,15,20 60,13,20", "58,15,16 32,43,16", "30,45,15 62,61,18 46,89,20 8,84,20"]),
    "4": (82, ["52,7,18 32,36,17 11,62,18", "8,66,20 77,62,21", "56,36,17 54,93,21"]),
    "5": (76, ["21,12,17 17,46,15", "18,14,21 68,11,22", "16,48,15 48,43,18 65,66,18 42,90,20 7,84,20"]),
    "6": (78, ["58,10,19 26,34,18 14,64,18 38,90,20 64,70,18 44,51,17 20,64,14"]),
    "7": (74, ["7,16,22 68,12,23", "63,15,17 40,50,18 30,93,22"]),
    "8": (80, ["40,48,16 17,29,17 40,11,19 62,28,17 40,48,16 14,70,18 40,90,20 66,70,18 40,48,16"]),
    "9": (78, ["60,36,14 36,51,17 14,32,18 38,11,20 63,34,18 54,66,18 24,93,20"]),
    "!": (38, ["21,6,25 18,62,15", "10,89,21 23,87,21"]),
    "?": (72, ["9,28,18 32,10,20 60,24,19 46,46,17 34,63,16", "25,89,21 39,87,21"]),
    "/": (58, ["51,5,17 8,97,20"]),
    "'": (26, ["15,5,20 11,32,12"]),
    "-": (52, ["7,52,20 44,49,21"]),
    ":": (34, ["9,38,21 24,36,21", "9,82,21 24,80,21"]),
    "+": (72, ["8,54,20 64,50,21", "37,22,19 35,52,17 35,82,20"]),
    # The rest of the lower case and the signs, for dialogue.
    "b": (72, ["16,6,20 15,50,16 16,92,18", "16,58,14 38,43,18 58,66,18 40,90,20 14,86,17"]),
    "c": (62, ["54,54,18 32,42,18 14,66,18 30,90,20 56,82,18"]),
    "f": (52, ["50,11,18 30,10,18 23,40,17 22,93,20", "5,45,17 46,42,19"]),
    "g": (72, ["54,48,15 32,42,18 14,64,17 30,86,18 54,72,14",
               "57,42,18 57,86,17 44,114,18 12,110,19"]),
    "j": (38, ["24,42,19 24,92,17 14,114,18 2,112,15", "18,17,20 32,14,20"]),
    "k": (70, ["16,6,20 15,50,16 14,93,20", "56,44,19 34,62,16 18,68,15",
               "30,62,17 44,76,18 62,91,21"]),
    "m": (104, ["15,40,19 14,93,20", "15,60,13 32,43,17 48,54,16 49,93,19",
                "50,60,13 68,43,17 86,54,16 87,93,20"]),
    "o": (72, ["36,43,19 14,58,17 16,80,17 36,91,20 57,78,17 56,54,17 36,43,19"]),
    "q": (72, ["54,48,15 32,42,18 14,66,17 30,90,18 54,74,14", "57,42,18 57,80,16 58,115,20"]),
    "u": (72, ["15,42,19 14,70,17 30,90,18 54,74,14", "56,42,19 55,70,16 58,93,20"]),
    "v": (68, ["9,43,20 22,70,18 34,91,17", "59,42,20 48,68,17 35,91,17"]),
    "w": (98, ["9,43,19 18,70,17 29,90,17", "50,46,17 40,70,15 30,90,16",
               "50,46,17 60,70,15 69,90,16", "90,42,19 82,68,16 70,90,17"]),
    "x": (68, ["9,44,20 34,66,18 60,91,21", "58,43,19 34,68,17 8,92,20"]),
    "y": (68, ["9,43,20 22,70,17 36,86,16", "60,42,20 46,76,17 28,110,18 8,113,16"]),
    "z": (64, ["9,47,20 54,45,20", "50,48,15 32,68,15 12,86,16", "7,89,21 58,86,21"]),
    ".": (32, ["10,88,22 22,86,22"]),
    ",": (32, ["18,84,22 10,106,13"]),
    ";": (34, ["10,54,21 24,52,21", "20,84,22 11,106,13"]),
    "(": (42, ["36,4,15 16,30,18 14,66,18 34,104,14"]),
    '"': (48, ["15,5,19 12,32,12", "37,5,19 34,32,12"]),
    ")": (42, ["8,4,14 26,34,18 27,70,18 8,104,15"]),
}
# The logo has its own heavier letters: spear-headed level strokes over thin
# uprights, as in the original's katakana.
LOGO = {
    "G": (98, ["86,28,17 64,11,29 35,16,31 17,40,18 17,64,18 34,86,27 60,88,27 80,76,16",
               "45,58,17 62,55,27 99,49,25", "81,54,16 80,74,16 76,96,24"]),
    "O": (96, ["26,24,14 48,12,31 74,18,29 84,44,17 80,68,17 58,88,30 33,86,28 16,64,17 17,38,17 36,13,24"]),
    "E": (88, ["27,14,15 25,50,15 27,88,16", "3,23,15 26,18,32 87,8,26", "24,55,15 48,51,27 79,46,19",
               "3,91,18 32,88,32 93,82,27"]),
    "M": (118, ["27,12,16 22,50,16 10,95,25", "18,12,25 40,38,22 60,68,16", "97,8,26 79,36,18 60,68,15",
                "94,10,18 98,50,17 106,95,27"]),
    "N": (100, ["23,14,16 20,50,16 13,95,25", "11,13,28 44,47,25 82,90,17", "87,4,26 85,48,16 82,92,16"]),
}


def _accented():
    """Spanish letters and signs, made from the plain ones."""
    def moved(strokes, change):
        return [" ".join("{:g},{:g},{:g}".format(*change(*map(float, p.split(",")))) for p in s.split())
                for s in strokes]

    def acute(x, y):
        return f"{x + 14},{y},25 {x - 7},{y + 17},18"

    out = {}
    for plain, new, x in zip("aeiou", "áéíóú", (38, 36, 17, 36, 37)):
        width, strokes = GLYPHS[plain]
        out[new] = width, (strokes[:1] if plain == "i" else strokes) + [acute(x, 8)]
    # Capitals keep their feet and lose some height to the accent.
    for plain, new, x in zip("AEIOU", "ÁÉÍÓÚ", (48, 44, 21, 46, 47)):
        width, strokes = GLYPHS[plain]
        out[new] = width, moved(strokes, lambda a, b, w: (a, 28 + b * .7, w * .9)) + [acute(x, -7)]
    tilde = "10,22,14 24,13,17 40,20,17 56,11,14"
    dots = ["15,18,25 21,17,25", "47,17,25 53,16,25"]
    out["ñ"] = GLYPHS["n"][0], GLYPHS["n"][1] + [tilde]
    out["ü"] = GLYPHS["u"][0], GLYPHS["u"][1] + dots
    for plain, new, x, y in (("N", "Ñ", 12, -14), ("U", "Ü", 11, -18)):
        width, strokes = GLYPHS[plain]
        mark = [tilde] if plain == "N" else dots
        out[new] = width, (moved(strokes, lambda a, b, w: (a, 28 + b * .7, w * .9))
                           + moved(mark, lambda a, b, w: (a + x, b + y, w)))
    # The opening signs are turned upside down and hang a little below the line.
    for plain, new in ("?¿", "!¡"):
        width, strokes = GLYPHS[plain]
        out[new] = width, moved(strokes, lambda a, b, w: (width - a, 116 - b, w))
    return out


GLYPHS.update(_accented())
# Dialogue has no room above its capitals, so the ones above are squashed.  Menus and
# signs have: here the capitals keep their size and the mark stands on top.
ACCENT = 34                  # height of the mark in glyph units
TALL = {new: (GLYPHS[plain][0], GLYPHS[plain][1] + [f"{x + 15},-24,20 {x - 8},-8,15"])
        for plain, new, x in zip("AEIOU", "ÁÉÍÓÚ", (48, 44, 21, 46, 47))}
TALL["Ñ"] = GLYPHS["N"][0], GLYPHS["N"][1] + ["22,-8,13 36,-17,16 52,-10,16 68,-19,13"]
SPACE = 40


def _curve(points):
    """Catmull-Rom samples through the points: (x, y, thickness)."""
    pts = [points[0], *points, points[-1]]
    if len(points) == 2:
        # A gentle waist, as the brush lifts between its two blunt ends.
        (x0, y0, a), (x1, y1, b) = points
        return [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                 (a + (b - a) * t) * (1 - .55 * t * (1 - t)))
                for t in (n / 24 for n in range(25))]
    out = []
    for p, q, r, s in zip(pts, pts[1:], pts[2:], pts[3:]):
        for n in range(16):
            t = n / 16
            out.append(tuple(.5 * (2*b + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3)
                             for a, b, c, d in zip(p, q, r, s)))
    return out + [points[-1]]


def _stroke(draw, points, place, weight, slant=.22):
    samples = [(*place(x, y), w * weight * place.scale) for x, y, w in _curve(points)]
    sides = []
    last = len(samples) - 1
    for k, (x, y, w) in enumerate(samples):
        a, b = samples[max(0, k - 1)], samples[min(last, k + 1)]
        run = hypot(b[0] - a[0], b[1] - a[1]) or 1
        tx, ty = (b[0] - a[0]) / run, (b[1] - a[1]) / run
        cut = slant * w * ((k == 0) - (k == last))
        sides.append(((x - ty * w / 2 - tx * cut, y + tx * w / 2 - ty * cut),
                      (x + ty * w / 2 + tx * cut, y - tx * w / 2 + ty * cut)))
    for (a, b), (c, d) in zip(sides, sides[1:]):
        draw.polygon([a, b, d, c], fill=255)
    first, final = samples[0], samples[-1]
    for x, y, w in samples:
        # Round joints everywhere except at the blunt ends.
        if min(hypot(x - first[0], y - first[1]), hypot(x - final[0], y - final[1])) > w * .6:
            draw.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)


class _Place:
    """Map glyph units to the drawing: size, narrowing, tilt and position."""
    def __init__(self, x, y, high, narrow=1.0, tilt=0.0, width=0):
        self.scale = high / 100
        self.data = x, y, narrow, cos(radians(tilt)), sin(radians(tilt)), width / 2

    def __call__(self, gx, gy):
        x, y, narrow, c, s, mid = self.data
        u, v = (gx - mid) * narrow, gy - 50
        return x + (mid * narrow + u * c - v * s) * self.scale, y + (50 + u * s + v * c) * self.scale


def draw(size, letters, weight=1.0, soft=.45, glyphs=GLYPHS, *, detail=DETAIL, feather=0):
    """Greyscale mask of letters: [(character, x, y, height, narrow, tilt)]."""
    image = Image.new("L", (size[0] * detail, size[1] * detail))
    pen = ImageDraw.Draw(image)
    for ch, x, y, high, narrow, tilt in letters:
        width, strokes = glyphs[ch]
        place = _Place(x * detail, y * detail, high * detail, narrow, tilt, width)
        for stroke in strokes:
            _stroke(pen, [tuple(map(float, p.split(","))) for p in stroke.split()], place, weight)
    # Rounding the outline slightly gives the soaked-ink corners.
    image = image.filter(ImageFilter.GaussianBlur(soft * detail)).point(lambda v: 255 if v > 127 else 0)
    if feather:
        image = image.filter(ImageFilter.GaussianBlur(feather * detail))
    return image.resize(size, Image.Resampling.BOX)


def natural_width(text, gap=4):
    """Width of a line in glyph units."""
    return sum(SPACE if ch == " " else GLYPHS[ch][0] for ch in text) + gap * (len(text) - 1)


def row(text, x, y, high, narrow=1.0, gap=4):
    """Letters of one level line for draw()."""
    out = []
    for ch in text:
        if ch != " ":
            out.append((ch, x, y, high, narrow, 0))
        x += ((SPACE if ch == " " else GLYPHS[ch][0]) + gap) * narrow * high / 100
    return out


def grow(mask, radius):
    """Widen a mask evenly by a fraction of a pixel or more, keeping soft edges."""
    k = 4
    big = mask.resize((mask.width * k, mask.height * k), Image.Resampling.BICUBIC)
    big = big.point(lambda v: 255 if v > 127 else 0)
    out, r = big.copy(), radius * k
    n = int(r)
    for dx in range(-n, n + 1):
        for dy in range(-n, n + 1):
            if (r - 1.5) ** 2 < dx * dx + dy * dy <= r * r:
                moved = Image.new("L", big.size)
                moved.paste(big, (dx, dy))
                out = ImageChops.lighter(out, moved)
    return out.resize(mask.size, Image.Resampling.BOX)


def moved(mask, dx, dy):
    out = Image.new("L", mask.size)
    out.paste(mask, (dx, dy))
    return out


def raised(mask):
    """The logo's finish as (mask, dark?) layers from back to front: a faint
    outer edge, a drop shadow to the lower right, a thin white rim, the ink."""
    rim = grow(mask, 1.3)
    shadow = rim
    for step in ((1, 1), (2, 2), (2, 3)):
        shadow = ImageChops.lighter(shadow, moved(rim, *step))
    return [(grow(shadow, .7), False), (shadow, True), (rim, False), (mask, True)]


def painted(mask, stops, light, edge=1.1):
    """Colour one letter as (mask, picture) layers: a top-to-bottom blend of
    stops that leaves an ink outline, and a lit upper-left edge."""
    inside = ImageChops.invert(grow(ImageChops.invert(mask), edge))
    _, top, _, bottom = inside.getbbox()
    blend = Image.new("RGB", mask.size)
    pen = ImageDraw.Draw(blend)
    for y in range(top, bottom):
        at = (y - top) / (bottom - top - 1) * (len(stops) - 1)
        k = min(int(at), len(stops) - 2)
        pen.line((0, y, mask.width, y), fill=tuple(
            round(a + (b - a) * (at - k)) for a, b in zip(stops[k], stops[k + 1])))
    lit = ImageChops.multiply(inside, ImageChops.invert(moved(inside, 1, 2)))
    return [(inside, blend), (lit.point(lambda v: v * 3 // 4), Image.new("RGB", mask.size, light))]
