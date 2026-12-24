"""Hand-drawn nameplate alphabet: one size and weight for every speaker.

Capitals are 9 px tall and small letters 6, with room for 3 px tails, so a
plate fits its 16 px sprite with a full outline. Most letters are 4 px wide.
"""

# Rows run from the top of the capitals; small letters start at row 3 and
# rows 9-11 hang below the line.
CAPS = """
A .##.  #..#  #..#  #..#  ####  #..#  #..#  #..#  #..#
B ###.  #..#  #..#  #..#  ###.  #..#  #..#  #..#  ###.
C .##.  #..#  #...  #...  #...  #...  #...  #..#  .##.
D ###.  #..#  #..#  #..#  #..#  #..#  #..#  #..#  ###.
E ####  #...  #...  #...  ###.  #...  #...  #...  ####
F ####  #...  #...  #...  ###.  #...  #...  #...  #...
G .##.  #..#  #...  #...  #.##  #..#  #..#  #..#  .##.
H #..#  #..#  #..#  #..#  ####  #..#  #..#  #..#  #..#
I ###  .#.  .#.  .#.  .#.  .#.  .#.  .#.  ###
J ..##  ...#  ...#  ...#  ...#  ...#  #..#  #..#  .##.
K #..#  #..#  #.#.  #.#.  ##..  #.#.  #.#.  #..#  #..#
L #...  #...  #...  #...  #...  #...  #...  #...  ####
M #...#  ##.##  ##.##  #.#.#  #.#.#  #...#  #...#  #...#  #...#
N #..#  ##.#  ##.#  ##.#  #.##  #.##  #.##  #..#  #..#
O .##.  #..#  #..#  #..#  #..#  #..#  #..#  #..#  .##.
P ###.  #..#  #..#  #..#  ###.  #...  #...  #...  #...
R ###.  #..#  #..#  #..#  ###.  #.#.  #.#.  #..#  #..#
S .##.  #..#  #...  #...  .##.  ...#  ...#  #..#  .##.
T ###  .#.  .#.  .#.  .#.  .#.  .#.  .#.  .#.
V #...#  #...#  #...#  #...#  .#.#.  .#.#.  .#.#.  ..#..  ..#..
W #...#  #...#  #...#  #...#  #.#.#  #.#.#  ##.##  ##.##  #...#
Y #...#  #...#  .#.#.  .#.#.  ..#..  ..#..  ..#..  ..#..  ..#..
1 .#  ##  .#  .#  .#  .#  .#  .#  .#
2 .##.  #..#  ...#  ...#  ..#.  .#..  #...  #...  ####
3 .##.  #..#  ...#  ...#  .##.  ...#  ...#  #..#  .##.
4 ..#.  .##.  .##.  #.#.  #.#.  #.#.  ####  ..#.  ..#.
5 ####  #...  #...  ###.  ...#  ...#  ...#  #..#  .##.
6 .##.  #..#  #...  #...  ###.  #..#  #..#  #..#  .##.
b #...  #...  #...  ###.  #..#  #..#  #..#  #..#  ###.
d ...#  ...#  ...#  .###  #..#  #..#  #..#  #..#  .###
f .##  #..  #..  ##.  #..  #..  #..  #..  #..
h #...  #...  #...  ###.  #..#  #..#  #..#  #..#  #..#
i #  .  .  #  #  #  #  #  #
k #...  #...  #...  #..#  #.#.  ##..  #.#.  #.#.  #..#
l #  #  #  #  #  #  #  #  #
t .#.  .#.  .#.  ###  .#.  .#.  .#.  .#.  .##
' #  #  #  .  .  .  .  .  .
. .  .  .  .  .  .  .  .  #
- ..  ..  ..  ..  ..  ##  ..  ..  ..
"""
SMALL = """
a .##.  ...#  .###  #..#  #..#  .###
c .##.  #..#  #...  #...  #..#  .##.
e .##.  #..#  ####  #...  #..#  .##.
g .###  #..#  #..#  #..#  #..#  .###  ...#  #..#  .##.
j .#  .#  .#  .#  .#  .#  .#  .#  #.
m ##.#.  #.#.#  #.#.#  #.#.#  #.#.#  #.#.#
n ###.  #..#  #..#  #..#  #..#  #..#
o .##.  #..#  #..#  #..#  #..#  .##.
p ###.  #..#  #..#  #..#  #..#  ###.  #...  #...  #...
r #.#  ##.  #..  #..  #..  #..
s .###  #...  .##.  ...#  ...#  ###.
u #..#  #..#  #..#  #..#  #..#  .###
v #..#  #..#  #..#  #.#.  #.#.  .#..
w #...#  #...#  #.#.#  #.#.#  #.#.#  .#.#.
x #..#  #..#  .##.  .##.  #..#  #..#
y #..#  #..#  #..#  #..#  #..#  .###  ...#  #..#  .##.
z ####  ...#  ..#.  .#..  #...  ####
"""
# Suzu, Guest and Bushi have a single 16 px sprite, too narrow for the letters
# above. These keep the same heights and are drawn 2 or 3 px wide.
NARROW = """
G .##  #..  #..  #..  #.#  #.#  #.#  #.#  .##
B ##.  #.#  #.#  #.#  ##.  #.#  #.#  #.#  ##.
h #..  #..  #..  ##.  #.#  #.#  #.#  #.#  #.#
"""
NARROW_SMALL = """
u #.#  #.#  #.#  #.#  #.#  .##
e .#.  #.#  ###  #..  #..  .##
s .#  #.  #.  .#  .#  #.
z ###  ..#  .#.  .#.  #..  ###
"""
SPACE = 3


