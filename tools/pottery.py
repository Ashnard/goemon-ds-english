"""Pottery minigame text graphics (tubo2d.dat, file 1634).

Layout of tubo2d.dat (no header; offsets are fixed in the minigame code):
- Four full-screen BG images at 0x0, 0x6680, 0xcd00 and 0x13380. Each holds
  768 4bpp tile slots (0x6000 bytes, slot 0 blank), the 16-colour palette
  (32 bytes, never written: without it the screen is black), then 768 u16 BG entries in
  48 blocks of 4x4 tiles (tile | 0x400 hflip | 0x800 vflip | palette << 12),
  then 48 u16 block numbers (always 0..47). Same block layout as the controls
  screens in interface.py.
- 53 sprite cells at 0x19a00: s16 x, s16 y, u16 tile | palette << 12,
  u16 shape << 14 | size << 6 | 5. Their 1D 4bpp tiles start at 0x19ba8.
- Effects cells at 0x20a30 (same record), tiles from 0x20b38; cell 16 is コスレ!.
- Streamed sprites: descriptors at 0x26d98 (16 bytes: u16 3, 1, 1, 0, u32 first
  cell, u32 upload list), cells at 0x27014, uploads {u32 source, u32 VRAM offset,
  u16 size, u16 1}. Each list is contiguous in the file, so tile t of a sprite
  set sits at its base + 32 * t: the ranks, 開始, the three 64x64 grade stamps
  and the 256x64 スタート banner (see SETS).

English comes from translation/pottery.tsv and is lettered with the project
pixel fonts: large words with cardstyle's brush lettering, small text with
GrapeSoda 16 px, and Microserif 10 px for the 16x16 icons.
Japanese pixels are removed by filling from neighbouring art in the same row
(wood, frames, banners) or along the paper's diagonal grain, so only the old
lettering changes.

    python -X utf8 tools/pottery.py preview   # work/pottery/*.png, original | English
"""
import struct
import sys

from PIL import Image, ImageDraw

from cardstyle import brush_mask, fit, stamp
from check_rom import ROOT
from fontrender import _font

FILE = 1634
SCREENS = (0x0, 0x6680, 0xcd00, 0x13380)
SLOTS, PALETTE, MAP = 768, 0x6000, 0x6020
CELLS, CELL_COUNT, CELL_TILES = 0x19a00, 53, 0x19ba8
STAMPS = {"stamp_great": 0x29614, "stamp_good": 0x29e14, "stamp_fail": 0x2a614}
EFFECT_CELLS, EFFECT_TILES = 0x20a30, 0x20b38
CELL_TABLE = 0x27014
SETS = {  # tsv id -> (first cell, tile base, width, height)
    "rank1": (0, 0x27114, 96, 48), "rank2": (6, 0x27a14, 80, 48),
    "rank3": (12, 0x28194, 80, 48), "rank4": (18, 0x28914, 96, 48),
    "begin": (24, 0x29214, 64, 32), "start": (28, 0x2ae14, 256, 64)}
