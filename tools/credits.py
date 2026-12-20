"""Replace the 28 scrolling end-credit pages in staffroll.dat.

Overlay 9 holds a resource-descriptor table for the credits scene.  The
entries used for the scrolling text are detected by their 0x653 resource-id
pair.  Each page is a 256x192 tile sheet: 48 words of block indices, a map
of 4x4-tile blocks and a fixed-size tile region.  The original pages are
slices of a horizontal panorama of vertical Japanese columns.  We redraw
each page in place with rotated English columns, keeping the descriptor
offsets, map/tile capacities and palette unchanged.
"""
import itertools
import struct
from functools import lru_cache

from fontrender import (line_mask, bitmap as text_bitmap, PRIMARY_FONT,
                        FALLBACK_FONT)

FILE_ID = 1631
OVERLAY_ID = 9
PAGES = {
    40: ["PRODUCED BY", "GANBARE GOEMON PRODUCTION COMMITTEE"],
    41: ["PLANNING", "SCRIPT", "DIRECTOR", "MADOKA YAMAUCHI"],
    42: ["PROGRAMMER", "TAKANORI MORI", "MASANORI NAGATA", "YUKITO HIROSE",
         "HIROAKI TAKAHASHI", "SHOJI YAMAUCHI", "MASAHIRO YAMAMOTO"],
    43: ["TAKASHI KAMIO", "AKIRA TAMURA", "YOSHITO OHARA", "KENTA AMANO",
         "KEI MUTA"],
    45: ["DESIGNER", "FUMIKO HINO", "TETSUKO OZAKI", "KAZUMASA YONETANI",
         "ATSUKO ICHII", "SHIHO YONEMARU", "MASATO YOSHIMURA", "SAKI NAGASAKA"],
    46: ["NAOYUKI ADA", "YUICHI TAKAHASHI", "TAKASHI UEHARA", "NORIYUKI NAGAI",
         "MANAMI KANEKO", "TOMOKO MOROHOSHI", "MASAMI NAITO", "MOTONOBU YOSHINO"],
    47: ["BACKGROUND ART", "KUSANAGI", "ART DIRECTOR", "NOBUHITO SUE",
         "STAGE LAYOUT", "NAOMI UBUKATA"],
    48: ["COLORING", "YUKI UMINO", "NAOMI UBUKATA", "MANAGEMENT", "YOUJI NAKAZA"],
    50: ["SOUND PRODUCER", "HIDEYUKI SUZUKI", "MUSIC", "YASUHIRO ICHIHASHI"],
    51: ["SOUND EFFECTS", "JUNICHIRO KANEDA", "SOUND PROGRAM", "MAKOTO YAMAKAWA",
         "PACKAGE ART", "INSTRUCTION MANUAL"],
    52: ["PRODUCT ART DIRECTOR", "HIDEAKI SHINKAWA", "MASATO SUZUKI (SMC)",
         "GRAPHIC DESIGNER", "ERIKA YOSHINAGA (SMC)"],
    53: ["SUPPORT", "TAKANORI MOCHIZUKI (SMC)", "MIKI KUSAKABE (SMC)",
         "ILLUSTRATION", "FUMIKO HINO"],
    54: ["KONAMI CORPORATION", "GS CORPORATE HQ", "KEN MATSUMURA",
         "KMJ GS SALES DEPT.", "AZUSA HIRATSUKA", "KMJ MARKETING DEPT.", "IORI SAKAI"],
    55: ["VOICE CAST", "GOEMON / GOEMON IMPACT", "YASUNORI MATSUMOTO",
         "(SIGMA SEVEN)", "EBISUMARU / PLASMA", "KENICHI OGATA",
         "(PRODUCTION BAOBAB)"],
    56: ["SASUKE", "CHIKA SAKAMOTO", "(ARTS VISION)", "YAE", "RUMI KASAHARA",
         "(AONI PRODUCTION)", "OMITSU-CHAN", "SANAE KOBAYASHI",
         "(PRODUCTION BAOBAB)"],
    57: ["DAI-CHANKO", "ETSUNOBU EBISU", "POLICEMAN / CONSTABLE", "MAKOTO YAMAKAWA"],
    58: ["GOEMON PRODUCTION COMMITTEE", "INTERMISSION RAKUGO",
         "RAKUGO STORYTELLER", "UTAMARU KATSURA"],
    59: ["SPECIAL THANKS", "WEEKLY FAMITSU", "HIROKAZU HAMAMURA",
         "WEEKLY FAMITSU", "KATSUAKI KATO"],
    60: ["COMIC BOMBOM", "KYOHEI KUROKAWA", "(MORONZONA)", "AKIHIRO SATO",
         "(ONIBA)", "RYO HASEGAWA", "(MATRYOMECHA)"],
    62: ["PRODUCER", "ETSUNOBU EBISU", "GENERAL PRODUCER", "HIROTAKA ISHIKAWA"],
    63: ["EXECUTIVE PRODUCER", "MOTOYUKI YOSHIOKA"],
    65: ["PRODUCTION DIRECTOR", "MICHIHIRO ISHIZUKA"],
    66: ["KONAMI CORPORATION"],
    67: None,  # final "THE END" card
}
MAX_COLUMN = 24


