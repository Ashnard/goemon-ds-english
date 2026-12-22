"""Export and reinsert editable text-bearing graphics besides nameplates.

Every exported PNG uses the section's maximum canvas; sprites are anchored
top-left.  PNGs are 16-color indexed images whose palette stores the game's
4bpp nibble index as a distinct grayscale level (0..15), so editing pixels and
importing them preserves palette indices.  Identical repeated graphics share
one file and manifest.tsv lists every occurrence.  Export defaults to the
clean original ROM.  Import ignores PNGs that still match that ROM, writes the
edited ones to translation/graphic_overrides.json and rebuilds
build/goemon-court.nds.  tools/interface.py honours the overrides.

Usage (project root, Pillow installed):
    python -X utf8 tools/textgraphics.py export [--dir graphics] [--rom rom/goemon.nds]
    python -X utf8 tools/textgraphics.py import [--dir graphics]
"""
from argparse import ArgumentParser
from collections import Counter
import csv
import json
from pathlib import Path
import re
import struct

from PIL import Image

import cardlayout
import credits as creditpages
from check_rom import ROOT
from interface import BASE, pack, paste, unpack

OVERRIDES = ROOT / "translation/graphic_overrides.json"
LEVEL = tuple(v * 17 for v in range(16))
MANIFEST_FIELDS = ["section", "file", "name", "width", "height", "copies", "occurrences"]


def safe_name(name):
    name = name.replace("|", " ").replace("/", "-")
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip().rstrip(".")
    if not name or name == "-":
        name = "Blank"
    return name


def save_grid(grid, path, transparent=False):
    height = len(grid)
    width = len(grid[0])
    img = Image.new("P", (width, height))
    palette = []
    for v in range(16):
        palette.extend((LEVEL[v],) * 3)
    img.putpalette(palette)
    img.putdata([value for row in grid for value in row])
    if transparent:
        img.save(path, transparency=0)
    else:
        img.save(path)


def load_grid(path, width, height, transparent=False):
    img = Image.open(path)
    if img.size != (width, height):
        raise ValueError(f"{path}: expected {width}x{height}, got {img.size[0]}x{img.size[1]}")
    if img.mode == "P":
        raw = list(img.getdata())
        values = [v for v in raw]
        if any(not 0 <= v < 16 for v in values):
            raise ValueError(f"{path}: palette indices must be 0..15")
        return [values[y * width:(y + 1) * width] for y in range(height)]
    rgba = img.convert("RGBA")
    grid = [[0] * width for _ in range(height)]
    for y in range(height):
        for x in range(width):
            r, g, b, a = rgba.getpixel((x, y))
            if a < 128:
                value = 0
            else:
                lum = (r * 299 + g * 587 + b * 114 + 500) // 1000
                value = min(range(16), key=lambda v: (abs(LEVEL[v] - lum), v))
            grid[y][x] = value
    return grid


def canvas_grid(grid, canvas_w, canvas_h, transparent_fill=True):
    out = [[0] * canvas_w for _ in range(canvas_h)]
    for y, row in enumerate(grid):
        out[y][:len(row)] = row
    return out


def crop_canvas(path, width, height, canvas_w, canvas_h, transparent=False):
    grid = load_grid(path, canvas_w, canvas_h, transparent)
    for y in range(canvas_h):
        for x in range(canvas_w):
            if (y >= height or x >= width) and grid[y][x] != 0:
                raise ValueError(f"{path}: painted outside the {width}x{height} graphic area")
    return [row[:width] for row in grid[:height]]


def group_entries(entries):
    """entries: dicts with name,width,height,grid,occurrence. Returns groups."""
    groups = []
    by_key = {}
    for entry in entries:
        key = (entry["name"], entry["width"], entry["height"],
               tuple(tuple(r) for r in entry["grid"]))
        group = by_key.get(key)
        if group is None:
            group = {"name": entry["name"], "width": entry["width"],
                     "height": entry["height"], "grid": entry["grid"],
                     "occurrences": []}
            by_key[key] = group
            groups.append(group)
        group["occurrences"].append(entry["occurrence"])
    counts = Counter(g["name"] for g in groups)
    seen = Counter()
    for g in groups:
        seen[g["name"]] += 1
        base = safe_name(g["name"])
        if counts[g["name"]] > 1 and seen[g["name"]] > 1:
            base += f" ({seen[g['name']]})"
        g["file"] = base + ".png"
    return groups


def write_section(out_dir, section, groups, canvas_w, canvas_h, transparent=False, old_rows=None):
    folder = out_dir / section
    folder.mkdir(parents=True, exist_ok=True)
    old_files = {r["file"] for r in old_rows if r["section"] == section} if old_rows else set()
    rows = []
    new_files = set()
    for g in groups:
        save_grid(canvas_grid(g["grid"], canvas_w, canvas_h), folder / g["file"], transparent)
        new_files.add(g["file"])
        rows.append({
            "section": section,
            "file": g["file"],
            "name": g["name"],
            "width": g["width"],
            "height": g["height"],
            "copies": len(g["occurrences"]),
            "occurrences": "|".join(str(o) for o in g["occurrences"]),
        })
    for old in old_files - new_files:
        p = folder / old
        if p.exists():
            p.unlink()
    return rows


def load_manifest(directory):
    path = directory / "manifest.tsv"
    if not path.exists():
        return None
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


# --- gear icons -------------------------------------------------------------
GEAR_SPECIAL = [(29, "LUCK"), (42, "ART")]


