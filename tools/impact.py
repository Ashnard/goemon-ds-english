"""English text for the Goemon Impact battles: phone panel, mail, splash cards.

Everything here is a picture inside six compressed files (im_k00-03, im_k05-06).
Each file starts with load records of 16 bytes, (kind, source | 1<<31, VRAM
address, count); kind 0x20 is an LZ10 block, whose count, when not zero, is its
compressed size.  New blocks are placed in the room the old ones leave, because
a longer file crashes the game.  docs/re/impact.md describes the formats.
"""
from collections import Counter, defaultdict
from functools import lru_cache
import random
import struct

import brushfont
import phonefont
from cardstyle import brush_mask, grown
from check_rom import ROOT
from fontrender import line_mask

SPLASH, PANEL, CARDS, POPUPS, MAIL, ADVERT = 1084, 1085, 1086, 1087, 1088, 1089
FILES = (SPLASH, PANEL, CARDS, POPUPS, MAIL, ADVERT)
SIZES = {0: [(8, 8), (16, 16), (32, 32), (64, 64)], 1: [(16, 8), (32, 8), (32, 16), (64, 32)],
         2: [(8, 16), (8, 32), (16, 32), (32, 64)]}


# ---------------------------------------------------------------- compression

def unhuff(data):
    """Decode the console's 8-bit Huffman format."""
    size = struct.unpack_from("<I", data)[0] >> 8
    tree, stream = 4, 4 + 2 * (data[4] + 1)
    out, node = bytearray(), tree + 1
    while len(out) < size:
        word, = struct.unpack_from("<I", data, stream)
        stream += 4
        for bit in range(31, -1, -1):
            right = word >> bit & 1
            value = data[node]
            child = (node & ~1) + 2 * (value & 63) + 2 + right
            if value & (0x40 if right else 0x80):
                out.append(data[child])
                node = tree + 1
                if len(out) == size:
                    break
            else:
                node = child
    return bytes(out)


def unlz(data, at=0):
    """Decode an LZ10 block; return (bytes, compressed size)."""
    head, = struct.unpack_from("<I", data, at)
    assert head & 255 == 0x10, hex(at)
    out, p = bytearray(), at + 4
    while len(out) < head >> 8:
        flags = data[p]
        p += 1
        for bit in range(8):
            if len(out) >= head >> 8:
                break
            if flags & 0x80 >> bit:
                back = ((data[p] & 15) << 8 | data[p + 1]) + 1
                for _ in range((data[p] >> 4) + 3):
                    out.append(out[-back])
                p += 2
            else:
                out.append(data[p])
                p += 1
    return bytes(out), p - at


def lz(data):
    """Encode LZ10 with the fewest bytes.  Copies never reach back one byte:
    the console writes video memory two bytes at a time and would lose it."""
    data = bytes(data)
    n = len(data)
    best = [(0, 0)] * n
    for i in range(2, n - 2):
        length, where = 2, 0
        while length < 18 and i + length < n:
            at = data.rfind(data[i:i + length + 1], max(0, i - 4096), i + length - 1)
            if at < 0:
                break
            length, where = length + 1, i - at
        best[i] = length, where
    cost, take = [0] * (n + 1), [1] * n
    for i in range(n - 1, -1, -1):
        cost[i] = cost[i + 1] + 9
        for length in range(3, best[i][0] + 1):
            if cost[i + length] + 17 < cost[i]:
                cost[i], take[i] = cost[i + length] + 17, length
    out, i = bytearray(struct.pack("<I", n << 8 | 0x10)), 0
    while i < n:
        flags, body = 0, bytearray()
        for bit in range(8):
            if i >= n:
                break
            if take[i] > 2:
                flags |= 0x80 >> bit
                back = best[i][1] - 1
                body += bytes(((take[i] - 3) << 4 | back >> 8, back & 255))
            else:
                body.append(data[i])
            i += take[i]
        out.append(flags)
        out += body
    assert unlz(out)[0] == data
    return bytes(out)


class NoRoom(AssertionError):
    """A new block does not fit in the file."""