CREDIT_FONT_SIZE = 16


@lru_cache(maxsize=256)
def _column_image(text):
    """Render a text column rotated clockwise, 16 px wide, values 1/15."""
    assert all(32 <= ord(ch) < 127 for ch in text), text
    raw = None
    for font_name in (PRIMARY_FONT, FALLBACK_FONT):
        candidate = line_mask(text, CREDIT_FONT_SIZE, font_name)
        if candidate is None:
            continue
        _, bw, bh = candidate
        if bh + 2 <= 16 and bw + 2 <= 192:
            raw = candidate
            break
    if raw is None:
        raw = line_mask(text, CREDIT_FONT_SIZE, FALLBACK_FONT)
    if raw is None:
        return ((0,) * 16,) * 2
    mask, bw, bh = raw
    mp = mask.load()
    rotated = [[0] * bh for _ in range(bw)]
    for y in range(bh):
        for x in range(bw):
            if mp[x, y]:
                rotated[x][bh - 1 - y] = 1
    width = bh + 2
    height = bw + 2
    if width > 16 or height > 192:
        # If Comicoro still overflows, shrink that column within the cell.
        for font_name in (PRIMARY_FONT, FALLBACK_FONT):
            for size in range(CREDIT_FONT_SIZE, 5, -1):
                candidate = line_mask(text, size, font_name)
                if candidate is None:
                    continue
                _, bw, bh = candidate
                if bh + 2 <= 16 and bw + 2 <= 192:
                    mask, bw, bh = candidate
                    raw = candidate
                    break
            else:
                continue
            break
        width = bh + 2
        height = bw + 2
        mp = mask.load()
        rotated = [[0] * bh for _ in range(bw)]
        for y in range(bh):
            for x in range(bw):
                if mp[x, y]:
                    rotated[x][bh - 1 - y] = 1
    assert width <= 16 and height <= 192, (text, width, height)
    x0 = (16 - width) // 2
    out = [[0] * 16 for _ in range(height)]
    for y in range(bw):
        for x in range(bh):
            if rotated[y][x]:
                out[y + 1][x0 + x + 1] = 1
    # Outline every stroke edge, including inside enclosed counters.
    for y in range(bw):
        for x in range(bh):
            if not rotated[y][x]:
                continue
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    xx, yy = x0 + x + 1 + dx, y + 1 + dy
                    if 0 <= xx < 16 and 0 <= yy < height and out[yy][xx] == 0:
                        out[yy][xx] = 15
    return tuple(tuple(row) for row in out)


def _wrap(text):
    out, line = [], ""
    for word in text.split(" "):
        cand = word if not line else line + " " + word
        if len(cand) <= MAX_COLUMN:
            line = cand
        else:
            assert len(word) <= MAX_COLUMN, word
            if line:
                out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def _y_options(height):
    centre = (192 - height) // 2
    best = {}
    for y in range(192 - height + 1):
        r0, r1 = y // 32, (y + height - 1) // 32
        mask = ((1 << (r1 - r0 + 1)) - 1) << r0
        dev = abs(y - centre)
        if mask not in best or dev < best[mask][0]:
            best[mask] = (dev, y)
    return [(mask, dev, y) for mask, (dev, y) in sorted(best.items())]


