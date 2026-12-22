"""Export and reinsert manually editable nameplate PNGs.

Export every unique speaker nameplate image in env_sub_chara.dat (file 985) to
a folder of 72x16 canvas PNGs named after the speaker in plain text. Identical
repeated nameplates share one file and manifest.tsv lists every offset group
that uses it. Edit any PNG, then run import to write the pixels back into the
built ROM and record changed pieces in translation/plate_overrides.json so
tools/build.py and tools/verify.py keep honoring the manual edits.

Usage (from the project root, with Pillow installed):
    python -X utf8 tools/nameplates.py export [--out nameplates] [--rom rom/goemon.nds]
    python -X utf8 tools/nameplates.py import [--dir nameplates] [--rom build/goemon-court.nds]

Import ignores PNGs that still match the clean ROM, so only edited plates change.
Export defaults to the clean original ROM (original graphics); pass
--rom build/goemon-court.nds to export the current translated graphics.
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
from plates import (
    OVERRIDES,
    _grid,
    generated_plate_writes,
    plate_specs,
)

CANVAS_WIDTH = 72
CANVAS_HEIGHT = 16
GRAY = tuple([0] + [(v - 1) * 255 // 14 for v in range(1, 16)])
MANIFEST_FIELDS = ["file", "name", "width", "pieces", "copies", "offsets"]


def decode_plate(data, width, widths, offsets):
    grid = [[0] * width for _ in range(16)]
    x = width
    for pw, offset in zip(widths, offsets):
        x -= pw
        for y in range(16):
            for xx in range(pw):
                pos = offset + 32 * ((y // 8) * (pw // 8) + xx // 8) + 4 * (y % 8) + xx % 8 // 2
                grid[y][x + xx] = (data[pos] >> (4 * (xx % 2))) & 15
    return grid


def encode_piece(grid, begin, width):
    buf = bytearray()
    for ty in (0, 8):
        for tx in range(begin, begin + width, 8):
            for row in grid[ty:ty + 8]:
                buf.extend(row[x] + 16 * row[x + 1] for x in range(tx, tx + 8, 2))
    assert len(buf) == width * 8
    return bytes(buf)


def encode_parts(grid, width, widths):
    parts = []
    x = width
    for pw in widths:
        x -= pw
        parts.append(encode_piece(grid, x, pw))
    return parts


def grid_to_image(grid):
    img = Image.new("RGBA", (CANVAS_WIDTH, CANVAS_HEIGHT), (0, 0, 0, 0))
    for y, row in enumerate(grid):
        for x, value in enumerate(row):
            if value:
                gray = GRAY[value]
                img.putpixel((x, y), (gray, gray, gray, 255))
    return img


def image_to_grid(img, source):
    if img.size != (CANVAS_WIDTH, CANVAS_HEIGHT):
        raise ValueError(
            f"{source}: expected a {CANVAS_WIDTH}x{CANVAS_HEIGHT} canvas, got {img.size[0]}x{img.size[1]}"
        )
    rgba = img.convert("RGBA")
    grid = [[0] * CANVAS_WIDTH for _ in range(CANVAS_HEIGHT)]
    for y in range(CANVAS_HEIGHT):
        for x in range(CANVAS_WIDTH):
            r, g, b, a = rgba.getpixel((x, y))
            if a < 128:
                continue
            lum = (r * 299 + g * 587 + b * 114 + 500) // 1000
            grid[y][x] = min(range(1, 16), key=lambda v: (abs(GRAY[v] - lum), v))
    return grid


def read_rom_file(rom_path, index=985):
    data = Path(rom_path).read_bytes()
    fat = struct.unpack_from("<I", data, 0x48)[0]
    start, end = struct.unpack_from("<II", data, fat + 8 * index)
    return data[start:end]


def read_manifest(directory):
    path = directory / "manifest.tsv"
    if not path.exists():
        return None
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def group_nameplates(specs, grids):
    """Collapse identical (name, width, pixels) entries and assign filenames."""
    groups = []
    by_key = {}
    for (name, width, widths, offsets), grid in zip(specs, grids):
        key = (name, width, tuple(tuple(row) for row in grid))
        group = by_key.get(key)
        if group is None:
            group = {
                "name": name,
                "width": width,
                "widths": widths,
                "occurrences": [],
                "grid": grid,
            }
            by_key[key] = group
            groups.append(group)
        group["occurrences"].append(tuple(offsets))
    name_counts = Counter(group["name"] for group in groups)
    name_seen = Counter()
    for group in groups:
        name = group["name"]
        name_seen[name] += 1
        safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip().rstrip(".")
        if name_counts[name] > 1 and name_seen[name] > 1:
            safe = f"{safe} ({name_seen[name]})"
        group["file"] = f"{safe}.png"
    return groups


def manifest_row(group):
    return {
        "file": group["file"],
        "name": group["name"],
        "width": group["width"],
        "pieces": ",".join(map(str, group["widths"])),
        "copies": len(group["occurrences"]),
        "offsets": "|".join(",".join(f"0x{o:X}" for o in occurrence)
                           for occurrence in group["occurrences"]),
    }


def fallback_manifest_rows(specs):
    grids = [_grid(name, width) for name, width, widths, offsets in specs]
    return [manifest_row(group) for group in group_nameplates(specs, grids)]


def export_plates(out_dir, rom_path):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    specs = list(plate_specs())
    data = read_rom_file(rom_path, 985)
    grids = [decode_plate(data, width, widths, offsets)
             for name, width, widths, offsets in specs]
    groups = group_nameplates(specs, grids)
    old_rows = read_manifest(out_dir) or []
    new_files = {group["file"] for group in groups}
    for group in groups:
        grid_to_image(group["grid"]).save(out_dir / group["file"])
    rows = [manifest_row(group) for group in groups]
    with (out_dir / "manifest.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in old_rows:
        stale = out_dir / row["file"]
        if row["file"] not in new_files and stale.exists():
            stale.unlink()
    print(f"Exported {len(groups)} unique nameplate images ({CANVAS_WIDTH}x{CANVAS_HEIGHT}) "
          f"covering {len(specs)} speaker layouts to {out_dir}")


def import_plates(directory, rom_path):
    directory = Path(directory)
    specs = list(plate_specs())
    rows = read_manifest(directory)
    if rows is None:
        rows = fallback_manifest_rows(specs)
    baseline = generated_plate_writes()
    clean = (ROOT / "rom/goemon.nds").read_bytes()
    fat, = struct.unpack_from("<I", clean, 0x48)
    first, last = struct.unpack_from("<II", clean, fat + 8 * 985)
    clean = clean[first:last]
    existing = {}
    if OVERRIDES.exists():
        stored = json.loads(OVERRIDES.read_text(encoding="utf8"))
        existing = {int(offset, 16): bytes.fromhex(pixels)
                    for offset, pixels in stored.get("offsets", {}).items()}
    seen = {}
    processed = 0
    found = 0
    for row in rows:
        filename = row["file"]
        path = directory / filename
        if not path.exists():
            continue
        found += 1
        width = int(row["width"])
        widths = tuple(int(x) for x in row["pieces"].split(","))
        assert sum(widths) == width, (row["name"], widths, width)
        occurrences = [tuple(int(x, 16) for x in occurrence.split(","))
                       for occurrence in row["offsets"].split("|")]
        img = Image.open(path)
        grid = image_to_grid(img, path)
        for y in range(CANVAS_HEIGHT):
            for x in range(width, CANVAS_WIDTH):
                if grid[y][x]:
                    raise ValueError(
                        f"{filename}: pixel at x={x}, y={y} is outside the {width}px plate width; "
                        "the plate is anchored at the top-left of the 72x16 canvas"
                    )
        parts = encode_parts(grid, width, widths)
        if all(clean[offset:offset + len(part)] == part
               for occurrence in occurrences for offset, part in zip(occurrence, parts)):
            # Still the Japanese original, so not an edit: use the English plate.
            for occurrence in occurrences:
                for offset in occurrence:
                    existing.pop(offset, None)
            continue
        print("edited:", filename)
        for occurrence in occurrences:
            assert len(occurrence) == len(parts), (filename, occurrence, parts)
            for offset, part in zip(occurrence, parts):
                if offset in seen and seen[offset][0] != part:
                    raise ValueError(
                        f"Shared piece 0x{offset:X} differs between {seen[offset][1]} and {filename}; "
                        "keep shared nameplate pieces identical in every file that uses them"
                    )
                seen[offset] = (part, filename)
        processed += 1
    if found == 0:
        raise ValueError(f"No exported nameplate PNGs found in {directory}")
    for offset, (part, filename) in seen.items():
        if part == baseline[offset]:
            existing.pop(offset, None)
        else:
            existing[offset] = part
    if existing:
        payload = {
            "format": 1,
            "note": "Manual nameplate overrides written by tools/nameplates.py import",
            "offsets": {f"0x{offset:X}": part.hex() for offset, part in sorted(existing.items())},
        }
        OVERRIDES.parent.mkdir(parents=True, exist_ok=True)
        OVERRIDES.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf8")
    elif OVERRIDES.exists():
        OVERRIDES.unlink()
    combined = dict(baseline)
    combined.update(existing)
    rom_path = Path(rom_path)
    if rom_path.exists():
        data = bytearray(rom_path.read_bytes())
        fat = struct.unpack_from("<I", data, 0x48)[0]
        start, end = struct.unpack_from("<II", data, fat + 8 * 985)
        for offset, part in combined.items():
            assert 0 <= offset <= end - start - len(part), hex(offset)
            data[start + offset:start + offset + len(part)] = part
        rom_path.write_bytes(data)
        patched = f"patched {rom_path}"
    else:
        patched = f"{rom_path} not found; run tools/build.py to apply"
    print(f"{processed} edited of {found} PNGs; {len(existing)} piece override(s) stored; {patched}")


def main():
    ap = ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    ex = sub.add_parser("export", help="export every unique nameplate to 72x16 PNGs")
    ex.add_argument("--out", default=str(ROOT / "nameplates"))
    ex.add_argument("--rom", default=str(ROOT / "rom/goemon.nds"))
    im = sub.add_parser("import", help="reinsert edited nameplate PNGs")
    im.add_argument("--dir", default=str(ROOT / "nameplates"))
    im.add_argument("--rom", default=str(ROOT / "build/goemon-court.nds"))
    args = ap.parse_args()
    if args.command == "export":
        export_plates(args.out, args.rom)
    else:
        import_plates(args.dir, args.rom)


if __name__ == "__main__":
    main()