SIZE = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
        (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
        (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}
FONT = "GrapeSoda.ttf"
SMALL = "Microserif.ttf"


def texts():
    rows = (ROOT / "translation/pottery.tsv").read_text(encoding="utf8").splitlines()[1:]
    out = {}
    for row in rows:
        cols = row.split("\t")
        assert len(cols) == 3, row
        out[cols[0]] = cols[2]
    return out


# --- tiles -------------------------------------------------------------------
def tile_rows(d, off):
    return [[(d[off + 4 * y + x // 2] >> (4 * (x % 2))) & 15 for x in range(8)] for y in range(8)]


def pack_rows(rows):
    return bytes(rows[y][x] | rows[y][x + 1] << 4 for y in range(8) for x in range(0, 8, 2))


def blank(w, h, v=0):
    return [[v] * w for _ in range(h)]


def put(grid, x, y, rows):
    for j, row in enumerate(rows):
        grid[y + j][x:x + len(row)] = row


def sub(grid, x, y, w=8, h=8):
    return [row[x:x + w] for row in grid[y:y + h]]


# --- full screens --------------------------------------------------------------
def decode_screen(d, base):
    m = base + MAP
    grid = blank(256, 192)
    entries = []
    for j in range(48):
        b = struct.unpack_from("<H", d, m + 1536 + 2 * j)[0]
        assert b == j, (hex(base), j, b)
        for k in range(16):
            p = 2 * (b * 16 + k)
            a = struct.unpack_from("<H", d, m + p)[0]
            assert (a & 1023) < SLOTS
            t = tile_rows(d, base + 32 * (a & 1023))
            if a & 0x400:
                t = [r[::-1] for r in t]
            if a & 0x800:
                t = t[::-1]
            x, y = j % 8 * 32 + k % 4 * 8, j // 8 * 32 + k // 4 * 8
            put(grid, x, y, t)
            entries.append((p, x, y, a & 0xf000))
    return grid, entries


def encode_screen(grid, entries):
    """Re-deduplicate the screen (flips included) into its own 768 tile slots."""
    order = [bytes(32)]
    index = {order[0]: 0}
    entry_map = bytearray(1536)
    for p, x, y, pal in entries:
        raw = sub(grid, x, y)
        hit = None
        for flag, fx, fy in ((0, 0, 0), (0x400, 1, 0), (0x800, 0, 1), (0xc00, 1, 1)):
            v = [r[::-1] for r in raw] if fx else raw
            v = v[::-1] if fy else v
            key = pack_rows(v)
            if key in index:
                hit = index[key] | flag
                break
        if hit is None:
            key = pack_rows(raw)
            index[key] = hit = len(order)
            order.append(key)
        assert len(order) <= SLOTS, "screen needs more than 768 tiles"
        struct.pack_into("<H", entry_map, p, pal | hit)
    return b"".join(order).ljust(SLOTS * 32, b"\0"), bytes(entry_map)


# --- sprites -------------------------------------------------------------------
def cells(d):
    return [struct.unpack_from("<hhHH", d, CELLS + 8 * i) for i in range(CELL_COUNT)]


def cell_span(cell):
    x, y, t, f = cell
    w, h = SIZE[(f >> 14, (f >> 6) & 3)]
    first = CELL_TILES + 32 * (t & 1023)
    return first, first + w * h // 2, w, h


def decode_sprite(d, off, w, h):
    grid = blank(w, h)
    for i in range(w * h // 64):
        put(grid, i % (w // 8) * 8, i // (w // 8) * 8, tile_rows(d, off + 32 * i))
    return grid


def encode_sprite(grid):
    w, h = len(grid[0]), len(grid)
    return b"".join(pack_rows(sub(grid, i % (w // 8) * 8, i // (w // 8) * 8))
                    for i in range(w * h // 64))


# --- removing the Japanese -----------------------------------------------------
def dilate(mask, n=1):
    h, w = len(mask), len(mask[0])
    for _ in range(n):
        out = [row[:] for row in mask]
        for y in range(h):
            for x in range(w):
                if mask[y][x]:
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            if 0 <= y + dy < h and 0 <= x + dx < w:
                                out[y + dy][x + dx] = True
        mask = out
    return mask


def text_mask(grid, box, values, grow=1):
    """Pixels inside box whose index is in values, grown by `grow`."""
    x0, y0, x1, y1 = box
    h, w = len(grid), len(grid[0])
    mask = [[False] * w for _ in range(h)]
    for y in range(y0, y1):
        for x in range(x0, x1):
            mask[y][x] = grid[y][x] in values
    mask = dilate(mask, grow)
    for y in range(h):
        for x in range(w):
            if not (x0 <= x < x1 and y0 <= y < y1):
                mask[y][x] = False
    return mask


def fill(grid, mask, steps, allowed=range(16)):
    """Replace masked pixels with the nearest unmasked pixel along `steps`
    that has one of the `allowed` values."""
    h, w = len(grid), len(grid[0])
    out = [row[:] for row in grid]
    for y in range(h):
        for x in range(w):
            if not mask[y][x]:
                continue
            for n in range(1, max(w, h)):
                found = None
                for dx, dy in steps:
                    xx, yy = x + dx * n, y + dy * n
                    if 0 <= xx < w and 0 <= yy < h and not mask[yy][xx] and grid[yy][xx] in allowed:
                        found = grid[yy][xx]
                        break
                if found is not None:
                    out[y][x] = found
                    break
    grid[:] = out


ROW = ((-1, 0), (1, 0))           # wood grain, banners and frame edges
GRAIN = ((1, -1), (-1, 1))        # the paper's diagonal streaks


def erase(grid, box, values, steps, grow=1, allowed=range(16)):
    fill(grid, text_mask(grid, box, values, grow), steps, allowed)


def copy(grid, box, clean):
    """Cover box with the same rows of the untouched art that starts at x = clean."""
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        grid[y][x0:x1] = grid[y][clean:clean + x1 - x0]


def repaper(grid, box):
    """Repaint a button's paper as a clean vertical gradient.

    Each row takes the commoner of the box's two paper colours (its two
    commonest indices above 4; ink and shadow are 0-4 on every button
    palette) over a five-row window, which keeps the top-to-bottom shade.
    """
    from collections import Counter
    x0, y0, x1, y1 = box
    every = Counter(v for y in range(y0, y1) for v in grid[y][x0:x1] if v > 4)
    paper = {v for v, _ in every.most_common(2)}
    rows = [[v for v in grid[y][x0:x1] if v in paper] for y in range(y0, y1)]
    for n, y in enumerate(range(y0, y1)):
        window = [v for r in rows[max(0, n - 2):n + 3] for v in r]
        value = Counter(window).most_common(1)[0][0]
        for x in range(x0, x1):
            grid[y][x] = value


# --- lettering -----------------------------------------------------------------
def line_points(text, font=FONT, size=16):
    """Ink pixels of one line relative to its left edge and baseline."""
    f = _font(font, size)
    l, t, r, b = f.getbbox(text, anchor="ls")
    img = Image.new("L", (r - l + 2, b - t + 2), 0)
    draw = ImageDraw.Draw(img)
    draw.fontmode = "1"
    draw.text((1 - l, 1 - t), text, font=f, anchor="ls", fill=255)
    px = img.load()
    pts = [(x - 1, y - 1 + t) for y in range(img.height) for x in range(img.width) if px[x, y]]
    return pts, r - l


def cap_height(font=FONT, size=16):
    return -_font(font, size).getbbox("H", anchor="ls")[1]


def draw(grid, pts, ox, oy, fg, rim):
    h, w = len(grid), len(grid[0])
    if rim is not None:
        ink = set((ox + x, oy + y) for x, y in pts)
        for x, y in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    xx, yy = x + dx, y + dy
                    if (xx, yy) not in ink and 0 <= xx < w and 0 <= yy < h:
                        grid[yy][xx] = rim
    for x, y in pts:
        if 0 <= ox + x < w and 0 <= oy + y < h:
            grid[oy + y][ox + x] = fg


def letter(grid, text, box, fg, rim=None, font=FONT, size=16, pitch=None, align="center"):
    """Letter `text` ('|' = new line) centred in box=(x, y, w, h)."""
    x, y, w, h = box
    lines = text.split("|")
    cap = cap_height(font, size)
    pitch = pitch or cap + 4
    block = cap + pitch * (len(lines) - 1)
    base = y + (h - block) // 2 + cap
    for n, line in enumerate(lines):
        pts, lw = line_points(line, font, size)
        assert lw + (2 if rim is not None else 0) <= w, (line, lw, w)
        ox = x + (w - lw) // 2 if align == "center" else x
        draw(grid, pts, ox, base + n * pitch, fg, rim)


def stack(grid, text, box, fg, pitch=None):
    """Letter a word vertically, one centred brush capital per row (tall buttons)."""
    x, y, w, h = box
    pitch = pitch or min(12, h // len(text))
    top = y + (h - pitch * len(text)) // 2
    for n, ch in enumerate(text):
        stamp(grid, brush_mask(ch, w, pitch, 1.1, 0), fg, (), x, top + n * pitch)


# --- the edits -----------------------------------------------------------------
INK = {1, 2, 3}

RULES = [  # (tsv id, numeral, first baseline) aligned with the original swirls
    ("rule1", "1", 54), ("rule2", "2", 70), ("rule3", "3", 114), ("rule4", "4", 142)]


def edit_screen(n, g, t):
    if n == 0:   # お手本 header of the hanging model board
        copy(g, (51, 27, 72, 31), 22)       # readings over the paper's top edge
        copy(g, (72, 27, 93, 31), 22)
        erase(g, (26, 31, 94, 63), INK | {4, 5, 8, 9, 10, 11, 12, 13}, GRAIN, allowed={14, 15})
        brush(g, t["model"], (27, 32, 65, 30), 1)
    elif n == 1:  # 土を選んでください plaque
        erase(g, (14, 4, 197, 38), {1, 15, 14, 13, 12, 3}, ROW, grow=1)
        brush(g, t["choose"], (12, 6, 180, 30), 3, [(15, 2)])
    elif n == 2:  # 傾き / 速さ gauge captions
        for key, x0, x1, clean in (("tilt", 14, 54, 60), ("speed", 137, 171, 76)):
            copy(g, (x0, 0, x1, 11), clean)
            for y in range(10 if key == "speed" else 11, 21):
                g[y][x0:x1] = [14] * (x1 - x0)
            brush(g, t[key], (x0 - 1, 2, 46, 17), 1, [(15, 1)], 1.2)
    elif n == 3:  # つぼ作りの心得 rules board
        erase(g, (64, 6, 190, 31), {14, 15, 13, 12}, ROW, grow=1)
        brush(g, t["rules_title"], (62, 7, 132, 23), 15, [(4, 1)], 1.6)
        for x0, x1, clean in ((26, 45, 184), (66, 119, 170), (142, 167, 204)):
            copy(g, (x0, 33, x1, 42), clean)
        erase(g, (22, 42, 236, 176), {1, 2, 3, 6}, GRAIN, grow=1, allowed={13, 14, 15})
        # Loose specks of the old lettering, clear of the swirls and the torn edge.
        erase(g, (50, 42, 226, 165), set(range(13)), GRAIN, grow=0, allowed={13, 14, 15})
        erase(g, (22, 42, 50, 165), {4, 5, 7, 8}, GRAIN, grow=0, allowed={11, 12, 13, 14, 15})
        for key, num, base in RULES:
            pts, lw = line_points(num + ".")
            draw(g, pts, 36 - lw // 2, base, 1, None)
            for k, line in enumerate(t[key].split("|")):
                pts, lw = line_points(line)
                assert 52 + lw <= 236, line
                draw(g, pts, 52, base + k * 14, 1, None)


SPRITES = {  # cell index -> (tsv id, how)
    1: "red", 3: "black", 5: "super",
    6: "done", 7: "done", 8: "redo", 9: "redo",
    10: "time", 11: "time",
    12: "grade_great", 13: "grade_good", 14: "grade_fail",
    15: "pottery", 16: "imaemon",
    47: "kyu", 48: "dan", 49: "danger",
    50: "ok", 51: "ok",
}


def edit_cells(d, t):
    """Return {cell index: new grid} for every edited cell."""
    cs = cells(d)
    grids = {i: decode_sprite(d, *(cell_span(cs[i])[0:1] + cell_span(cs[i])[2:4])) for i in SPRITES}
    out = {}
    for i in (1, 3, 5):        # clay names: dark lettering, white rim, transparent
        g = blank(64, 32)
        brush(g, t[SPRITES[i]], (0, 0, 64, 32), 1, [(15, 2)])
        out[i] = g
    for i in (6, 7, 8, 9):     # tall DONE / REDO buttons: keep the frame, clear the paper
        g = grids[i]
        repaper(g, (5, 5, 29, 59))
        stack(g, t[SPRITES[i]], (5, 5, 24, 54), 1)
        out[i] = g
    for i in (50, 51):         # square OK buttons
        g = grids[i]
        # The reading けってい runs over the frame: copy clean frame from the left.
        for y in (2, 3, 28, 29, 30):
            for x in range(21, 30):
                g[y][x] = g[y][x - 12]
        repaper(g, (5, 4, 30, 28))
        brush(g, t["ok"], (6, 5, 22, 22), 1)
        out[i] = g
    # TIME: one 64x16 label split over cell 11 (left) and cell 10 (right)
    whole = blank(64, 16)
    brush(whole, t["time"], (0, 0, 64, 16), 1, [(15, 1)])
    out[11] = [row[:32] for row in whole]
    out[10] = [row[32:] for row in whole]
    for i in (12, 13, 14):     # small graded seals: keep the ring, re-letter inside
        g = grids[i]
        for y in range(16):
            for x in range(16):
                if (x - 7.5) ** 2 + (y - 7.5) ** 2 < 6.2 ** 2:
                    g[y][x] = 14
        letter(g, t[SPRITES[i]], (3, 3, 10, 10), 1, None, SMALL, 10)
        out[i] = g
    for i in (15, 16):         # signboard halves: IMAEMON | POTTERY
        g = grids[i]
        # Plain paper (index 14) inside the frame; cell 16 is the left half.
        xs = range(7, 64) if i == 16 else range(0, 56)
        for y in range(5, 21):   # stop above the hanging tab
            for x in xs:
                g[y][x] = 14
        brush(g, t[SPRITES[i]], (xs[0] + (1 if i == 16 else 4), 5, len(xs) - 5, 16), 1, limit=1.3)
        out[i] = g
    for i in (47, 48):         # rank units after the big digits
        g = blank(32, 32)
        brush(g, t[SPRITES[i]], (0, 0, 32, 32), 1, [(15, 2)])
        out[i] = g
    g = blank(16, 16)          # red 危 at the end of the tilt gauge
    brush(g, t["danger"], (0, 0, 16, 16), 1, limit=3.0)
    out[49] = g
    return out


def edit_stamps(d, t):
    out = {}
    for key, off in STAMPS.items():
        g = decode_sprite(d, off, 64, 64)
        # Keep only the brush ring: pixels at radius >= 29, plus band pixels
        # (radius 27..29) connected to them; everything inside goes.
        r = [[((x - 31.5) ** 2 + (y - 31.5) ** 2) ** 0.5 for x in range(64)] for y in range(64)]
        keep = {(x, y) for y in range(64) for x in range(64) if g[y][x] and r[y][x] >= 29}
        todo = list(keep)
        while todo:
            x, y = todo.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if (0 <= xx < 64 and 0 <= yy < 64 and (xx, yy) not in keep
                        and g[yy][xx] and r[yy][xx] >= 27):
                    keep.add((xx, yy))
                    todo.append((xx, yy))
        for y in range(64):
            for x in range(64):
                if (x, y) not in keep and r[y][x] < 29:
                    g[y][x] = 0
        brush(g, t[key], (7, 14, 50, 36), 15, limit=3.0)
        out[key] = g
    return out


def set_cells(d, key):
    """[(x, y, w, h, file offset)] of one streamed sprite set, from its top-left corner."""
    first, base, width, height = SETS[key]
    recs, p = [], CELL_TABLE + 8 * first
    while not recs or not recs[-1][3] & 1:
        recs.append(struct.unpack_from("<hhHH", d, p))
        p += 8
    x0, y0 = min(r[0] for r in recs), min(r[1] for r in recs)
    out = []
    for x, y, t, f in recs:
        w, h = SIZE[(f >> 14, (f >> 6) & 3)]
        out.append((x - x0, y - y0, w, h, base + 32 * (t & 1023)))
    assert max(c[0] + c[2] for c in out) == width and max(c[1] + c[3] for c in out) == height
    return out


def decode_set(d, key):
    g = blank(*SETS[key][2:])
    for x, y, w, h, off in set_cells(d, key):
        put(g, x, y, decode_sprite(d, off, w, h))
    return g


def brush(g, text, box, ink, rims=(), limit=2.0, squeeze=0.75):
    """Letter `text` in box=(x, y, w, h) as large as fits, up to `limit`."""
    x, y, w, h = box
    halo = sum(n for _, n in rims)
    scale = fit([(text, w, h)], halo, limit, squeeze)
    mask = brush_mask(text, w, h, scale, halo)
    stamp(g, mask, ink(mask) if callable(ink) else ink, rims, x, y)


def fade(mask):
    """The rank titles' white-to-grey fade, restarted on every line."""
    steps = (15, 14, 13, 11, 10, 9, 8)
    rows = [any(mask.crop((0, y, mask.width, y + 1)).tobytes()) for y in range(mask.height)]
    out, y = {}, 0
    while y < len(rows):
        if rows[y]:
            end = y
            while end < len(rows) and rows[end]:
                end += 1
            for n in range(y, end):
                out[n] = steps[(n - y) * len(steps) // (end - y)]
            y = end
        y += 1
    return lambda y: out.get(y, 15)


def edit_rank(g, text):
    """Rank titles: the original's vertical fade on a heavy dark rim."""
    w, h = len(g[0]), len(g)
    g[:] = blank(w, h)
    brush(g, text, (0, 0, w, h), fade, [(1, 2)], 2.8, 0.55)


def edit_begin(g, text):
    g[:] = blank(64, 32)
    brush(g, text, (0, 0, 64, 32), 1, [(15, 2), (1, 1)])


def edit_start(g, text):
    """The weave repeats every 32 px: rebuild it under the word, keep the button icon."""
    for y in range(16, 48):
        for x in range(64, 158):
            g[y][x] = g[y][32 + x % 32]
    brush(g, text, (66, 17, 90, 30), 3, [(15, 2), (2, 1)])


def edit_sets(d, t):
    out = {}
    for key in SETS:
        g = decode_set(d, key)
        (edit_rank if key.startswith("rank") else {"begin": edit_begin, "start": edit_start}[key])(g, t[key])
        out[key] = g
    return out


def rub_span(d):
    x, y, t, f = struct.unpack_from("<hhHH", d, EFFECT_CELLS + 8 * 16)
    assert SIZE[(f >> 14, (f >> 6) & 3)] == (32, 16)
    return EFFECT_TILES + 32 * (t & 1023)


def edit_rub(t):
    g = blank(32, 16)
    brush(g, t["rub"], (0, 0, 32, 16), 1, [(15, 1)])
    return g


# --- build interface -------------------------------------------------------------
def writes(files):
    """{(file index, offset): bytes} for tools/build.py and tools/verify.py."""
    d = files[FILE]
    t = texts()
    out = {}
    for n, base in enumerate(SCREENS):
        g, entries = decode_screen(d, base)
        edit_screen(n, g, t)
        tiles, entry_map = encode_screen(g, entries)
        out[(FILE, base)] = tiles
        out[(FILE, base + MAP)] = entry_map
    cs = cells(d)
    edited = edit_cells(d, t)
    spans = {i: cell_span(c) for i, c in enumerate(cs)}
    for i, g in edited.items():
        a, b, w, h = spans[i]
        assert (len(g[0]), len(g)) == (w, h), i
        for j, (c, e, *_rest) in spans.items():
            if j not in edited and j != i:
                assert e <= a or c >= b, f"cell {i} shares tiles with unedited cell {j}"
        out[(FILE, a)] = encode_sprite(g)
    for key, g in edit_stamps(d, t).items():
        out[(FILE, STAMPS[key])] = encode_sprite(g)
    for key, g in edit_sets(d, t).items():
        for x, y, w, h, off in set_cells(d, key):
            out[(FILE, off)] = encode_sprite(sub(g, x, y, w, h))
    out[(FILE, rub_span(d))] = encode_sprite(edit_rub(t))
    # Cells drawn from the same tiles must agree.
    seen = {}
    for (f, off), data in sorted(out.items()):
        for o, old in seen.items():
            if o < off + len(data) and off < o + len(old):
                assert o == off and old == data, f"overlapping pottery writes at {o:x}/{off:x}"
        seen[off] = data
        for base in SCREENS:
            assert off + len(data) <= base + PALETTE or off >= base + MAP, "pottery palette overwritten"
    return out


# --- preview -------------------------------------------------------------------
LEVEL = [v * 17 for v in range(16)]


def _img(grid, z):
    h, w = len(grid), len(grid[0])
    im = Image.new("L", (w, h))
    im.putdata([LEVEL[v] for row in grid for v in row])
    return im.resize((w * z, h * z), Image.NEAREST)


def preview(out_dir=ROOT / "work/pottery"):
    from ndspy.rom import NintendoDSRom
    out_dir.mkdir(parents=True, exist_ok=True)
    files = NintendoDSRom.fromFile(str(ROOT / "rom/goemon.nds")).files
    d = bytearray(files[FILE])
    new = bytearray(d)
    for (f, off), data in writes(files).items():
        new[off:off + len(data)] = data
    for n, base in enumerate(SCREENS):
        a, _ = decode_screen(d, base)
        b, _ = decode_screen(new, base)
        im = Image.new("L", (256 * 4 + 8, 192 * 2), 40)
        im.paste(_img(a, 2), (0, 0))
        im.paste(_img(b, 2), (512 + 8, 0))
        im.save(out_dir / f"screen{n}.png")
    rows = []
    for i in sorted(SPRITES):
        a, b, w, h = cell_span(cells(d)[i])
        rows.append((decode_sprite(d, a, w, h), decode_sprite(new, a, w, h)))
    for key, off in STAMPS.items():
        rows.append((decode_sprite(d, off, 64, 64), decode_sprite(new, off, 64, 64)))
    z = 4
    W = 2 * 64 * z + 3 * 8
    H = sum(max(len(a), 16) * z + 8 for a, _ in rows)
    sheet = Image.new("L", (W, H), 60)
    y = 0
    for a, b in rows:
        sheet.paste(_img(a, z), (8, y))
        sheet.paste(_img(b, z), (16 + 64 * z, y))
        y += max(len(a), 16) * z + 8
    sheet.save(out_dir / "sprites.png")
    sheet = Image.new("L", (2 * 256 * 2 + 8, 6 * 132), 60)
    for n, key in enumerate([*SETS, None]):
        for side, src in enumerate((d, new)):
            g = decode_set(src, key) if key else decode_sprite(src, rub_span(d), 32, 16)
            y = min(n, 5) * 132
            sheet.paste(_img(g, 2), (side * 520 + (0 if key else 220), y if key else 0))
    sheet.save(out_dir / "sets.png")
    print("wrote", out_dir)


if __name__ == "__main__":
    if sys.argv[1:] == ["preview"]:
        preview()
    else:
        print(__doc__)
