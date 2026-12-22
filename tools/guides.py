"""Top-screen guides of the title submenus: sound test, minigames, boss lists
and the hero choice.

The original writes vertical Japanese over a brush drawing of the console, with
the title on a paper strip at the right.  Five of the six screens share the
drawing but not the position of their text, so together they show all of it.
The clean drawing is rebuilt from them and the English is lettered on top, with
the original's own red seals for the buttons.

translation/guides.tsv: strip title, prompt ('|' = new line), controls.

    python -X utf8 tools/guides.py preview    # work/guides.png, original / English
"""
from collections import Counter
from functools import lru_cache
import struct
import sys

from cardstyle import brush_mask, fit, stamp
from check_rom import ROOT

MENU, HERO = 1637, 974
# (file, tile offset, map offsets, tile slots); the maps follow guides.tsv.
SETS = [(MENU, 0, [0x6020], 768),
        (MENU, 0x6620, [0xe640 + 0x600 * i for i in range(4)], 1024),
        (HERO, 0, [0x6020], 768)]
INK, RED, PAPER = 1, 4, 15       # palette of the five menu screens
STRIP = (212, 238)               # clean paper of the title strip
PANEL = (12, 192)                # clean paper left of the strip
# Seals to copy: letter -> (screen, x, y); 20x20 pixels with some paper.
SEALS = {"A": (1, 42, 60), "B": (1, 12, 60), "X": (0, 39, 60)}
SEAL = 20
DISPLAY, DISPLAYS = 9, ((45, 93), (115, 140))


def _cell(bank, j):
    """Map entry of the j-th tile: file 974 stores 4x4 blocks from the end."""
    x, y = j % 32, j // 32
    return (47 - (y // 4 * 8 + x // 4)) * 16 + y % 4 * 4 + x % 4 if bank == HERO else j


def decode(data, bank, base, at):
    from interface import paste, unpack
    grid = [[0] * 256 for _ in range(192)]
    for j in range(768):
        value = struct.unpack_from("<H", data, at + 2 * _cell(bank, j))[0]
        tile = unpack(data, base + (value & 1023) * 32, 8, 8)
        if value & 1024:
            tile = [row[::-1] for row in tile]
        if value & 2048:
            tile.reverse()
        paste(grid, j % 32 * 8, j // 32 * 8, tile)
    return grid


def _lettered(grid, marks=(INK, RED)):
    """Pixels in or next to lettering, inside the panel and the strip.  Only the
    lettering and the seals use solid black and red there."""
    dark = [(x, y) for y in range(8, 184) for x in (*range(8, 194), *range(209, 242))
            if grid[y][x] in marks]
    return {(x + i, y + j) for x, y in dark for i in range(-3, 4) for j in range(-3, 4)}


def drawing(screens):
    """The shared picture without any lettering."""
    masks = [_lettered(g) for g in screens]
    out, unknown = [[None] * 256 for _ in range(192)], set()
    for y in range(192):
        for x in range(256):
            clean = [g[y][x] for g, m in zip(screens, masks) if (x, y) not in m]
            if clean:
                out[y][x] = Counter(clean).most_common(1)[0][0]
            else:
                unknown.add((x, y))
    # What no screen shows: the two grey displays, the case's edge and the hinge
    # run on through the gaps; the rest is paper.
    for x, y in unknown:
        value = PAPER
        if any(88 <= x < 172 and top <= y < bottom for top, bottom in DISPLAYS):
            value = DISPLAY
        elif 43 <= x < 48 and 40 <= y < 112:
            value = 8 if 44 <= x < 47 else 10
        elif 60 <= x < 192 and 100 <= y < 112:
            known = Counter(out[y][i] for i in range(60, 192) if (i, y) not in unknown)
            value = known.most_common(1)[0][0]
        out[y][x] = value
    return out


def _seal(text, screens):
    """An original seal, or one of the same make around another text."""
    screen, x, y = SEALS.get(text, SEALS["A"])
    art = [row[x:x + SEAL] for row in screens[screen][y:y + SEAL]]
    if text in SEALS:
        return art
    wide = 20 if len(text) == 1 else 46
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


def page(background, screens, title, prompt, controls):
    grid = [row[:] for row in background]
    # Strip: one capital per row, like the game's own signs.
    x0, x1 = STRIP
    steps = sum(1 if ch != " " else .6 for ch in title)
    pitch = min(17, 170 / steps)
    y = 96 - pitch * steps / 2
    for ch in title:
        if ch == " ":
            y += pitch * .6
            continue
        mask = brush_mask(ch, x1 - x0, round(pitch), min(1.45, (pitch - 1.5) / 10), 0, weight=1.2)
        stamp(grid, mask, INK, (), x0, round(y))
        y += pitch
    left, right = PANEL
    prompts = [(p, right - left - 16, 46) for _, p, _ in rows()]
    stamp(grid, brush_mask(prompt, right - left, 50, fit(prompts, 2, 1.9), 2), INK,
          [(PAPER, 2)], left, 14)
    seals = [_seal(key, screens) for key, _ in controls]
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
        mask = brush_mask(action, room, SEAL, min(scale, fit([(action, room, SEAL)], 1)), 1)
        x = start + seal_width + 8 - mask.getbbox()[0]
        stamp(grid, mask, INK, [(PAPER, 2)], x, y)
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
def _pages(menu, hero):
    data = {MENU: menu, HERO: hero}
    screens = [decode(data[bank], bank, base, at) for bank, base, maps, _ in SETS for at in maps]
    clean = drawing(screens[:5])
    result = [page(clean, screens, *row) for row in rows()]
    # The hero screen has the same drawing in another palette.
    table = _translate(clean, screens[5])
    result[5] = [[table[v] for v in row] for row in result[5]]
    return screens, result


def pages(files):
    return _pages(bytes(files[MENU]), bytes(files[HERO]))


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
    before, after = pages(NintendoDSRom.fromFile(str(ROOT / "rom/goemon.nds")).files)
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
