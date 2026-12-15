"""Export and reinsert editable text-bearing graphics besides nameplates.

Every exported PNG uses the section's maximum canvas; sprites are anchored
top-left.  PNGs are 16-color indexed images whose palette stores the game's
4bpp nibble index as a distinct grayscale level (0..15), so editing pixels and
importing them preserves palette indices.  Identical repeated graphics share
one file and manifest.tsv lists every occurrence.  Export defaults to the
clean original ROM; import writes translation/graphic_overrides.json and
rebuilds build/goemon-court.nds.  tools/interface.py honours the overrides.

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

from check_rom import ROOT
from interface import BASE, pack, paste, unpack
from plates import _grid as _generated_grid

OVERRIDES = ROOT / "translation/graphic_overrides.json"
LEVEL = tuple(v * 17 for v in range(16))
MANIFEST_FIELDS = ["section", "file", "name", "width", "height", "copies", "occurrences"]


def read_bank(rom_path, index):
    from ndspy.rom import NintendoDSRom
    return NintendoDSRom.fromFile(str(rom_path)).files[index]


def all_files(rom_path):
    from ndspy.rom import NintendoDSRom
    return NintendoDSRom.fromFile(str(rom_path)).files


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
    from pathlib import Path as _P
    rows = (_P(ROOT) / "translation/gear.tsv").read_text(encoding="utf8").splitlines()[1:]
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
    from pathlib import Path as _P
    rows = (_P(ROOT) / "translation/bosses.tsv").read_text(encoding="utf8").splitlines()[1:]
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
    from pathlib import Path as _P
    rows = (_P(ROOT) / "translation/interface.tsv").read_text(encoding="utf8").splitlines()[1:]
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
                    struct.pack_into("<H", refs, p, 0xf000 | aliases[tile])
            assert len(tiles) * 32 <= size
            writes[(1453, base)] = b"".join(tiles)
            writes[(1453, start)] = bytes(refs)
    return writes


# --- guides screens (the five linear screens; index 5 kept original) --------
GUIDE_MAPS = [(1637, 0, [(0, 0x6020)], 768),
              (1637, 0x6620, [(i + 1, 0xe640 + 0x600 * i) for i in range(4)], 1024)]


def _guide_names():
    from pathlib import Path as _P
    return [line.split("\t")[0] for line in
            (_P(ROOT) / "translation/guides.tsv").read_text(encoding="utf8").splitlines()[1:]]


def _decode_guide_screen(d, base, m):
    img = [[0] * 256 for _ in range(192)]
    for j in range(768):
        x, y = j % 32 * 8, j // 32 * 8
        value = struct.unpack_from("<H", d, m + 2 * j)[0]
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
            grid = _decode_guide_screen(d, base, m)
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
            original = _decode_guide_screen(d, base, m)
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
                struct.pack_into("<H", refs, 2 * j, alias[tile])
            map_data[m] = bytes(refs)
        writes[(bank, base)] = b"".join(tiles)
        for m, refs in map_data.items():
            writes[(bank, m)] = refs
    return writes


# --- location signs ---------------------------------------------------------
def location_specs(files):
    from pathlib import Path as _P
    names = [line.split("\t")[1] for line in
             (_P(ROOT) / "translation/locations.tsv").read_text(encoding="utf8").splitlines()[1:]]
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
    "stations": (export_stations, encode_stations),
    "gear": (export_gear, encode_gear),
    "bosses": (export_bosses, encode_bosses),
    "locations": (export_locations, encode_locations),
    "title": (export_title, encode_title),
}


def do_export(out_dir, rom_path):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    old_rows = load_manifest(out_dir) or []
    files = all_files(rom_path)
    rows = []
    for section, (exporter, _) in SECTIONS.items():
        section_rows, w, h, transparent = exporter(out_dir, files, old_rows)
        rows.extend(section_rows)
        print(f"{section}: {sum(1 for r in section_rows)} unique PNGs ({w}x{h})")
    with (out_dir / "manifest.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def do_import(directory, rom_path):
    from ndspy.rom import NintendoDSRom
    import build as builder
    directory = Path(directory)
    rows = load_manifest(directory)
    if rows is None:
        raise ValueError("manifest.tsv not found; run export first")
    original = all_files(ROOT / "rom/goemon.nds")
    writes = {}
    sections = []
    for section, (_, encoder) in SECTIONS.items():
        if not any(r["section"] == section for r in rows):
            continue
        sections.append(section)
        writes.update(encoder(directory, rows, original))
    # Keep only writes that differ from the clean dump; skipped sections keep original data.
    manual = {}
    for (bank, off), data in writes.items():
        src = original[bank]
        assert 0 <= off <= len(src) - len(data), (bank, hex(off), len(data))
        if src[off:off + len(data)] != data:
            manual[f"{bank}:0x{off:X}"] = data.hex()
    payload = {"format": 1, "sections": sections, "writes": manual}
    OVERRIDES.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf8")
    builder.build()
    target = Path(rom_path)
    built = ROOT / "build/goemon-court.nds"
    if target.resolve() != built.resolve():
        target.write_bytes(built.read_bytes())
    print(f"Imported {len(sections)} sections, {len(manual)} override writes into {built}")


def main():
    ap = ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    ex = sub.add_parser("export", help="export editable original text graphics")
    ex.add_argument("--dir", default=str(ROOT / "graphics"))
    ex.add_argument("--rom", default=str(ROOT / "rom/goemon.nds"))
    im = sub.add_parser("import", help="reinsert edited text graphics")
    im.add_argument("--dir", default=str(ROOT / "graphics"))
    im.add_argument("--rom", default=str(ROOT / "build/goemon-court.nds"))
    args = ap.parse_args()
    if args.command == "export":
        do_export(args.dir, args.rom)
    else:
        do_import(args.dir, args.rom)


if __name__ == "__main__":
    main()