class Packed:
    """A decompressed file whose LZ blocks can be replaced."""
    def __init__(self, raw):
        self.data = bytearray(unlz(raw)[0] if raw[0] == 0x10 else unhuff(raw))
        self.new, self.free = {}, []

    def block(self, at):
        return bytearray(unlz(self.data, at)[0])

    def replace(self, at, content, grown=False):
        old, size = unlz(self.data, at)
        assert grown or len(content) == len(old), (hex(at), len(content), len(old))
        self.new[at] = lz(content)
        self.free.append([at, size])

    def finish(self):
        """Place the new blocks, largest first, in the room the old ones leave.
        The game has no memory for a longer file: one 4 KB over crashed it."""
        limit = len(self.data)
        self.free += self.unused_palettes()
        rooms = []
        for at, size in sorted(self.free):
            if rooms and rooms[-1][0] + rooms[-1][1] + 3 & ~3 == at:
                rooms[-1][1] = at + size - rooms[-1][0]
            else:
                rooms.append([at, size])
        self.free = rooms
        for at, block in sorted(self.new.items(), key=lambda x: -len(x[1])):
            for slot in sorted(self.free, key=lambda s: s[1]):
                if len(block) <= slot[1]:
                    to = slot[0]
                    used = len(block) + 3 & ~3
                    slot[0], slot[1] = to + used, slot[1] - used
                    break
            else:
                raise NoRoom(("no room", hex(at), len(block), self.free))
            self.data[to:to + len(block)] = block
            self.moved(at, to, len(block))
        assert len(self.data) == limit
        return bytes(self.data)

    def unused_palettes(self):
        """Screens come with 16 palettes, of which records of kind 0x18 load
        only the last; the other fifteen are never read."""
        found = set()
        for p in range(0, len(self.data) - 15, 4):
            kind, source, target, count = struct.unpack_from("<4I", self.data, p)
            if (kind, target, count) == (0x18, 15, 16) and source >> 31:
                at = (source & 0x7fffffff) - 0x1e0
                if not any(at < q < at + 0x200 for q in self.sources() if q != at + 0x1e0):
                    found.add(at)
        return [[at, 0x1e0] for at in sorted(found)]

    def sources(self):
        """Everything the load records point at."""
        return {source & 0x7fffffff for source, in struct.iter_unpack("<I", self.data[:0x910])
                if source >> 31 and source & 0x7fffffff < len(self.data)}

    def moved(self, at, to, size):
        key, found = struct.pack("<II", 0x20, at | 1 << 31), 0
        for p in self.records.get(at) or self.find(key):
            count, = struct.unpack_from("<I", self.data, p + 12)
            struct.pack_into("<I", self.data, p + 4, to | 1 << 31)
            if count:
                struct.pack_into("<I", self.data, p + 12, size)
            found += 1
        assert found, hex(at)

    def find(self, key):
        p = self.data.find(key)
        while p >= 0:
            if p % 4 == 0:
                yield p
            p = self.data.find(key, p + 1)

    @property
    def records(self):
        if not hasattr(self, "_records"):
            # Looked up once, before any pointer moves onto another's old place.
            self._records = {at: list(self.find(struct.pack("<II", 0x20, at | 1 << 31)))
                             for at in self.new}
        return self._records


# --------------------------------------------------------------------- pixels

def get(tiles, tile, x, y):
    at = tile * 32 + y * 4 + x // 2
    return tiles[at] >> 4 * (x & 1) & 15


def put(tiles, tile, x, y, value):
    at = tile * 32 + y * 4 + x // 2
    tiles[at] = tiles[at] & (0xf0 if x & 1 == 0 else 0x0f) | value << 4 * (x & 1)


