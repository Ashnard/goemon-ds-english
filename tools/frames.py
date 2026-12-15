"""Check captured English text against the exact black ink of each 8x16 tile."""
from PIL import Image
from pathlib import Path
import sys
from lettering import tile, CHARS
from check_rom import ROOT


def mask(ch):
    return bytes(v == 15 for byte in tile(ch) for v in (byte & 15, byte >> 4))


def trim(cell):
    # Portrait outlines sometimes touch the blank leading column.
    return bytes(v for i, v in enumerate(cell) if i % 8)


lookup = {trim(mask(ch)): ch for ch in CHARS}


def read(path):
    with Image.open(path) as frame:
        dark = frame.convert("L").point([int(i < 45) for i in range(256)])
        for x0 in [88, 48]:
            lines = []
            for y in [104, 128, 152]:
                cells = [lookup.get(trim(dark.crop((x, y, x+8, y+16)).tobytes()), "~")
                         for x in range(x0, x0+160, 8)]
                lines.append("".join(cells).rstrip(" ~"))
            yield "|".join(lines).rstrip("|")


def rows(files=None):
    result = []
    for row in (ROOT/"translation/court.tsv").read_text(encoding="utf8").splitlines()[1:]:
        start, end, expected = row.split("\t")
        result.append((start, expected))
    extra = ROOT/"translation/dialogue.tsv"
    if extra.exists():
        for row in extra.read_text(encoding="utf8").splitlines()[1:]:
            name, start, end, expected = row.split("\t")
            if files is None or name in files:
                result.append((f"{name}:{start}", expected))
    return result


if __name__ == "__main__":
    dirs = []
    files = None
    args = sys.argv[1:]
    while args:
        arg = args.pop(0)
        if arg == "--files":
            files = set(args.pop(0).split(","))
        else:
            dirs.append(arg)
    found = {}
    for directory in dirs:
        for path in sorted(Path(directory).glob("f??????.png")):
            if path.stat().st_size:
                for text in read(path):
                    found.setdefault(text, str(path))
    missing = []
    previous = ""
    for label, expected in rows(files):
        # The tattoo reveal appends a line to the magistrate's previous speech.
        display = previous+"|"+expected if label == "1D2E" else expected
        previous = expected
        print(label, found.get(display, "missing"), expected)
        if display not in found:
            missing.append(label)
    if missing:
        sys.exit("No full frame for " + ", ".join(missing))
