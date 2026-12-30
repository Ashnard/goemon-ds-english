"""Top-screen guides of the title submenus (sound test, minigames, boss lists,
hero choice) and the two controls screens.

The original writes vertical Japanese over a brush drawing of the console, with
the title on a paper strip at the right.  Five guides and the controls share the
drawing but not the position of their text, so together they show all of it.
The clean drawing is rebuilt from them and the English is lettered on top, with
the original's own red seals for the buttons.

translation/guides.tsv: strip title, prompt ('|' = new line), controls.
translation/controls.tsv: button and action; then the Impact screen's four texts.

    python -X utf8 tools/guides.py preview    # work/guides.png, original / English
"""
from collections import Counter
from functools import lru_cache
import struct
import sys

from cardstyle import brush_mask, fit, menu_mask, paint_menu, palette, soften, stamp
from check_rom import ROOT

MENU, HERO, CONTROLS = 1637, 974, 983
IMPACT = 0x6680                  # second screen of CONTROLS
MAP = 0x6020                     # map offset within a CONTROLS screen
# (file, tile offset, map offsets, tile slots); the maps follow guides.tsv.
SETS = [(MENU, 0, [0x6020], 768),
        (MENU, 0x6620, [0xe640 + 0x600 * i for i in range(4)], 1024),
        (HERO, 0, [0x6020], 768)]
INK, RED, PAPER = 1, 4, 15       # palette of the five menu screens
STRIP = (212, 238)               # clean paper of the title strip
PANEL = (12, 192)                # clean paper left of the strip
# Seals to copy: letter -> (screen, x, y); 20x20 pixels with some paper.
SEALS = {"A": (1, 42, 60), "B": (1, 12, 60), "X": (0, 39, 60),
         "Y": (6, 119, 10), "L": (6, 92, 14), "R": (6, 66, 9)}
SEAL = 20
SHARED = 188                     # the strip starts to the right of this column
# Brightness of the palette, and the drawing's own greys.
LIGHT = [0, 0, 31, 73, 92, 104, 132, 151, 165, 188, 199, 203, 212, 221, 237, 254]
SOFT = (6, 8, 9, 10, 13, 14, 15)