def _parse(text, top):
    out = {}
    for row in text.strip().splitlines():
        ch, *rows = row.split()
        assert len({len(r) for r in rows}) == 1, ch
        out[ch] = (len(rows[0]), [(x, top + y) for y, r in enumerate(rows)
                                  for x, c in enumerate(r) if c == "#"])
    return out


REGULAR = _parse(CAPS, 0) | _parse(SMALL, 3)
# The dot of the j sits level with the i's.
REGULAR["j"] = (2, REGULAR["j"][1] + [(1, 0)])
# Spanish marks take the two rows above a small letter, with one row between.
for _mark, _plain in zip("áéóú", "aeou"):
    REGULAR[_mark] = (4, REGULAR[_plain][1] + [(2, 0), (1, 1)])
REGULAR["í"] = (2, [(0, y) for y in range(3, 9)] + [(1, 0), (0, 1)])
REGULAR["ñ"] = (4, REGULAR["n"][1] + [(1, 0), (3, 0), (0, 1), (2, 1)])
CONDENSED = REGULAR | _parse(NARROW, 0) | _parse(NARROW_SMALL, 3)
# Boatman only needs these two to be narrower.
TIGHT = REGULAR | {"B": CONDENSED["B"],
                   "t": (2, [(0, y) for y in range(1, 8)] + [(1, 3), (1, 8), (0, 8)])}
# The bar of this t reaches back over the gap to join the s of Guest.
CONDENSED["t"] = (1, [(0, y) for y in range(1, 9)] + [(-1, 3)])


def _place(name, font, space):
    ink, x = [], 0
    for ch in name:
        if ch == " ":
            x += space - 1
            continue
        w, dots = font[ch]
        if name[:1] == "T" and x == 4 and ch not in "h":
            x -= 1  # tuck small letters under the bar of a first T
        ink += [(x + i, j) for i, j in dots]
        x += w + 1
    return ink, x - 1


def lettering(name, width):
    """(ink pixels, text width) for a name on a plate `width` px wide."""
    for font, space in ((REGULAR, SPACE), (REGULAR, 2), (TIGHT, 2), (CONDENSED, 2)):
        ink, w = _place(name, font, space)
        if w <= width:
            return ink, w
    raise ValueError((name, width, w))