def _layout(columns, max_blocks):
    """Place columns on 16px lanes, minimising occupied 32px blocks."""
    wrapped = []
    for text in columns:
        for part in _wrap(text):
            assert all(32 <= ord(ch) < 127 for ch in part), (text, part)
            wrapped.append(part)
    n = len(wrapped)
    heights = [len(_column_image(text)) for text in wrapped]
    options = [_y_options(h) for h in heights]
    pair_cache = {}

    def group_cost(indices):
        if len(indices) == 1:
            return min((bin(m).count("1"), dev) for m, dev, _ in options[indices[0]])
        key = tuple(sorted(indices))
        if key not in pair_cache:
            best = None
            for m1, d1, _ in options[key[0]]:
                for m2, d2, _ in options[key[1]]:
                    cand = (bin(m1 | m2).count("1"), d1 + d2)
                    if best is None or cand < best:
                        best = cand
            pair_cache[key] = best
        return pair_cache[key]

    if n == 1:
        lanes = [8]
    else:
        target_pitch = 4 if n <= 4 else (2 if n <= 8 else 15 / (n - 1))
        target_span = (n - 1) * target_pitch
        best = None
        for combo in itertools.combinations(range(16), n):
            lanes = sorted(combo, reverse=True)
            groups = {}
            for i, lane in enumerate(lanes):
                groups.setdefault(lane // 2, []).append(i)
            blocks = dev = 0
            for indices in groups.values():
                rows, d = group_cost(indices)
                blocks += rows
                dev += d
            if blocks > max_blocks:
                continue
            span = lanes[0] - lanes[-1]
            gaps = [lanes[i] - lanes[i + 1] for i in range(n - 1)]
            centre = (lanes[0] + lanes[-1]) / 2
            score = (2 * abs(span - target_span)
                     + sum(abs(gap - target_pitch) for gap in gaps)
                     + 1.5 * abs(centre - 7.5) + 0.02 * dev)
            cand = (score, blocks, lanes)
            if best is None or cand < best:
                best = cand
        assert best is not None, ("credits page does not fit", columns)
        lanes = best[2]

    groups = {}
    for i, lane in enumerate(lanes):
        groups.setdefault(lane // 2, []).append(i)
    ys = [None] * n
    for indices in groups.values():
        best = None
        if len(indices) == 1:
            for mask, dev, y in options[indices[0]]:
                key = (bin(mask).count("1"), dev, (y,))
                if best is None or key < best:
                    best = key
        else:
            for m1, d1, y1 in options[indices[0]]:
                for m2, d2, y2 in options[indices[1]]:
                    key = (bin(m1 | m2).count("1"), d1 + d2, (y1, y2))
                    if best is None or key < best:
                        best = key
        for i, y in zip(indices, best[2]):
            ys[i] = y
    return wrapped, [lane * 16 for lane in lanes], ys


def _draw_page(columns, max_blocks):
    grid = [[0] * 256 for _ in range(192)]
    wrapped, xs, ys = _layout(columns, max_blocks)
    for text, x, y in zip(wrapped, xs, ys):
        image = _column_image(text)
        for py, row in enumerate(image):
            for px, value in enumerate(row):
                if value:
                    grid[y + py][x + px] = value
    return grid


def _draw_end_card():
    grid = [[1] * 256 for _ in range(192)]
    text = text_bitmap("THE END", 240, 110, 15, 0, 1, 3)
    x0 = (256 - 240) // 2
    y0 = (192 - 110) // 2
    for y, row in enumerate(text):
        for x, value in enumerate(row):
            if value != 1:
                grid[y0 + y][x0 + x] = value
    return grid


def _encode(grid, tile_capacity, map_blocks):
    def tile_bytes(tx, ty):
        out = bytearray()
        for y in range(8):
            row = grid[ty * 8 + y]
            for x in range(0, 8, 2):
                out.append(row[tx * 8 + x] | (row[tx * 8 + x + 1] << 4))
        return bytes(out)

    tiles = [bytes(32)]
    tile_map = {bytes(32): 0}
    screen_blocks = []
    for by in range(6):
        for bx in range(8):
            block = []
            for j in range(4):
                for i in range(4):
                    data = tile_bytes(bx * 4 + i, by * 4 + j)
                    if data not in tile_map:
                        tile_map[data] = len(tiles)
                        tiles.append(data)
                    block.append(tile_map[data])
            screen_blocks.append(tuple(block))
    blank = (0,) * 16
    blocks = [blank]
    block_map = {blank: 0}
    aux = []
    for block in screen_blocks:
        if block not in block_map:
            block_map[block] = len(blocks)
            blocks.append(block)
        aux.append(block_map[block])
    assert len(blocks) <= map_blocks
    assert len(tiles) * 32 <= tile_capacity
    out = bytearray(struct.pack("<48H", *aux))
    for block in blocks:
        for index in block:
            out += struct.pack("<H", 0x3000 | index)
    out += bytes(map_blocks * 32 - (len(blocks) * 32))
    for data in tiles:
        out += data
    out += bytes(tile_capacity - len(tiles) * 32)
    return bytes(out)


def page_info(rom):
    overlay = rom.loadArm9Overlays()[OVERLAY_ID].data
    data = rom.files[FILE_ID]
    starts = [i for i in range(0, len(overlay) - 8, 4)
              if struct.unpack_from("<II", overlay, i) == (0x653, 0x653)]
    result = {}
    for page in range(40, 68):
        values = struct.unpack_from("<10I", overlay, starts[page])
        tiles = values[2] - 0x80000000
        palette = values[3] - 0x80000000
        mapping = values[4] - 0x80000000
        aux = values[5] - 0x80000000
        meta = values[6] - 0x80000000
        tile_capacity = struct.unpack_from("<I", data, meta)[0]
        used = max(struct.unpack_from("<48H", data, aux)) + 1
        assert mapping == aux + 0x60
        assert (tiles - mapping) % 32 == 0
        blocks = (tiles - mapping) // 32
        assert used <= blocks
        assert tile_capacity % 32 == 0
        result[page] = dict(tiles=tiles, palette=palette, map=mapping, aux=aux,
                            blocks=blocks, tile_capacity=tile_capacity)
    return result


def writes(rom):
    from interface import overridden_sections
    if "credits" in overridden_sections():
        return {}
    info = page_info(rom)
    out = {}
    for page, columns in PAGES.items():
        p = info[page]
        if columns is None:
            grid = _draw_end_card()
        else:
            grid = _draw_page(columns, p["blocks"] - 1)
        payload = _encode(grid, p["tile_capacity"], p["blocks"])
        assert len(payload) == 0x60 + p["blocks"] * 32 + p["tile_capacity"]
        out[FILE_ID, p["aux"]] = payload
    return out