def _cell(bank, j):
    """Map entry of the j-th tile: some files store 4x4 blocks from the end."""
    x, y = j % 32, j // 32
    return (47 - (y // 4 * 8 + x // 4)) * 16 + y % 4 * 4 + x % 4 if bank != MENU else j


def decode(data, bank, base, at):
    from interface import paste, unpack
    grid = [[0] * 256 for _ in range(192)]
    for j in range(768):
        value = struct.unpack_from("<H", data, at + 2 * _cell(bank, j))[0]
        first = 320 if bank == CONTROLS else 0
        tile = unpack(data, base + ((value & 1023) - first) * 32, 8, 8)
        if value & 1024:
            tile = [row[::-1] for row in tile]
        if value & 2048:
            tile.reverse()
        paste(grid, j % 32 * 8, j // 32 * 8, tile)
    return grid


def _lettered(grid, marks=(INK, RED), strip=True):
    """Pixels in or next to lettering, inside the panel and the strip.  Only the
    lettering and the seals use solid black and red there."""
    columns = (*range(8, 194), *range(209, 242)) if strip else range(4, 252)
    dark = [(x, y) for y in range(8, 184) for x in columns if grid[y][x] in marks]
    return {(x + i, y + j) for x, y in dark for i in range(-3, 4) for j in range(-3, 4)}


def drawing(guides, controls, strip=True):
    """The shared picture without any lettering, with the guides' paper strip
    or with the console's right side from the controls screen."""
    masks = [_lettered(g) for g in guides]
    under = (controls, _lettered(controls, strip=False))
    shared = [*zip(guides, masks), under]
    right = [*zip(guides, masks)] if strip else [under]
    out, unknown = [[None] * 256 for _ in range(192)], set()
    for y in range(192):
        for x in range(256):
            clean = [g[y][x] for g, m in (shared if x < SHARED else right) if (x, y) not in m]
            if clean:
                out[y][x] = Counter(clean).most_common(1)[0][0]
            else:
                unknown.add((x, y))
    # What no screen shows is blended in from the pixels around it.
    level = {p: float(LIGHT[PAPER]) for p in unknown}
    for _ in range(300):
        for x, y in unknown:
            level[x, y] = sum(level[i, j] if (i, j) in level else LIGHT[out[j][i]]
                              for i, j in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))) / 4
    for x, y in unknown:
        out[y][x] = min(SOFT, key=lambda v: abs(LIGHT[v] - level[x, y]))
    return out


def _seal(text, screens, smooth=False):
    """An original seal, or one of the same make around another text."""
    screen, x, y = SEALS.get(text, SEALS["A"])
    art = [row[x:x + SEAL] for row in screens[screen][y:y + SEAL]]
    if text in SEALS:
        return art
    wide = {1: 20, 5: 46}.get(len(text), 58)
    half = SEAL // 2
    art = [row[:half] + [row[half - 1]] * (wide - SEAL) + row[half:] for row in art]
    for j in range(4, SEAL - 4):
        for i in range(4, wide - 4):
            art[j][i] = RED
    # The frame is stretched from its corners: even out the joined part.
    for j in (*range(0, 4), *range(SEAL - 4, SEAL)):
        value = Counter(art[j][5:half]).most_common(1)[0][0]
        for i in range(half - 1, wide - half + 1):
            art[j][i] = value
    scale = 1.7 if len(text) == 1 else 1.0
    if smooth:
        paint_menu(art, menu_mask(text, wide - 6, SEAL - 6, scale, 0), (RED, 7, PAPER), 3, 3)
    else:
        stamp(art, brush_mask(text, wide - 6, SEAL - 6, scale, 0), PAPER, (), 3, 3)
    return art


def rows():
    lines = (ROOT / "translation/guides.tsv").read_text(encoding="utf8").splitlines()[1:]
    out = []
    for line in lines:
        title, prompt, controls = line.split("\t")
        out.append((title, prompt, [c.split(" ", 1) for c in controls.split("|")]))
    assert len(out) == sum(len(s[2]) for s in SETS)
    return out


def page(background, screens, title, prompt, controls, colours=None):
    grid = [row[:] for row in background]
    label = menu_mask if colours else brush_mask

    def caption(mask, x, y):
        if colours:
            soften(grid, mask, INK, PAPER, 2, colours, x, y)
        else:
            stamp(grid, mask, INK, [(PAPER, 2)], x, y)

    # Strip: one capital per row, like the game's own signs.
    x0, x1 = STRIP
    steps = sum(1 if ch != " " else .6 for ch in title)
    pitch = min(17, 170 / steps)
    y = 96 - pitch * steps / 2
    for ch in title:
        if ch == " ":
            y += pitch * .6
            continue
        mask = label(ch, x1 - x0, round(pitch), min(1.45, (pitch - 1.5) / 10), 0, weight=1.2)
        if colours:
            # Skip the red seal and yellow paper shades on the vertical strip.
            paint_menu(grid, mask, (15, 14, 13, 10, 9, 8, 6, 5, 3, 2, 1), x0, round(y))
        else:
            stamp(grid, mask, INK, (), x0, round(y))
        y += pitch
    left, right = PANEL
    prompts = [(p, right - left - 16, 46) for _, p, _ in rows()]
    # Leave a visible gap between the slanted strokes in GAME.
    caption(label(prompt, right - left, 50, fit(prompts, 2, 1.9), 2,
                  weight=1.07 if colours else None), left, 14)
    seals = [_seal(key, screens, smooth=bool(colours)) for key, _ in controls]
    scale = 1.35
    step = 30 if len(controls) < 4 else 26
    top = 126 - step * len(controls) // 2
    seal_width = max(len(s[0]) for s in seals)
    start = 44 if seal_width == SEAL else 16
    for n, (art, (_, action)) in enumerate(zip(seals, controls)):
        y = top + n * step
        for j, row in enumerate(art):
            for i, value in enumerate(row):
                grid[y + j][start + seal_width - len(row) + i] = value
        room = right - start - seal_width - 6
        mask = label(action, room, SEAL, min(scale, fit([(action, room, SEAL)], 1)), 1)
        x = start + seal_width + 8 - mask.getbbox()[0]
        caption(mask, x, y)
    return grid


def _translate(menu, hero):
    """Index table from the menu palette to the hero screen's own palette."""
    seen = {}
    skip = _lettered(hero, (1, 2, 3, 4, 5))
    for y in range(192):
        for x in range(256):
            if (x, y) not in skip:
                seen.setdefault(menu[y][x], Counter())[hero[y][x]] += 1
    table = {k: c.most_common(1)[0][0] for k, c in seen.items()}
    table.update({INK: 1, RED: 5, PAPER: 15})
    return [table.get(k, k) for k in range(16)]


@lru_cache(maxsize=1)
def _pages(menu, hero, controls):
    data = {MENU: menu, HERO: hero}
    screens = [decode(data[bank], bank, base, at) for bank, base, maps, _ in SETS for at in maps]
    screens.append(decode(controls, CONTROLS, 0, MAP))
    clean = drawing(screens[:5], screens[6])
    # Sound Test, Play and Send. The remaining guides keep their original rendering.
    palettes = [palette(menu, at) for at in (0x6000, 0xe620, 0xe620)]
    result = [page(clean, screens, *row, colours=palettes[i] if i < 3 else None)
              for i, row in enumerate(rows())]
    # The hero screen has the same drawing in another palette.
    table = _translate(clean, screens[5])
    result[5] = [[table[v] for v in row] for row in result[5]]
    return screens, result, drawing(screens[:5], screens[6], strip=False)


def pages(files):
    return _pages(bytes(files[MENU]), bytes(files[HERO]), bytes(files[CONTROLS]))


def _place(grid, art, x, y):
    for j, row in enumerate(art):
        grid[y + j][x:x + len(row)] = row


def controls_page(files, labels):
    """The controls list: two columns of seals and actions over the console."""
    screens, _, clean = pages(files)
    grid = [row[:] for row in clean]
    spots = [(8 + 124 * (n % 2), 14 + 32 * (n // 2)) for n in range(8)] + [(46, 142)]
    seals = [_seal({"PAD": "+"}.get(key, key), screens, smooth=True) for key, _ in labels]
    colours = palette(files[CONTROLS], 0x6000)
    rooms = [(action, (129 if n % 2 == 0 and n < 8 else 247) - x - len(art[0]) - 4, SEAL)
             for n, ((_, action), art, (x, _)) in enumerate(zip(labels, seals, spots))]
    scale = fit(rooms, 1, 1.25)
    for art, (action, room, high), (x, y) in zip(seals, rooms, spots):
        _place(grid, art, x, y)
        mask = menu_mask(action, room, high, scale)
        soften(grid, mask, INK, PAPER, 2, colours, x + len(art[0]) + 6 - mask.getbbox()[0], y)
    return grid


def impact_page(files, header, left, right, bottom):
    """The Impact battle controls: header, red and blue plaques, closing line."""
    grid = decode(files[CONTROLS], CONTROLS, IMPACT, IMPACT + MAP)
    # Header and closing line stand on bare paper; the torn edge of the frame
    # runs in from the screen's border as far as each column stays dark.
    for x in range(256):
        for rows, inside in ((range(0, 33), x), (range(191, 162, -1), 52 <= x < 225)):
            edge = True
            for y in rows:
                edge = edge and grid[y][x] not in (14, 15) and (y < 9 or y > 180)
                if not edge and inside:
                    grid[y][x] = PAPER
        for y in (33, 34):       # feet of the Japanese header
            if grid[y][x] in (1, 2, 3):
                grid[y][x] = PAPER
    for word, colour, (x0, y0, x1, y1) in ((left, 6, (16, 39, 32, 127)), (right, 5, (230, 69, 246, 171))):
        for y in range(y0, y1):
            grid[y][x0:x1] = [colour] * (x1 - x0)
        pitch = 14
        top = (y0 + y1 - pitch * len(word)) // 2
        for n, ch in enumerate(word):
            stamp(grid, brush_mask(ch, x1 - x0, pitch, 1.2, 0), PAPER, (), x0, top + n * pitch)
    stamp(grid, brush_mask(header, 236, 26, fit([(header, 236, 26)], 1, 1.85, 1), 1), 1, (), 10, 9)
    stamp(grid, brush_mask(bottom, 168, 17, 1.4, 0), 1, (), 54, 163)
    return grid


def writes(files):
    """Yield (file, offset, data) with each set's tiles and maps rebuilt."""
    from interface import pack
    todo = iter(pages(files)[1])
    for bank, base, maps, limit in SETS:
        tiles = {bytes(32): 0}
        for at in maps:
            grid = next(todo)
            refs = bytearray(1536)
            for j in range(768):
                tile = pack(grid, j % 32 * 8, j // 32 * 8)
                struct.pack_into("<H", refs, 2 * _cell(bank, j), tiles.setdefault(tile, len(tiles)))
            yield bank, at, bytes(refs)
        assert len(tiles) <= limit, (bank, hex(base), len(tiles))
        yield bank, base, b"".join(tiles)


def preview(path=ROOT / "work/guides.png"):
    from ndspy.rom import NintendoDSRom
    from PIL import Image
    before, after, _ = pages(NintendoDSRom.fromFile(str(ROOT / "rom/goemon.nds")).files)
    grey = [255, 0, 33, 74, 70, 107, 135, 160, 165, 185, 200, 205, 215, 220, 238, 255]
    sheet = Image.new("L", (3 * 516, 4 * 388))
    for n, pair in enumerate(zip(before, after)):
        for k, grid in enumerate(pair):
            image = Image.new("L", (256, 192))
            image.putdata([grey[v] for row in grid for v in row])
            sheet.paste(image.resize((512, 384), 0), (n % 3 * 516, (n // 3 * 2 + k) * 388))
    sheet.save(path)
    print("wrote", path)


if __name__ == "__main__":
    if sys.argv[1:] == ["preview"]:
        preview()
    else:
        print(__doc__)