class Sprites:
    """Several sprites seen as one picture; the first one listed is on top."""
    def __init__(self, tiles, entries):
        self.tiles, self.at = tiles, {}
        for x, y, tile, attr in entries:
            x, y = x - (x >> 15 << 16), y - (y >> 15 << 16)
            w, h = SIZES[attr >> 14][attr >> 6 & 3]
            for j in range(h):
                for i in range(w):
                    u = w - 1 - i if attr & 0x10 else i
                    v = h - 1 - j if attr & 0x20 else j
                    where = ((tile & 1023) + v // 8 * (w // 8) + u // 8, u % 8, v % 8)
                    # A pixel hidden by a sprite above it is left alone, but a
                    # clear pixel above lets the one below show.
                    self.at.setdefault((x + i, y + j), []).append(where)
        self.left, self.top = min(x for x, y in self.at), min(y for x, y in self.at)
        self.width = max(x for x, y in self.at) - self.left + 1
        self.height = max(y for x, y in self.at) - self.top + 1

    def __getitem__(self, xy):
        for where in self.at.get((xy[0] + self.left, xy[1] + self.top), ()):
            value = get(self.tiles, *where)
            if value:
                return value
        return 0

    def __setitem__(self, xy, value):
        first, *rest = self.at[xy[0] + self.left, xy[1] + self.top]
        put(self.tiles, *first, value)
        if not value:
            for where in rest:
                put(self.tiles, *where, 0)

    def grid(self):
        return [[self[x, y] for x in range(self.width)] for y in range(self.height)]


def cells(data, start, stop):
    """Sprite groups of an animation table; bit 0 of the last field ends a group."""
    groups, group = {}, []
    for n, at in enumerate(range(start, stop, 8)):
        group.append(struct.unpack_from("<4H", data, at))
        if group[-1][3] & 1:
            groups[n - len(group) + 1] = group
            group = []
    return groups


def unmap(tiles, screen):
    """The picture shown by a tile map, 256 pixels wide."""
    grid = [[0] * 256 for _ in range(len(screen) // 8)]
    for n, (entry,) in enumerate(struct.iter_unpack("<H", screen)):
        for y in range(8):
            for x in range(8):
                grid[n // 32 * 8 + y][n % 32 * 8 + x] = get(
                    tiles, entry & 1023, x ^ 7 * (entry >> 10 & 1), y ^ 7 * (entry >> 11 & 1))
    return grid


def tiles_of(grid):
    for y in range(0, len(grid), 8):
        for x in range(0, len(grid[0]), 8):
            yield bytes(grid[y + j][x + i] | grid[y + j][x + i + 1] << 4
                        for j in range(8) for i in range(0, 8, 2))


def remap(grids, size, palette):
    """One tile set of `size` bytes and a tile map per picture."""
    known, tiles, maps = {bytes(32): 0}, bytearray(32), []
    for grid in grids:
        screen = bytearray()
        for tile in tiles_of(grid):
            if tile not in known:
                known[tile] = len(known)
                tiles += tile
            screen += struct.pack("<H", known[tile] | palette << 12)
        maps.append(screen)
    assert len(tiles) <= size, (len(tiles) // 32, size // 32)
    return tiles + bytes(size - len(tiles)), maps


def ink(mask):
    px = mask.load()
    return [(x, y) for y in range(mask.height) for x in range(mask.width) if px[x, y] > 127]


def small(text, font="ImpactfulBits.ttf", size=13):
    """Pixel-font line as (points, width, height)."""
    points = ink(line_mask(text, size, font)[0])
    left = min(x for x, y in points)
    points = [(x - left, y) for x, y in points]
    return points, max(x for x, y in points) + 1, max(y for x, y in points) + 1


@lru_cache(maxsize=1)
def texts():
    table = defaultdict(dict)
    for row in (ROOT / "translation/impact.tsv").read_text(encoding="utf8").splitlines()[1:]:
        kind, key, text = row.split("\t")
        assert key not in table[kind], row
        table[kind][key] = text
    return table


# ---------------------------------------------------------------- phone panel

# First sprite entry of every button frame that carries a name -> the name's key.
BUTTONS = {0xc5c: "left", 0xc74: "koban", 0xc8c: "right", 0xcac: "moveleft", 0xcdc: "moveright",
           0xcf4: "guard", 0xf0c: "guard", 0xd0c: "special", 0xd24: "special", 0xd3c: "special",
           0xe9c: "special", 0xd54: "grab", 0xf34: "grab", 0xf84: "throw", 0xf5c: "throw",
           0xf9c: "absorb"}
LABEL = range(26, 40)        # rows of a button's name strip, with its lower edge


def panel(raw):
    out = Packed(raw)
    tiles = out.block(0x108c)
    at = {0x73c + 8 * n: group for n, group in cells(out.data, 0x73c, 0x108c).items()}
    # Pressed frames share tiles with the plain ones, so the stripes are read
    # from all of them before any is lettered.
    strips = {}
    for start in BUTTONS:
        group = [(x, y, t & 1023, a) for x, y, t, a in at[start]]
        view = Sprites(tiles, group)
        # The strip's bottom edge is the fixed point: the upper parts of some
        # frames are a pixel or two aside.
        low = max(y for x, y, t, a in group)
        left = min(x for x, y, t, a in group if y == low) - view.left
        strips[start] = view, left, [
            Counter(view[x, y] for x in range(left + 2, left + 60)).most_common(1)[0][0]
            for y in LABEL]
    for start, key in BUTTONS.items():
        view, left, shades = strips[start]
        for y, shade in zip(LABEL, shades):
            for x in range(left + 2, left + 60):
                if view[x, y]:
                    view[x, y] = shade
        name = texts()["button"][key]
        points, w, h = small(name)
        lift = h - small(name.replace("Ñ", "N"))[2]      # the tilde goes above the line
        assert w <= 57, (key, w)
        for x, y in points:
            x, y = left + 1 + (60 - w + 1) // 2 + x, LABEL[0] + 4 - lift + y
            # Ink is two shades below the stripe; the tilde lies on its shaded edge.
            view[x, y] = view[x, y] - 2 if y >= LABEL[0] + 4 else 2
            assert view[x, y] in (2, 3), (key, x, y)
    sign = texts()["sign"]
    # In battle: dark on light; the frame's rows are flat, so its last column
    # inside the edge gives the background.
    view = Sprites(tiles, at[0xd8c])
    stamp_sign(view, sign["battle"], range(1, 39), range(3, 14), 0)
    view = Sprites(tiles, at[0xe34])
    stamp_sign(view, sign["outside"], range(2, 30), range(3, 14), 0, "04B_03__.TTF", 8)
    view = Sprites(tiles, at[0xd74])
    stamp_sign(view, sign["mute"], range(4, 20), range(4, 12), 0)
    # "Receiving mail" lies on top of an empty window.
    group = at[0xfcc][:2]
    view = Sprites(tiles, group)
    for y in range(view.height):
        for x in range(view.width):
            view[x, y] = 0
    points, w, h = small(sign["newmail"])
    for x, y in points:
        view[(view.width - w) // 2 + x, 3 + y] = 4
    out.replace(0x108c, tiles)
    return out.finish()


def stamp_sign(view, text, columns, rows, value, font=None, size=None):
    for y in rows:
        shade = Counter(v for x in columns if (v := view[x, y])).most_common(1)[0][0]
        for x in columns:
            view[x, y] = shade
    lines = text.split("|")
    # Two lines have one clear row between them.
    pitch = (len(rows) + len(lines) - 1) // len(lines)
    for n, words in enumerate(lines):
        if font:
            points, w, h = small(words, font, size)
        else:
            points, w, h = phonefont.points(words), phonefont.width(words), 7
        assert w <= len(columns) and h <= pitch, (text, w, h)
        for x, y in points:
            view[columns[0] + (len(columns) - w) // 2 + x,
                 rows[0] + n * pitch + (pitch - h + 1) // 2 * (len(lines) == 1) + y] = value


# ----------------------------------------------------------------------- mail

SPRITES, STYLUS = 0x1466, range(712, 721)
MAIL_TILES = 0x6000 // 32    # the battle copies this much when a mail opens
INK = 8
SKULL_AT = 33, 48            # the icon of the forbidden button in message 2
SENDER_Y, SUBJECT_Y, FIRST_Y, PITCH = 24, 36, 52, 14


def mail_lines(text):
    sender, subject, *body = text.split("|")
    yield sender, 32, SENDER_Y
    yield subject, 32, SUBJECT_Y
    for n, words in enumerate(body):
        yield words, 24, FIRST_Y + n * PITCH


def tiles_for(words):
    return (phonefont.width(words) + 7) // 8


def chunks(messages):
    """Split every line into sprites' worth of text.  A chunk used twice is
    stored once, so words are the unit; neighbours that only occur together
    are joined where that costs no tiles."""
    lines = [words.split() for text in messages for words, x, y in mail_lines(text)]
    while True:
        uses = Counter(w for row in lines for w in row)
        pairs = Counter(pair for row in lines for pair in zip(row, row[1:]))
        joined = next(((a, b) for (a, b), n in pairs.most_common()
                       if uses[a] == uses[b] == n and phonefont.SKULL not in a + b
                       and tiles_for(a + " " + b) <= tiles_for(a) + tiles_for(b)), None)
        if not joined:
            return lines
        for row in lines:
            for k in range(len(row) - 1, 0, -1):
                if (row[k - 1], row[k]) == joined:
                    row[k - 1:k + 1] = [" ".join(joined)]


def mail(raw):
    """The order of the words in the tiles changes the compressed size by a few
    dozen bytes, so other orders are tried until the file fits."""
    for seed in range(60):
        try:
            return mail_in_order(raw, seed)
        except NoRoom as error:
            last = error
    raise last


def mail_in_order(raw, seed):
    out = Packed(raw)
    old = out.block(0x44)
    groups = cells(out.data, SPRITES, len(out.data) - 7)
    messages = [text for _, text in sorted(texts()["mail"].items(), key=lambda x: int(x[0]))]
    assert len(messages) == 29
    tiles = bytearray(MAIL_TILES * 32)
    fixed = slice(32 * STYLUS[0], 32 * STYLUS[-1] + 32)
    tiles[fixed] = old[fixed]
    room = [[0, STYLUS[0]], [STYLUS[-1] + 1, MAIL_TILES]]

    def place(n):
        slot = next((s for s in room if s[1] - s[0] >= n), None)
        assert slot, "the mail text needs more tiles"
        slot[0] += n
        return slot[0] - n

    lines = chunks(messages)
    skull = next(t & 1023 for x, y, t, a in list(groups.values())[2] if (x, y) == SKULL_AT)
    icon = place(4)
    tiles[32 * icon:32 * icon + 128] = old[32 * skull:32 * skull + 128]
    where = {}
    names = sorted({w for row in lines for w in row})
    if seed:
        random.Random(seed).shuffle(names)
    for words in sorted(names, key=lambda w: -tiles_for(w)):
        if words == phonefont.SKULL:
            continue
        where[words] = place(tiles_for(words))
        for x, y in phonefont.points(words):
            put(tiles, where[words] + x // 8, x % 8, y, INK)
    rows = iter(lines)
    for (start, group), text in zip(groups.items(), messages):
        sprites = []
        for _, x, y in mail_lines(text):
            for words in next(rows):
                if words == phonefont.SKULL:
                    sprites.append((x - 1, y - 4, icon, 0x0044))
                else:
                    at, left, across = where[words], tiles_for(words), x
                    while left:
                        n = 4 if left >= 4 else 2 if left >= 2 else 1
                        sprites.append((across, y, at, {4: 0x4044, 2: 0x4004, 1: 0x0004}[n]))
                        across, at, left = across + 8 * n, at + n, left - n
                x += phonefont.width(words) + 1 + phonefont.SPACE
            assert x < 248, (text, x)
        assert len(sprites) <= len(group), (text, len(sprites), len(group))
        # Spare entries repeat the last sprite, so every group keeps its length.
        sprites += [sprites[-1]] * (len(group) - len(sprites))
        for n, (x, y, t, a) in enumerate(sprites):
            struct.pack_into("<4H", out.data, SPRITES + 8 * (start + n), x, y, t,
                             a | (n == len(group) - 1))
    out.replace(0x44, tiles, grown=True)
    return out.finish()


# --------------------------------------------------- splash cards and captions

def lettering(grid, text, box, high, value, rim=None, thick=1):
    """One brush line centred in box (x, y, w, h).  value is an index or a
    function of the place inside the line, 0-1 across and down."""
    x, y, w, h = box
    mask = brush_mask(text, w, h, high / 10, thick)
    points = ink(mask)
    x0, x1 = min(i for i, j in points), max(i for i, j in points)
    y0, y1 = min(j for i, j in points), max(j for i, j in points)
    if rim is not None:
        for i, j in ink(grown(mask, thick)):
            grid[y + j][x + i] = rim
    for i, j in points:
        grid[y + j][x + i] = value if isinstance(value, int) else value(
            (i - x0) / (x1 - x0 + 1), (j - y0) / (y1 - y0 + 1))


def ramp(*steps):
    return lambda at: steps[int(at * len(steps))]


def picture():
    return [[0] * 256 for _ in range(192)]


BLACK = 15
WEST, EAST = ramp(7, 6, 5, 4, 3, 2, 1), ramp(8, 9, 10, 11, 12, 13, 14)
VERSUS = ramp(2, 3, 4, 5, 6, 7, 7, 6, 5, 4, 3, 2)


def versus(text):
    grid = picture()
    across = lambda colours: lambda u, v: colours(u)
    lettering(grid, "OESTE", (4, 24, 64, 16), 13, across(WEST), BLACK)
    lettering(grid, "ESTE", (188, 24, 64, 16), 13, across(EAST), BLACK)
    lettering(grid, "VS", (92, 40, 76, 48), 38, across(VERSUS), BLACK, 2)
    for side, colours, x in zip(text.split("/"), (WEST, EAST), (4, 126)):
        lines = side.split("|")
        # A title such as "TOUCH ROBOT:" is a smaller line above the name.
        lead = lines.pop(0)[:-1] if lines[0][-1] == ":" else None
        # Rows of whole tiles: the cards share one sheet of 1024.
        y = 104
        if lead:
            lettering(grid, lead, (x, y, 122, 16), 12, across(colours), BLACK)
            y += 16
        for name in lines:
            lettering(grid, name, (x, y, 122, 24), 17, across(colours), BLACK)
            y += 24
    return grid


def splash(raw):
    out = Packed(raw)
    sheets = [0x1ab8, 0x277c, 0x3410, 0x4168]
    tiles = b"".join(out.block(at) for at in sheets)
    table = texts()
    pictures = {int(key, 16): versus(text) for key, text in table["versus"].items()}
    down = {0x6514: (1, 1, 2, 3, 4, 5, 6, 7, 7, 7, 6, 5, 4, 3, 2, 1),
            0x6e38: (1, 1, 2, 2, 3, 3, 4, 5, 6, 7, 7, 7, 6, 5, 4, 3, 2, 1),
            0x71b8: (2, 3, 4, 5, 6, 7, 8, 8, 8, 8, 8, 7, 6, 5, 4, 3, 2)}
    rim = {0x6514: 15, 0x6e38: 10, 0x71b8: 14}
    for at, steps in down.items():
        grid = pictures[at] = picture()
        shade = ramp(*steps)
        lettering(grid, table["call"]["%x" % at], (20, 48, 216, 40), 32,
                  lambda u, v, shade=shade: shade(v), rim[at], 2)
    grid = pictures[0x6898] = unmap(tiles, out.block(0x6898))
    # Keep the aerial and the plate; the plate's corners stay as they are.
    for y in range(50, 94):
        for x in range(107, 186):
            grid[y][x] = 1
    for n, words in enumerate(table["call"]["6898"].split("|")):
        lettering(grid, words, (108, 49 + 22 * n, 77, 24), 17, 0)
    # The bomb warning runs across two screens and scrolls.
    points = phonefont.points(table["warning"]["6bec"])
    left, right = pictures.setdefault(0x6bec, picture()), pictures.setdefault(0x6d1c, picture())
    for x, y in points:
        (left if x < 256 else right)[184 + y][x % 256] = 14
    order = sorted(pictures)
    sheet, maps = remap([pictures[at] for at in order], 0x8000, 15)
    for n, at in enumerate(sheets):
        out.replace(at, sheet[0x2000 * n:0x2000 * n + 0x2000])
    for at, screen in zip(order, maps):
        out.replace(at, screen)
    phone(out)
    return out.finish()


def phone(out):
    """Life and money signs and the mail title in the panel's background."""
    sheet = out.block(0xa94)
    maps = {at: out.block(at) for at in (0x950, 0x1390)}
    grids = {at: unmap(sheet, screen) for at, screen in maps.items()}
    main, title = grids[0x950], grids[0x1390]
    # Battery: light letters on the dark plate, which is shaded at the top.
    word = texts()["sign"]["health"]
    for y in range(11, 22):
        main[y][226:237] = [main[y][225]] * 11
    for x, y in phonefont.points(word):
        main[14 + y][226 + (11 - phonefont.width(word)) // 2 + x] = 14
    # Money: a koban, an oval coin, needs no translation.
    coin = [".####.", "#....#", "#.##.#", "#....#", "#.##.#", "#.##.#", "#....#", "#.##.#", "#....#", ".####."]
    for y in range(167, 177):
        for x in range(172, 180):
            main[y][x] = 8
    for y, row in enumerate(coin):
        for x, dot in enumerate(row):
            if dot == "#" or 0 < y < 9:
                main[167 + y][173 + x] = 14 if dot == "." or y in (0, 9) or x in (0, 5) else 8
    word = texts()["sign"]["inbox"]
    for y in range(12, 24):
        shade = Counter(title[y][100:162]).most_common(1)[0][0]
        for x in range(100, 162):
            title[y][x] = shade
    points = phonefont.points(word)
    for x, y in points:
        title[14 + y][128 - phonefont.width(word) // 2 + x] = 14
    for at, grid in grids.items():
        for (entry,), tile in zip(struct.iter_unpack("<H", maps[at]), tiles_of(grid)):
            if not entry & 0xc00:
                sheet[32 * (entry & 1023):32 * (entry & 1023) + 32] = tile
    for at, grid in grids.items():
        assert unmap(sheet, maps[at]) == grid, hex(at)
    out.replace(0xa94, sheet)


def soft_line(grid, text, box, high, left=False, floor=1):
    """White brush line with grey edges on black; floor is the index of black."""
    x, y, w, h = box
    mask = brush_mask(text, w, h, high / 10, 1, soft=True)
    if left:
        x -= mask.getbbox()[0]
    px = mask.load()
    for j in range(h):
        for i in range(w):
            if px[i, j]:
                grid[y + j][x + i] = floor + round(px[i, j] * (15 - floor) / 255)


def cards(raw):
    out = Packed(raw)
    pictures = {}
    for key, text in texts()["card"].items():
        grid = pictures[int(key, 16)] = picture()
        for y in [*range(16), *range(144, 192)]:
            grid[y] = [1] * 256
        lines = text.split("|")
        note = lines.pop() if len(lines) == 3 else None
        if note:
            for x, y in phonefont.points(note):
                grid[8 + y][(256 - phonefont.width(note)) // 2 + x] = 15
        if len(lines) == 1:
            soft_line(grid, lines[0], (8, 160, 240, 24), 21)
        else:
            soft_line(grid, lines[0], (16, 144, 240, 16), 11, left=True)
            soft_line(grid, lines[1], (8, 160, 240, 24), 21)
    order = sorted(pictures)
    sheet, maps = remap([pictures[at] for at in order], 0x4000, 15)
    out.replace(0x430, sheet[:0x2000])
    out.replace(0x1790, sheet[0x2000:])
    for at, screen in zip(order, maps):
        out.replace(at, screen)
    return out.finish()


# -------------------------------------------------- top-screen names, pop-ups

NAME_BYTES = 7 * 32
RIM = 3


def name_plate(text, right):
    """A 56x8 life-bar name: 5-row capitals in the original's shades, white rim."""
    grid = [[0] * 56 for _ in range(8)]
    points, w, h = small(text, "04B_03__.TTF", 8)
    # The game hides the screen's last 8 columns, and with them this many of ours.
    last = 53 if right else 55
    if w > last - 1:
        # A one-pixel space is enough inside a rim this tight.
        words = [small(word, "04B_03__.TTF", 8) for word in text.split()]
        points, w = [], 0
        for ink_, wide, _ in words:
            points += [(x + w, y) for x, y in ink_]
            w += wide + 2
        w -= 2
    assert w <= last - 1 and h == 5, (text, w, h)
    left = last - w if right else 1
    shades = (9, 7, 7, 6, 6)
    for x, y in points:
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                grid[2 + y + j][left + x + i] = RIM
    for x, y in points:
        grid[2 + y][left + x] = shades[y]
    return b"".join(tiles_of(grid))


# Group in the sprite table -> text key, sprites of the group that hold it, and
# the box for the lettering inside them.
POPS = {530: ("here", slice(0, 1), (0, 0, 32, 16)), 540: ("take", slice(3, 4), (0, 0, 32, 16)),
        545: ("hits", slice(0, 2), (10, 4, 34, 16)),
        645: ("health", slice(1, 2), (0, 0, 16, 16)), 653: ("money", slice(1, 2), (0, 0, 16, 16)),
        661: ("special", slice(1, 2), (0, 0, 16, 16)), 669: ("shield", slice(1, 2), (0, 0, 16, 16)),
        677: ("reading", slice(0, 2), (0, 0, 48, 16)), 679: ("full", slice(0, 1), (0, 0, 32, 16)),
        565: ("ouch", slice(4, 8), (13, 10, 35, 24))}
FLAME, SPLAT = 11, 1


def tiny(grid, points, left, top, shade):
    """Pixel letters with a white rim."""
    for i, j in points:
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if 0 <= left + i + a < len(grid[0]):
                    grid[top + j + b][left + i + a] = RIM
    for i, j in points:
        grid[top + j][left + i] = shade(j)


def pop(tiles, group, key, part, box):
    text = texts()["pop"][key]
    view = Sprites(tiles, group[part])
    x, y, w, h = box
    if key == "ouch":
        # The splash behind the word stays; the sign itself becomes flame.
        for j in range(view.height):
            for i in range(view.width):
                if view[i, j]:
                    view[i, j] = FLAME
    elif key == "hits":
        # A red brush sweep runs under the word.
        for j in range(view.height):
            for i in range(view.width):
                if view[i, j] not in (0, SPLAT):
                    view[i, j] = SPLAT if j >= 20 else 0
    else:
        for j in range(view.height):
            for i in range(view.width):
                if (i, j - view.height) in view.at or (i + view.left, j + view.top) in view.at:
                    view[i, j] = 0
    grid = [[0] * view.width for _ in range(view.height)]
    shade = ramp(9, 9, 8, 7, 6, 6)
    if w == 16 or key == "full":
        points, wide, high = small(text, "04B_03__.TTF", 8)
        assert wide <= w - 1, (text, wide)
        left, top = x + (w - wide + 1) // 2, y + (h - high) // 2
        if w == 16:
            left = 16 - wide         # the plus sign covers the first two columns
        tiny(grid, points, left, top, lambda j: shade(j / high))
    else:
        lettering(grid, text, box, 12 if key != "ouch" else 15, lambda u, v: shade(v), RIM)
    for j, row in enumerate(grid):
        for i, v in enumerate(row):
            if v:
                view[i, j] = v


# The boss-is-stunned pop-up has its own block: five tiles of a gauge, then the
# word as one 32x16 sprite.
STUNNED, STUNNED_WORD = 0x35dc, 5


def stunned(tiles):
    grid = [[0] * 32 for _ in range(16)]
    shade = ramp(9, 9, 8, 7, 6, 6)
    text = texts()["pop"]["stunned"]
    if len(text) < 6:
        lettering(grid, text, (0, 0, 32, 16), 12, lambda u, v: shade(v), RIM)
    else:
        points, wide, high = small(text, "04B_03__.TTF", 8)
        assert wide <= 30, (text, wide)
        tiny(grid, points, (32 - wide) // 2, (16 - high) // 2, lambda j: shade(j / high))
    tiles[32 * STUNNED_WORD:] = b"".join(tiles_of(grid))
    return tiles


def popups(raw):
    out = Packed(raw)
    for key, text in texts()["name"].items():
        at = int(key, 16)
        out.data[at:at + NAME_BYTES] = name_plate(text, at not in (0x3be4, 0x370c))
    tiles = out.block(0xd30)
    groups = cells(out.data, 0x1ed6, 0x3416)
    for start, (key, part, box) in POPS.items():
        pop(tiles, groups[start], key, part, box)
    out.replace(0xd30, tiles)
    out.replace(STUNNED, stunned(out.block(STUNNED)))
    return out.finish()


# ------------------------------------------------- mock advert, time trial

def screen(out, sheet_at, map_at, back, lines):
    """White text on a black page; back is the palette index of black."""
    grid = [[0] * 256 for _ in range(192)]
    for text, y, high in lines:
        soft_line(grid, text, (4, y, 248, high + 8), high, floor=0)
    if back:
        grid = [[back - v for v in row] for row in grid]
    known = {bytes([back * 17]) * 32: 0}
    tiles, screen_ = bytearray(next(iter(known))), bytearray()
    for tile in tiles_of(grid):
        if tile not in known:
            known[tile] = len(known)
            tiles += tile
        screen_ += struct.pack("<H", known[tile])
    size = len(out.block(sheet_at))
    assert len(tiles) <= size, (len(tiles) // 32, size // 32)
    out.replace(sheet_at, tiles + bytes(size - len(tiles)))
    out.replace(map_at, screen_)


def advert(raw):
    out = Packed(raw)
    words = texts()["advert"]
    first, second = words["title"].split("|"), words["sale"].split("|")
    screen(out, 0x14d8, 0x248c, 15, zip(first, (44, 96, 124), (24, 15, 15)))
    screen(out, 0x2888, 0x3680, 0, zip(second, (26, 50, 106, 130), (14, 15, 14, 15)))
    # Time trial: digits and points stay in tiles 0-21, the words follow.
    tiles = out.block(0x2f8)
    groups = cells(out.data, 0xd0, 0x2f8)
    free = 0x16
    tiles[32 * free:0x4c * 32] = bytes(32 * (0x4c - free))

    def label(text, middle, y):
        nonlocal free
        points, w, h = small(text)
        left, n, sprites = middle - w // 2, (w + 7) // 8, []
        for i, j in points:
            put(tiles, free + i // 8, i % 8, j, 1)
        while n:
            k = 4 if n >= 4 else 2 if n >= 2 else 1
            sprites.append((left, y, free, {4: 0x4044, 2: 0x4004, 1: 0x0004}[k]))
            left, free, n = left + 8 * k, free + k, n - k
        return sprites

    def emblem(text, x, y, wide):
        """A brush word 24 pixels high from 32x16 and 32x8 sprites."""
        nonlocal free
        sprites = []
        for i in range(0, wide, 32):
            sprites += [(x + i, y, free, 0x4084), (x + i, y + 16, free + 8, 0x4044)]
            free += 12
        grid = [[0] * wide for _ in range(24)]
        mask = brush_mask(text, wide, 24, 2, 1)
        for i, j in ink(mask):
            grid[j][i] = 12 if (i + j) % 2 else 13
        view = Sprites(tiles, sprites)
        for j, row in enumerate(grid):
            for i, v in enumerate(row):
                view[i, j] = v
        return sprites

    name = words["name"].split("|")
    group = groups[10]
    points = [e for e in group if (e[0], e[1]) in ((182, 141), (159, 141))]
    start = label(words["start"], 178, 81)
    group = points + label(words["best"], 178, 32) + label(words["time"], 178, 112)
    group += emblem(name[0], 50, 88, 32) + emblem(name[1], 34, 114, 64)
    assert free <= 0x4c, hex(free)
    for first_, sprites in ((10, group), (45, start)):
        size = len(groups[first_])
        assert len(sprites) <= size
        sprites = sprites + [sprites[-1]] * (size - len(sprites))
        for n, (x, y, t, a) in enumerate(sprites):
            struct.pack_into("<4H", out.data, 0xd0 + 8 * (first_ + n), x, y, t & 1023,
                             a & ~1 | (n == size - 1))
    out.replace(0x2f8, tiles)
    return out.finish()


@lru_cache(maxsize=1)
def _cached(raws):
    makers = (splash, panel, cards, popups, mail, advert)
    return dict(zip(FILES, (make(raw) for make, raw in zip(makers, raws))))


def files(originals):
    """{file index: new decompressed contents}."""
    return _cached(tuple(bytes(originals[n]) for n in FILES))