def gear_specs():
    rows = (ROOT / "translation/gear.tsv").read_text(encoding="utf8").splitlines()[1:]
    specs = []
    for line in rows:
        num, bg, fg, height, text, coords = line.split("\t")
        n = int(num)
        bank = min(992 + n // 5, 996)
        off = 0x210 + n % 5 * 2048 if n < 20 else 0x480 + (n - 20) * 2048
        name = text.replace("|", " ").strip()
        specs.append((f"{bank}:{off}", bank, off, name))
    for n, text in GEAR_SPECIAL:
        bank = min(992 + n // 5, 996)
        off = 0x210 + n % 5 * 2048 if n < 20 else 0x480 + (n - 20) * 2048
        specs.append((f"{bank}:{off}", bank, off, text))
    return specs


def export_gear(out_dir, files, old_rows=None):
    entries = []
    for token, bank, off, name in gear_specs():
        grid = unpack(files[bank], off, 64, 64)
        entries.append({"name": name, "width": 64, "height": 64, "grid": grid,
                        "occurrence": token})
    return write_section(out_dir, "gear", group_entries(entries), 64, 64, True, old_rows), 64, 64, True


def encode_gear(folder, rows, files):
    writes = {}
    specs = {token: (bank, off) for token, bank, off, name in gear_specs()}
    for row in rows:
        if row["section"] != "gear":
            continue
        path = folder / "gear" / row["file"]
        if not path.exists():
            continue
        grid = crop_canvas(path, int(row["width"]), int(row["height"]), 64, 64, True)
        data = b"".join(pack(grid, i, j) for j in range(0, 64, 8) for i in range(0, 64, 8))
        for token in row["occurrences"].split("|"):
            bank, off = specs[token]
            writes[(bank, off)] = data
    return writes


# --- boss cards -------------------------------------------------------------
def boss_specs():
    rows = (ROOT / "translation/bosses.tsv").read_text(encoding="utf8").splitlines()[1:]
    specs = []
    for line in rows:
        bank, card, side, name = line.split("\t")
        bank = int(bank); card = int(card)
        off = BASE[bank] + 2048 * card
        specs.append((f"{bank}:{off}", bank, off, name.replace("|", " ")))
    return specs


def export_bosses(out_dir, files, old_rows=None):
    entries = []
    for token, bank, off, name in boss_specs():
        grid = unpack(files[bank], off, 64, 64)
        entries.append({"name": name, "width": 64, "height": 64, "grid": grid,
                        "occurrence": token})
    return write_section(out_dir, "bosses", group_entries(entries), 64, 64, True, old_rows), 64, 64, True


def encode_bosses(folder, rows, files):
    writes = {}
    specs = {token: (bank, off) for token, bank, off, name in boss_specs()}
    for row in rows:
        if row["section"] != "bosses":
            continue
        path = folder / "bosses" / row["file"]
        if not path.exists():
            continue
        grid = crop_canvas(path, int(row["width"]), int(row["height"]), 64, 64, True)
        data = b"".join(pack(grid, i, j) for j in range(0, 64, 8) for i in range(0, 64, 8))
        for token in row["occurrences"].split("|"):
            bank, off = specs[token]
            writes[(bank, off)] = data
    return writes


# --- interface labels -------------------------------------------------------
def interface_specs():
    rows = (ROOT / "translation/interface.tsv").read_text(encoding="utf8").splitlines()[1:]
    specs = []
    for idx, line in enumerate(rows):
        bank, style, layout, text = line.split("\t")
        bank = int(bank)
        if style == "slot":
            y = int(layout)
            j0 = y // 8
            j1 = (y + 14) // 8
            w, h = 72, (j1 - j0 + 1) * 8
            specs.append((idx, "slot", bank, style, layout, text, w, h, y))
        else:
            pieces = []
            for piece in layout.split(","):
                t, x, y, w, h = piece.split(":")
                pieces.append((int(t, 16), int(x), int(y), int(w), int(h)))
            w = max(x + pw for t, x, y, pw, ph in pieces)
            h = max(y + ph for t, x, y, pw, ph in pieces)
            specs.append((idx, "layout", bank, style, layout, text, w, h, pieces))
    return specs


def _interface_start(bank, style):
    start = BASE[bank]
    if style == "option":
        start = 0xe7d0
    elif style in ("tab", "heading"):
        start = 0x27a0
    return start


def export_interface(out_dir, files, old_rows=None):
    entries = []
    for idx, kind, bank, style, layout, text, w, h, extra in interface_specs():
        name = safe_name(text)
        if kind == "slot":
            full = unpack(files[1453], 0, 256, 192)
            y = extra
            j0 = y // 8
            j1 = (y + 14) // 8
            grid = [row[32:104] for row in full[j0 * 8:(j1 + 1) * 8]]
        else:
            pieces = extra
            start = _interface_start(bank, style)
            grid = [[0] * w for _ in range(h)]
            covered = set()
            for t, x, y, pw, ph in pieces:
                tile_grid = unpack(files[bank], start + t * 32, pw, ph)
                for j in range(ph):
                    for i in range(pw):
                        if (x + i, y + j) not in covered:
                            grid[y + j][x + i] = tile_grid[j][i]
                            covered.add((x + i, y + j))
        entries.append({"name": name, "width": w, "height": h, "grid": grid,
                        "occurrence": idx})
    return write_section(out_dir, "interface", group_entries(entries), 192, 48, True, old_rows), 192, 48, True


def encode_interface(folder, rows, files):
    writes = {}
    specs = interface_specs()
    for row in rows:
        if row["section"] != "interface":
            continue
        path = folder / "interface" / row["file"]
        if not path.exists():
            continue
        w, h = int(row["width"]), int(row["height"])
        grid = crop_canvas(path, w, h, 192, 48, True)
        for tok in row["occurrences"].split("|"):
            idx = int(tok)
            _, kind, bank, style, layout, text, sw, sh, extra = specs[idx]
            assert (sw, sh) == (w, h)
            if kind == "slot":
                y = extra
                j0 = y // 8
                j1 = (y + 14) // 8
                for j in range(j0, j1 + 1):
                    for i in range(4, 13):
                        data = pack(grid, (i - 4) * 8, (j - j0) * 8)
                        writes[(1453, (j * 32 + i) * 32)] = data
            else:
                pieces = extra
                start = _interface_start(bank, style)
                covered = set()
                for t, x, y, pw, ph in pieces:
                    part = [[0] * pw for _ in range(ph)]
                    original_tile = unpack(files[bank], start + t * 32, pw, ph)
                    for j in range(ph):
                        for i in range(pw):
                            if (x + i, y + j) not in covered:
                                part[j][i] = grid[y + j][x + i]
                                covered.add((x + i, y + j))
                            else:
                                part[j][i] = original_tile[j][i]
                    for j in range(0, ph, 8):
                        for i in range(0, pw, 8):
                            writes[(bank, start + t * 32)] = pack(part, i, j)
                            t += 1
    return writes


# --- controls screens -------------------------------------------------------
def _decode_controls(d, base):
    m = base + 0x6020
    img = [[0] * 256 for _ in range(192)]
    cells = []
    for j in range(48):
        block = struct.unpack_from("<H", d, m + 1536 + 2 * j)[0]
        assert block == 47 - j
        for k in range(16):
            p = m + block * 32 + 2 * k
            attr = struct.unpack_from("<H", d, p)[0]
            ix = (attr & 1023) - 320
            tile = unpack(d, base + ix * 32, 8, 8)
            if attr & 1024:
                tile = [row[::-1] for row in tile]
            if attr & 2048:
                tile.reverse()
            x, y = j % 8 * 32 + k % 4 * 8, j // 8 * 32 + k // 4 * 8
            paste(img, x, y, tile)
            cells.append((p - m, x, y, attr & 0xf000))
    return img, cells


def export_controls(out_dir, files, old_rows=None):
    d = files[983]
    names = ["Controls", "Impact Controls"]
    entries = []
    for i, base in enumerate((0, 0x6680)):
        img, _ = _decode_controls(d, base)
        entries.append({"name": names[i], "width": 256, "height": 192, "grid": img,
                        "occurrence": i})
    return write_section(out_dir, "controls", group_entries(entries), 256, 192, False, old_rows), 256, 192, False


def encode_controls(folder, rows, files):
    writes = {}
    d = files[983]
    for row in rows:
        if row["section"] != "controls":
            continue
        path = folder / "controls" / row["file"]
        if not path.exists():
            continue
        img = crop_canvas(path, 256, 192, 256, 192, False)
        for tok in row["occurrences"].split("|"):
            i = int(tok)
            base = (0, 0x6680)[i]
            original_img, cells = _decode_controls(d, base)
            if img == original_img:
                continue
            m = base + 0x6020
            pointers = bytearray(1536)
            tiles = {}
            aliases = {}
            for p, x, y, flags in cells:
                tile_bytes = pack(img, x, y)
                if tile_bytes not in aliases:
                    ix = len(tiles)
                    assert ix < 704
                    tiles[tile_bytes] = ix
                    rows = [[(tile_bytes[4*r + c//2] >> (4*(c % 2))) & 15
                             for c in range(8)] for r in range(8)]
                    for flip in (0, 1024, 2048, 3072):
                        flipped = rows[::-1] if flip & 2048 else rows
                        if flip & 1024:
                            flipped = [row[::-1] for row in flipped]
                        aliases[pack(flipped, 0, 0)] = flip | (320 + ix)
                struct.pack_into("<H", pointers, p, flags | aliases[tile_bytes])
            writes[(983, base)] = b"".join(tiles)
            writes[(983, base + 0x6020)] = bytes(pointers)
    return writes


# --- stations route maps ----------------------------------------------------
STATION_SIZES = (0x2d60, 0x2c20, 0x28e0, 0x26a0, 0x2d00, 0x2a00, 0x2840)


def station_meta(d):
    base = 0xced0
    out = []
    for n, size in enumerate(STATION_SIZES):
        m = base + size + (32 if n == 0 else 0)
        blocks = struct.unpack_from("<48H", d, m)
        counts = Counter(blocks)
        origin = 640 if n % 2 else 256
        start = m + 96
        end = start + 32 * len(counts)
        out.append((n, base, size, m, blocks, origin, start, end))
        base = end
    assert base == 0x21570
    return out


def _station_grid(d, meta):
    n, base, size, m, blocks, origin, start, end = meta
    grid = [[0] * 256 for _ in range(192)]
    for j, b in enumerate(blocks):
        for k in range(16):
            p = 32 * b + 2 * k
            a = struct.unpack_from("<H", d, start + p)[0]
            i = (a & 1023) - origin
            tile = unpack(d, base + i * 32, 8, 8)
            if a & 1024:
                tile = [row[::-1] for row in tile]
            if a & 2048:
                tile.reverse()
            x, y = j % 8 * 32 + k % 4 * 8, j // 8 * 32 + k // 4 * 8
            paste(grid, x, y, tile)
    return grid


def export_stations(out_dir, files, old_rows=None):
    d = files[1453]
    entries = []
    for meta in station_meta(d):
        n = meta[0]
        grid = _station_grid(d, meta)
        entries.append({"name": f"Route Map {n + 1}", "width": 256, "height": 192,
                        "grid": grid, "occurrence": n})
    return write_section(out_dir, "stations", group_entries(entries), 256, 192, False, old_rows), 256, 192, False


def encode_stations(folder, rows, files):
    writes = {}
    d = files[1453]
    metas = {n: meta for n in range(7) for meta in [station_meta(d)[n]]}
    for row in rows:
        if row["section"] != "stations":
            continue
        path = folder / "stations" / row["file"]
        if not path.exists():
            continue
        grid = crop_canvas(path, 256, 192, 256, 192, False)
        for tok in row["occurrences"].split("|"):
            n = int(tok)
            meta = metas[n]
            _, base, size, m, blocks, origin, start, end = meta
            if grid == _station_grid(d, meta):
                continue
            refs = bytearray(end - start)
            placed = {}
            tiles = {}
            aliases = {}
            for j, b in enumerate(blocks):
                for k in range(16):
                    p = 32 * b + 2 * k
                    x, y = j % 8 * 32 + k % 4 * 8, j // 8 * 32 + k // 4 * 8
                    tile = pack(grid, x, y)
                    if tile not in aliases:
                        ix = len(tiles)
                        tiles[tile] = ix
                        rows_t = [[(tile[4 * r + c // 2] >> (4 * (c % 2))) & 15
                                   for c in range(8)] for r in range(8)]
                        for flag in (0, 1024, 2048, 3072):
                            flipped = rows_t[::-1] if flag & 2048 else rows_t
                            if flag & 1024:
                                flipped = [rr[::-1] for rr in flipped]
                            aliases[pack(flipped, 0, 0)] = flag | (origin + ix)
                    ref = 0xf000 | aliases[tile]
                    if placed.setdefault(p, ref) != ref:
                        raise ValueError(f"{path}: the 8x8 cell at x={x}, y={y} is reused "
                                         "elsewhere on this map and cannot be edited")
                    struct.pack_into("<H", refs, p, ref)
            assert len(tiles) * 32 <= size
            writes[(1453, base)] = b"".join(tiles)
            writes[(1453, start)] = bytes(refs)
    return writes


# --- guides screens (all six tables, including env_cs.dat guide 5) ----------
GUIDE_MAPS = [(1637, 0, [(0, 0x6020)], 768),
              (1637, 0x6620, [(i + 1, 0xe640 + 0x600 * i) for i in range(4)], 1024),
              (974, 0, [(5, 0x6020)], 768)]


def _guide_names():
    return [line.split("\t")[0] for line in
            (ROOT / "translation/guides.tsv").read_text(encoding="utf8").splitlines()[1:]]


def _guide_map_index(bank, j):
    if bank != 974:
        return j
    x, y = j % 32, j // 32
    return (47 - (y // 4 * 8 + x // 4)) * 16 + y % 4 * 4 + x % 4


def _decode_guide_screen(d, base, m, bank):
    img = [[0] * 256 for _ in range(192)]
    for j in range(768):
        x, y = j % 32 * 8, j // 32 * 8
        k = _guide_map_index(bank, j)
        value = struct.unpack_from("<H", d, m + 2 * k)[0]
        tile = unpack(d, base + (value & 1023) * 32, 8, 8)
        if value & 1024:
            tile = [row[::-1] for row in tile]
        if value & 2048:
            tile.reverse()
        paste(img, x, y, tile)
    return img


def export_guides(out_dir, files, old_rows=None):
    names = _guide_names()
    entries = []
    for bank, base, maps, limit in GUIDE_MAPS:
        d = files[bank]
        for idx, m in maps:
            grid = _decode_guide_screen(d, base, m, bank)
            entries.append({"name": names[idx], "width": 256, "height": 192,
                            "grid": grid, "occurrence": idx})
    return write_section(out_dir, "guides", group_entries(entries), 256, 192, False, old_rows), 256, 192, False


def encode_guides(folder, rows, files):
    writes = {}
    overridden = {}
    for row in rows:
        if row["section"] != "guides":
            continue
        path = folder / "guides" / row["file"]
        if not path.exists():
            continue
        grid = crop_canvas(path, 256, 192, 256, 192, False)
        for tok in row["occurrences"].split("|"):
            overridden[int(tok)] = grid
    if not overridden:
        return writes
    for bank, base, maps, limit in GUIDE_MAPS:
        d = files[bank]
        grids = {}
        changed = False
        for idx, m in maps:
            original = _decode_guide_screen(d, base, m, bank)
            grid = overridden.get(idx, original)
            if grid != original:
                changed = True
            grids[idx] = grid
        if not changed:
            continue
        tiles = {}
        alias = {}
        map_data = {}
        for idx, m in maps:
            grid = grids[idx]
            refs = bytearray(1536)
            for j in range(768):
                x, y = j % 32 * 8, j // 32 * 8
                tile = pack(grid, x, y)
                if tile not in alias:
                    ix = len(tiles)
                    assert ix < limit, (bank, ix, limit)
                    tiles[tile] = ix
                    rows_t = [[(tile[4 * r + c // 2] >> (4 * (c % 2))) & 15
                               for c in range(8)] for r in range(8)]
                    for flag in (0, 1024, 2048, 3072):
                        flipped = rows_t[::-1] if flag & 2048 else rows_t
                        if flag & 1024:
                            flipped = [rr[::-1] for rr in flipped]
                        alias[pack(flipped, 0, 0)] = flag | ix
                k = _guide_map_index(bank, j)
                struct.pack_into("<H", refs, 2 * k, alias[tile])
            map_data[m] = bytes(refs)
        writes[(bank, base)] = b"".join(tiles)
        for m, refs in map_data.items():
            writes[(bank, m)] = refs
    return writes


# --- location signs ---------------------------------------------------------
def location_specs(files):
    names = [line.split("\t")[1] for line in
             (ROOT / "translation/locations.tsv").read_text(encoding="utf8").splitlines()[1:]]
    d = files[1007]
    groups = []
    pieces = []
    for p in range(0, 0x1a30, 8):
        x, y, t, s = struct.unpack_from("<hhHH", d, p)
        if x != 0 or t not in (0x48, 0x58):
            pieces.append((x, y, t, s))
        if s == 0x85:
            groups.append(pieces)
            pieces = []
    assert len(groups) == len(names) == 96
    specs = []
    for i, (name, group) in enumerate(zip(names, groups)):
        specs.append((i, name, group))
    return specs


def _sign_grid(d, group):
    canvas = [[0] * 61 for _ in range(132)]
    for x, y, t, s in group:
        w = 2 if s & 0x8000 else 4
        tile_grid = unpack(d, 0x1a30 + t * 32, w * 8, 32)
        for j in range(32):
            for i in range(w * 8):
                px = x + 4 + i
                py = y + j
                if 0 <= px < 61 and 0 <= py < 132:
                    canvas[py][px] = tile_grid[j][i]
    return canvas


def export_locations(out_dir, files, old_rows=None):
    d = files[1007]
    entries = []
    for i, name, group in location_specs(files):
        entries.append({"name": name, "width": 61, "height": 132,
                        "grid": _sign_grid(d, group), "occurrence": i})
    return write_section(out_dir, "locations", group_entries(entries), 61, 132, True, old_rows), 61, 132, True


def encode_locations(folder, rows, files):
    writes = {}
    d = files[1007]
    specs = {i: group for i, name, group in location_specs(files)}
    for row in rows:
        if row["section"] != "locations":
            continue
        path = folder / "locations" / row["file"]
        if not path.exists():
            continue
        grid = crop_canvas(path, 61, 132, 61, 132, True)
        for tok in row["occurrences"].split("|"):
            idx = int(tok)
            group = specs[idx]
            if grid == _sign_grid(d, group):
                continue
            for x, y, t, s in group:
                w = 2 if s & 0x8000 else 4
                part = [[0] * (w * 8) for _ in range(32)]
                for j in range(32):
                    for i in range(w * 8):
                        px = x + 4 + i
                        py = y + j
                        part[j][i] = grid[py][px] if 0 <= px < 61 and 0 <= py < 132 else 0
                data = b"".join(pack(part, i, j) for j in range(0, 32, 8) for i in range(0, w * 8, 8))
                key = (1007, 0x1a30 + t * 32)
                if key in writes and writes[key] != data:
                    raise ValueError(f"shared location tile range 0x{t:X} conflicts between edited signs")
                writes[key] = data
    return writes


# --- chapter cards ----------------------------------------------------------
CHAPTER_LABELS = ["CHAPTER", "1", "2", "3", "4", "5", "6", "7",
                  "FINAL", "CHAPTER", "Blank"]
CHAPTER_CREDITS_NAME = "Script Madoka Yamauchi - Goemon Production Committee"
CHAPTER_BANK = 975


def _chapter_rows(rom):
    """Return original row cell indices and X offsets from ARM9 tables."""
    env = rom.files[CHAPTER_BANK]
    arm9 = rom.arm9
    entries = cardlayout.cell_entries(env)
    entry_cell = {off: cell for cell, off in entries.items()}
    rows, xoffs = [], []
    for row in range(16):
        base = cardlayout.TABLE + row * 0x24
        cells = []
        for j in range(9):
            value = struct.unpack_from("<I", arm9, base + j * 4)[0]
            if not value:
                break
            off = value - 0x80000000
            if off not in entry_cell:
                raise ValueError(f"unknown chapter row pointer 0x{value:08X}")
            cells.append(entry_cell[off])
        rows.append(cells)
        xoffs.append(arm9[cardlayout.XOFF + row])
    return rows, xoffs


def _chapter_line_width(cells, english_count):
    span = (len(cells) - 1) * 25 + 32 if cells else 0
    return max(span, english_count * 25)


def _chapter_line_grid(env, cells, width):
    img = [[0] * width for _ in range(32)]
    for j, cell in enumerate(cells):
        tile = unpack(env, 0x178e0 + cell * 512, 32, 32)
        x0 = j * 25
        for y in range(32):
            for x in range(32):
                if tile[y][x] and x0 + x < width:
                    img[y][x0 + x] = tile[y][x]
    return img


def _chapter_credits_grid(env):
    grid = [[0] * 160 for _ in range(32)]
    for y in range(4):
        for x in range(20):
            tile = unpack(env, 0xe1a0 - (y * 32 + x) * 32, 8, 8)
            for j in range(8):
                for i in range(8):
                    grid[y * 8 + j][x * 8 + i] = tile[j][i]
    return grid


def _pack_area(grid, width, height):
    return b"".join(pack(grid, x, y)
                    for y in range(0, height, 8) for x in range(0, width, 8))


def _chapter_section(out_dir, groups, old_rows):
    folder = out_dir / "chapters"
    folder.mkdir(parents=True, exist_ok=True)
    old_files = ({r["file"] for r in old_rows if r["section"] == "chapters"}
                 if old_rows else set())
    rows = []
    new_files = set()
    for g in groups:
        save_grid(g["grid"], folder / g["file"], True)
        new_files.add(g["file"])
        rows.append({
            "section": "chapters",
            "file": g["file"],
            "name": g["name"],
            "width": g["width"],
            "height": g["height"],
            "copies": len(g["occurrences"]),
            "occurrences": "|".join(str(o) for o in g["occurrences"]),
        })
    for old in old_files - new_files:
        p = folder / old
        if p.exists():
            p.unlink()
    return rows


def export_chapters(out_dir, rom, old_rows=None):
    env = rom.files[CHAPTER_BANK]
    rows, _ = _chapter_rows(rom)
    entries = []
    for i, label in enumerate(CHAPTER_LABELS):
        grid = unpack(env, 0x120e0 + i * 2048, 64, 64)
        entries.append({"name": label, "width": 64, "height": 64, "grid": grid,
                        "occurrence": f"label:{i}"})
    for row, cells in enumerate(rows):
        text = cardlayout.TITLES[row // 2][row % 2]
        english_count = cardlayout.MANUAL_CELLS[row // 2][row % 2]
        width = _chapter_line_width(cells, english_count)
        entries.append({"name": text, "width": width, "height": 32,
                        "grid": _chapter_line_grid(env, cells, width),
                        "occurrence": f"line:{row}"})
    entries.append({"name": CHAPTER_CREDITS_NAME, "width": 160, "height": 32,
                    "grid": _chapter_credits_grid(env), "occurrence": "credits"})
    return _chapter_section(out_dir, group_entries(entries), old_rows), None, None, True


def encode_chapters(folder, rows, files, rom):
    env = files[CHAPTER_BANK]
    entries = cardlayout.cell_entries(env)
    orig_rows, orig_xoffs = _chapter_rows(rom)
    writes = {}
    arm9_writes = {}
    line_grids = {}
    for row in rows:
        if row["section"] != "chapters":
            continue
        path = folder / "chapters" / row["file"]
        if not path.exists():
            continue
        width, height = int(row["width"]), int(row["height"])
        grid = load_grid(path, width, height, True)
        for token in row["occurrences"].split("|"):
            if token.startswith("label:"):
                i = int(token.split(":", 1)[1])
                if width != 64 or height != 64:
                    raise ValueError(f"{path}: chapter label must be 64x64")
                if grid == unpack(env, 0x120e0 + i * 2048, 64, 64):
                    continue
                writes[(CHAPTER_BANK, 0x120e0 + i * 2048)] = _pack_area(grid, 64, 64)
            elif token == "credits":
                if width != 160 or height != 32:
                    raise ValueError(f"{path}: card credits must be 160x32")
                if grid == _chapter_credits_grid(env):
                    continue
                for y in range(4):
                    for x in range(20):
                        off = 0xe1a0 - (y * 32 + x) * 32
                        writes[(CHAPTER_BANK, off)] = pack(grid, x * 8, y * 8)
            elif token.startswith("line:"):
                ri = int(token.split(":", 1)[1])
                line_grids[ri] = (grid, width, height)
            else:
                raise ValueError(f"{path}: unknown chapter occurrence {token}")

    edited = {}
    for ri, (grid, width, height) in line_grids.items():
        if height != 32:
            raise ValueError(f"chapter title line {ri} must be 32 pixels high")
        original = _chapter_line_grid(env, orig_rows[ri], width)
        if grid != original:
            edited[ri] = (grid, width)
    if edited:
        orig_cells = [bytes(env[0x178e0 + i * 512:0x178e0 + (i + 1) * 512])
                      for i in range(64)]
        locked_slots = set()
        for ri in range(16):
            if ri not in edited:
                locked_slots.update(orig_rows[ri])

        def decompose(ri, locked_positions=frozenset()):
            grid, width = edited[ri]
            maxx = -1
            for y in range(32):
                row_grid = grid[y]
                for x in range(width - 1, -1, -1):
                    if row_grid[x]:
                        if x > maxx:
                            maxx = x
                        break
            if maxx < 0:
                return [None if 0 in locked_positions else bytes(512)]
            count = 1 + max(0, (maxx - 7) // 25)
            if count > 8:
                raise ValueError(f"chapter title line {ri} is wider than 8 sprites")
            chunks = []
            for j in range(count):
                if j in locked_positions:
                    chunks.append(None)
                    continue
                win = [[0] * 32 for _ in range(32)]
                last = j == count - 1
                span_x = 32 if last or (j + 1) in locked_positions else 25
                for y in range(32):
                    for cx in range(span_x):
                        x = j * 25 + cx
                        if x < width:
                            win[y][cx] = grid[y][x]
                chunks.append(_pack_area(win, 32, 32))
            return chunks

        def row_matches(ri, cell_data):
            grid, width = edited[ri]
            comp = [[0] * width for _ in range(32)]
            for j, data in enumerate(cell_data):
                tile = unpack(bytearray(data), 0, 32, 32)
                x0 = j * 25
                for y in range(32):
                    for x in range(32):
                        if tile[y][x] and x0 + x < width:
                            comp[y][x0 + x] = tile[y][x]
            return all(comp[y][x] == grid[y][x]
                       for y in range(32) for x in range(width))

        def allocate(plans):
            slot_used = [False] * 64
            for slot in locked_slots:
                slot_used[slot] = True
            free = [i for i in range(64) if not slot_used[i]]
            content_slot = {}
            for i, data in enumerate(orig_cells):
                content_slot.setdefault(data, i)
            writes_local = {}
            assigned_plan = {}
            for ri, entries_ in plans.items():
                slots = []
                for kind, data in entries_:
                    if kind == "locked":
                        slots.append(data)
                        continue
                    if data in content_slot:
                        slot = content_slot[data]
                        if not slot_used[slot]:
                            slot_used[slot] = True
                            free.remove(slot)
                    else:
                        if not free:
                            return None
                        slot = free.pop(0)
                        slot_used[slot] = True
                        content_slot[data] = slot
                        writes_local[0x178e0 + slot * 512] = data
                    slots.append(slot)
                assigned_plan[ri] = slots
            for ri, entries_ in plans.items():
                cell_data = [orig_cells[data] if kind == "locked" else data
                             for kind, data in entries_]
                if not row_matches(ri, cell_data):
                    return None
            return assigned_plan, writes_local

        plans_a = {ri: [("chunk", data) for data in decompose(ri)]
                   for ri in sorted(edited)}
        result = allocate(plans_a)
        if result is None:
            plans_b = {}
            for ri in sorted(edited):
                orig = orig_rows[ri]
                count = len(decompose(ri))
                accepted = set()
                candidates = [j for j in range(count)
                              if j < len(orig) and orig[j] in locked_slots]
                for j in candidates:
                    trial = accepted | {j}
                    chunks = decompose(ri, trial)
                    entries_ = [
                        ("locked", orig[pos]) if pos in trial else ("chunk", chunks[pos])
                        for pos in range(len(chunks))]
                    cell_data = [orig_cells[data] if kind == "locked" else data
                                 for kind, data in entries_]
                    if row_matches(ri, cell_data):
                        accepted = trial
                chunks = decompose(ri, accepted)
                plans_b[ri] = [
                    ("locked", orig[pos]) if pos in accepted else ("chunk", chunks[pos])
                    for pos in range(len(chunks))]
            result = allocate(plans_b)
        if result is None:
            raise ValueError(
                "edited chapter title graphics need more than 64 unique "
                "32x32 sprites, or change a glyph shared with unedited lines; "
                "shorten/simplify the title lines or edit all of them")
        assigned, cell_writes = result
        for off, data in cell_writes.items():
            writes[(CHAPTER_BANK, off)] = data

        layout = bytearray()
        xoff = bytearray()
        for ri in range(16):
            if ri in assigned:
                cells = assigned[ri]
                words = [0x80000000 + entries[cell] for cell in cells]
                words += [0] * (9 - len(words))
                layout += struct.pack("<9I", *words)
                xoff.append(cardlayout.centred_x(len(cells)))
            else:
                cells = orig_rows[ri]
                words = [0x80000000 + entries[cell] for cell in cells]
                words += [0] * (9 - len(words))
                layout += struct.pack("<9I", *words)
                xoff.append(orig_xoffs[ri])
        arm9_writes[cardlayout.TABLE] = bytes(layout)
        arm9_writes[cardlayout.XOFF] = bytes(xoff)
    return writes, arm9_writes


# --- end-credit pages -------------------------------------------------------
def _credit_page_grid(data, p):
    aux = struct.unpack_from("<48H", data, p["aux"])
    grid = [[0] * 256 for _ in range(192)]
    for idx in range(48):
        bx, by = idx % 8, idx // 8
        block = aux[idx]
        for j in range(4):
            for i in range(4):
                word = struct.unpack_from(
                    "<H", data, p["map"] + (block * 16 + j * 4 + i) * 2)[0]
                tile = data[p["tiles"] + (word & 1023) * 32:
                            p["tiles"] + (word & 1023) * 32 + 32]
                x0 = (bx * 4 + i) * 8
                y0 = (by * 4 + j) * 8
                for y in range(8):
                    for x in range(0, 8, 2):
                        byte = tile[y * 4 + x // 2]
                        grid[y0 + y][x0 + x] = byte & 15
                        grid[y0 + y][x0 + x + 1] = byte >> 4
    return grid


def export_credits(out_dir, rom, old_rows=None):
    infos = creditpages.page_info(rom)
    data = rom.files[creditpages.FILE_ID]
    entries = []
    for page in range(40, 68):
        if page in creditpages.PAGES and creditpages.PAGES[page] is not None:
            name = creditpages.PAGES[page][0]
        elif page == 67:
            name = "THE END"
        else:
            name = "Blank"
        entries.append({"name": name, "width": 256, "height": 192,
                        "grid": _credit_page_grid(data, infos[page]),
                        "occurrence": f"credits:{page}"})
    return write_section(out_dir, "credits", group_entries(entries),
                         256, 192, True, old_rows), 256, 192, True


def encode_credits(folder, rows, files, rom):
    infos = creditpages.page_info(rom)
    original_data = files[creditpages.FILE_ID]
    writes = {}
    for row in rows:
        if row["section"] != "credits":
            continue
        path = folder / "credits" / row["file"]
        if not path.exists():
            continue
        if (int(row["width"]), int(row["height"])) != (256, 192):
            raise ValueError(f"{path}: credit page must be 256x192")
        grid = load_grid(path, 256, 192, True)
        for token in row["occurrences"].split("|"):
            page = int(token.split(":", 1)[1])
            p = infos[page]
            if grid == _credit_page_grid(original_data, p):
                continue
            tiles = [bytes(32)]
            tile_map = {bytes(32): 0}
            screen_blocks = []
            for by in range(6):
                for bx in range(8):
                    block = []
                    for j in range(4):
                        for i in range(4):
                            tile = pack(grid, (bx * 4 + i) * 8,
                                        (by * 4 + j) * 8)
                            if tile not in tile_map:
                                tile_map[tile] = len(tiles)
                                tiles.append(tile)
                            block.append(tile_map[tile])
                    screen_blocks.append(tuple(block))
            blank = (0,) * 16
            blocks = [blank]
            block_map = {blank: 0}
            aux = []
            for block in screen_blocks:
                if block not in block_map:
                    if len(blocks) >= p["blocks"]:
                        raise ValueError(
                            f"{path}: credit page {page} needs more than "
                            f"{p['blocks']} tile-map blocks")
                    block_map[block] = len(blocks)
                    blocks.append(block)
                aux.append(block_map[block])
            assert len(tiles) * 32 <= p["tile_capacity"], (
                path, len(tiles), p["tile_capacity"] // 32)
            map_bytes = bytearray()
            for block in blocks:
                for index in block:
                    map_bytes += struct.pack("<H", 0x3000 | index)
            map_bytes += bytes(p["blocks"] * 32 - len(map_bytes))
            tile_bytes = bytearray()
            for tile in tiles:
                tile_bytes += tile
            tile_bytes += bytes(p["tile_capacity"] - len(tile_bytes))
            payload = struct.pack("<48H", *aux) + bytes(map_bytes) + bytes(tile_bytes)
            writes[(creditpages.FILE_ID, p["aux"])] = payload
    return writes


# --- title background -------------------------------------------------------
def title_meta(files):
    d = files[1061]
    palette = [(c >> s & 31) * 8 for c in struct.unpack_from("<256H", d, 0x18860)
               for s in (0, 5, 10)]
    return palette


def _title_grid(d):
    grid = [[0] * 256 for _ in range(192)]
    for j in range(48):
        b = struct.unpack_from("<H", d, 0x214a0 + 2 * j)[0]
        for k in range(16):
            a = struct.unpack_from("<H", d, 0x210c0 + 32 * b + 2 * k)[0]
            o = 0x190c0 + 64 * (a & 1023)
            tile = [[d[o + 8 * y + x] for x in range(8)] for y in range(8)]
            if a & 1024:
                tile = [row[::-1] for row in tile]
            if a & 2048:
                tile.reverse()
            x0 = 32 * (j % 8) + 8 * (k % 4)
            y0 = 32 * (j // 8) + 8 * (k // 4)
            paste(grid, x0, y0, tile)
    return grid


def export_title(out_dir, files, old_rows=None):
    d = files[1061]
    grid = _title_grid(d)
    palette = title_meta(files)
    folder = out_dir / "title"
    folder.mkdir(parents=True, exist_ok=True)
    img = Image.new("P", (256, 192))
    img.putpalette(palette)
    img.putdata([v for row in grid for v in row])
    img.save(folder / "Title Screen.png")
    old = {r["file"] for r in old_rows if r["section"] == "title"} if old_rows else set()
    for f in old - {"Title Screen.png"}:
        p = folder / f
        if p.exists():
            p.unlink()
    return [{"section": "title", "file": "Title Screen.png", "name": "Title Screen",
             "width": 256, "height": 192, "copies": 1, "occurrences": "0"}], 256, 192, False


def encode_title(folder, rows, files):
    writes = {}
    row = next((r for r in rows if r["section"] == "title"), None)
    if not row:
        return writes
    path = folder / "title" / row["file"]
    if not path.exists():
        return writes
    d = files[1061]
    original = _title_grid(d)
    img = Image.open(path)
    if img.size != (256, 192):
        raise ValueError(f"{path}: expected 256x192")
    if img.mode == "P":
        vals = list(img.getdata())
        grid = [vals[y * 256:(y + 1) * 256] for y in range(192)]
    else:
        palette = title_meta(files)
        colors = [tuple(palette[i * 3:i * 3 + 3]) for i in range(256)]
        rgba = img.convert("RGBA")
        grid = [[0] * 256 for _ in range(192)]
        for y in range(192):
            for x in range(256):
                r, g, b, a = rgba.getpixel((x, y))
                grid[y][x] = min(range(256), key=lambda i: (colors[i][0] - r) ** 2 + (colors[i][1] - g) ** 2 + (colors[i][2] - b) ** 2)
    changed = []
    block_table = [struct.unpack_from("<H", d, 0x214a0 + 2 * j)[0] for j in range(48)]
    counts = Counter(block_table)
    for cy in range(24):
        for cx in range(32):
            same = all(grid[cy * 8 + j][cx * 8:cx * 8 + 8] == original[cy * 8 + j][cx * 8:cx * 8 + 8]
                       for j in range(8))
            if not same:
                changed.append((cx, cy))
    if len(changed) > 192:
        raise ValueError("title screen edit changes more than 192 tiles; simplify the edit")
    if not changed:
        return writes
    next_tile = 320
    for cx, cy in changed:
        j = (cy // 4) * 8 + (cx // 4)
        inner = (cy % 4) * 4 + (cx % 4)
        b = block_table[j]
        if counts[b] > 1:
            raise ValueError(f"title screen cell ({cx},{cy}) belongs to a shared blank block and cannot be edited")
        tile = next_tile
        next_tile += 1
        assert tile < 512
        at = 0x210c0 + 32 * b + 2 * inner
        writes[(1061, at)] = struct.pack("<H", tile)
        tile_data = bytes(grid[cy * 8 + yy][cx * 8 + xx] for yy in range(8) for xx in range(8))
        writes[(1061, 0x190c0 + 64 * tile)] = tile_data
    return writes


# --- section registry -------------------------------------------------------
SECTIONS = {
    "interface": (export_interface, encode_interface),
    "controls": (export_controls, encode_controls),
    "guides": (export_guides, encode_guides),
    "chapters": (export_chapters, encode_chapters),
    "credits": (export_credits, encode_credits),
    "stations": (export_stations, encode_stations),
    "gear": (export_gear, encode_gear),
    "bosses": (export_bosses, encode_bosses),
    "locations": (export_locations, encode_locations),
    "title": (export_title, encode_title),
}


# Sections whose files own their tiles, so one can be edited without the rest.
PER_FILE = {"interface", "controls", "stations", "gear", "bosses"}


def do_export(out_dir, rom_path):
    from ndspy.rom import NintendoDSRom
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    old_rows = load_manifest(out_dir) or []
    rom = NintendoDSRom.fromFile(str(rom_path))
    files = rom.files
    rows = []
    for section, (exporter, _) in SECTIONS.items():
        if section == "chapters":
            section_rows, w, h, transparent = export_chapters(out_dir, rom, old_rows)
        elif section == "credits":
            section_rows, w, h, transparent = export_credits(out_dir, rom, old_rows)
        else:
            section_rows, w, h, transparent = exporter(out_dir, files, old_rows)
        rows.extend(section_rows)
        if w is None:
            print(f"{section}: {sum(1 for r in section_rows)} unique PNGs (variable canvas)")
        else:
            print(f"{section}: {sum(1 for r in section_rows)} unique PNGs ({w}x{h})")
    with (out_dir / "manifest.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def do_import(directory):
    from ndspy.rom import NintendoDSRom
    import build as builder
    directory = Path(directory)
    rows = load_manifest(directory)
    if rows is None:
        raise ValueError("manifest.tsv not found; run export first")
    original_rom = NintendoDSRom.fromFile(str(ROOT / "rom/goemon.nds"))
    original = original_rom.files
    manual = {}
    manual_arm9 = {}
    sections = []
    edited = []

    def differs(bank, off, data):
        assert 0 <= off <= len(original[bank]) - len(data), (bank, hex(off), len(data))
        return original[bank][off:off + len(data)] != data

    for section, (_, encoder) in SECTIONS.items():
        section_rows = [r for r in rows if r["section"] == section]
        if section in PER_FILE:
            # Keep all of an edited file: tiles it shares with the clean dump
            # must still replace the generated English ones.
            for row in section_rows:
                writes = encoder(directory, [row], original)
                if any(differs(*at, data) for at, data in writes.items()):
                    manual.update(writes)
                    edited.append(f"{section}/{row['file']}")
            continue
        arm9_writes = {}
        if section == "chapters":
            writes, arm9_writes = encoder(directory, section_rows, original, original_rom)
        elif section == "credits":
            writes = encoder(directory, section_rows, original, original_rom)
        else:
            writes = encoder(directory, section_rows, original)
        writes = {at: data for at, data in writes.items() if differs(*at, data)}
        arm9_writes = {off: data for off, data in arm9_writes.items()
                       if original_rom.arm9[off:off + len(data)] != data}
        if writes or arm9_writes:
            sections.append(section)
            manual.update(writes)
            manual_arm9.update(arm9_writes)
    for name in edited:
        print("edited:", name)
    for section in sections:
        print(f"edited: {section}/ - this whole section now comes from the PNGs, "
              "so any file still in Japanese there shows in Japanese in the game")
    if not manual and not manual_arm9:
        OVERRIDES.unlink(missing_ok=True)
        builder.build()
        print("No edited PNGs found; the build uses the generated English graphics")
        return
    payload = {"format": 1, "sections": sections,
               "writes": {f"{bank}:0x{off:X}": data.hex() for (bank, off), data in manual.items()}}
    if manual_arm9:
        payload["arm9_writes"] = {f"0x{off:X}": data.hex()
                                  for off, data in manual_arm9.items()}
    OVERRIDES.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf8")
    builder.build()
    print(f"Imported {len(edited)} files and {len(sections)} whole sections")


def main():
    ap = ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    ex = sub.add_parser("export", help="export editable original text graphics")
    ex.add_argument("--dir", default=str(ROOT / "graphics"))
    ex.add_argument("--rom", default=str(ROOT / "rom/goemon.nds"))
    im = sub.add_parser("import", help="reinsert edited text graphics")
    im.add_argument("--dir", default=str(ROOT / "graphics"))
    args = ap.parse_args()
    if args.command == "export":
        do_export(args.dir, args.rom)
    else:
        do_import(args.dir)


if __name__ == "__main__":
    main()
