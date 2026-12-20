"""Shared chapter-card ordinal labels: 1st Chapter ... 7th Chapter, Final Chapter.

The game draws three 64x64 label sprites per card.  This variant uses the full
three-window 192-pixel label line at double the recommended font size for every
character: a unique ordinal prefix ("1st".."7th", "Final") in the left 64px
window and the shared "Chapter" suffix split across the two right windows.
"""
from functools import lru_cache

from PIL import Image, ImageDraw

from fontrender import _font, PRIMARY_FONT, recommended_size

LABEL_FONT = PRIMARY_FONT
LABELS = [
    ("1st", "Chapter"),
    ("2nd", "Chapter"),
    ("3rd", "Chapter"),
    ("4th", "Chapter"),
    ("5th", "Chapter"),
    ("6th", "Chapter"),
    ("7th", "Chapter"),
    ("Final", "Chapter"),
]

SPRITE_W = SPRITE_H = 64
# Slots: 0-7 = 1st..7th/Final prefix sprites, 8/9 = shared Chapter suffix
# halves, 10 = blank.  A row uses [prefix, suffix_left, suffix_right].
SUFFIX_LEFT_SLOT = 8
SUFFIX_RIGHT_SLOT = 9
PREFIX_SLOTS = list(range(8))
BLANK_SLOT = 10

# env_eyecatch.dat object-entry offsets for the eleven label sprites.
LABEL_ENTRIES = {
    0: 0x11680, 1: 0x11690, 2: 0x11480, 3: 0x116a0, 4: 0x116b0,
    5: 0x11490, 6: 0x11380, 7: 0x116c0, 8: 0x116d0, 9: 0x114a0,
    10: 0x116e0,
}


def _outline_grid(mask, width, height, fg=6, rim=1):
    points = []
    mp = mask.load()
    for y in range(height):
        for x in range(width):
            if mp[x, y]:
                points.append((x, y))
    grid = [[0] * width for _ in range(height)]
    for x, y in points:
        grid[y][x] = fg
    # Outline every stroke edge, including inside enclosed counters.
    for x, y in points:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                gx, gy = x + dx, y + dy
                if (0 <= gx < width and 0 <= gy < height
                        and grid[gy][gx] == 0):
                    grid[gy][gx] = rim
    return grid


@lru_cache(maxsize=128)
def layout(font_name=None):
    """Largest fitting double-size layout for the full 3-window label."""
    name = font_name or LABEL_FONT
    preferred = recommended_size(name) * 2
    for size in range(preferred, 5, -1):
        font = _font(name, size)
        sb = font.getbbox(LABELS[0][1])
        if not sb:
            continue
        width_s = int(sb[2]) - int(sb[0])
        # Keep the shared suffix inside the two right 64px windows.
        suffix_pen = 63 + round(font.getlength(" "))
        suffix_left = suffix_pen + int(sb[0])
        suffix_right = suffix_pen + int(sb[2])
        if suffix_left < 66 or suffix_right > 190 or width_s > 124:
            continue
        entries = []
        ok = True
        for prefix, _ in LABELS:
            pb = font.getbbox(prefix)
            if not pb:
                ok = False
                break
            width_p = int(pb[2]) - int(pb[0])
            if width_p > 62:
                ok = False
                break
            prefix_pen = 63 - int(pb[2])
            left = prefix_pen + int(pb[0])
            if left < 1:
                ok = False
                break
            entries.append((prefix_pen, left))
        if not ok:
            continue
        # Same baseline for all characters; centre the union ink box.
        min_y = min(int(font.getbbox(p)[1]) for p, _ in LABELS)
        max_y = max(max(int(font.getbbox(p)[3]) for p, _ in LABELS),
                    int(sb[3]))
        ink_h = max_y - min_y
        y = (64 - ink_h) // 2 - min_y
        if y + min_y < 1 or y + max_y > 62:
            continue
        centers = [(left + suffix_right) / 2 for _, left in entries]
        avg_center = sum(centers) / len(centers)
        start_x = round(128 - avg_center)
        imm = start_x + 32
        if not (0 <= start_x and start_x + 192 <= 256 and 0 <= imm <= 255):
            continue
        return {
            "font": name,
            "size": size,
            "prefix_size": size,
            "y": y,
            "suffix_y": y,
            "prefix_ys": [y] * len(entries),
            "suffix_pen": suffix_pen,
            "prefix_pens": [e[0] for e in entries],
            "start_x": start_x,
            "imm": imm,
        }
    raise ValueError(f"no layout fits chapter labels for {name}")


def render_pair(index, font_name=None):
    """Return the combined 192x64 grid and layout for one full label."""
    name = font_name or LABEL_FONT
    info = layout(name)
    prefix, suffix = LABELS[index]
    font = _font(name, info["size"])
    mask = Image.new("L", (192, 64), 0)
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "1"
    draw.text((info["prefix_pens"][index], info["y"]),
              prefix, font=font, fill=255)
    draw.text((info["suffix_pen"], info["y"]),
              suffix, font=font, fill=255)
    return _outline_grid(mask, 192, 64), info


@lru_cache(maxsize=32)
def sprites(font_name=None):
    """Return the eleven 64x64 label sprite grids for env_eyecatch.dat."""
    name = font_name or LABEL_FONT
    pairs = [render_pair(i, name)[0] for i in range(len(LABELS))]
    # The shared suffix must be identical in the two right windows.
    tails = [tuple(tuple(row[64:]) for row in grid) for grid in pairs]
    assert all(t == tails[0] for t in tails), "shared suffix sprites differ"
    result = [[list(row[:64]) for row in grid] for grid in pairs]  # prefixes 0-7
    shared = pairs[0]
    result.append([list(row[64:128]) for row in shared])  # suffix left
    result.append([list(row[128:192]) for row in shared])  # suffix right
    result.append([[0] * 64 for _ in range(64)])           # slot 10 blank
    assert len(result) == 11
    return tuple(tuple(tuple(row) for row in grid) for grid in result)


def start_instruction(font_name=None):
    imm = layout(font_name)["imm"]
    return 0xe3a08000 | imm


def row_slots():
    """Return the (prefix, suffix_left, suffix_right) slots per chapter row."""
    return [(prefix, SUFFIX_LEFT_SLOT, SUFFIX_RIGHT_SLOT)
            for prefix in PREFIX_SLOTS]
