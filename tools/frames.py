"""Check captured English text against the exact dark ink of each letter."""
from PIL import Image
from pathlib import Path
import sys
from lettering import BLANKS, CHARS, glyph
from check_rom import ROOT

DARK = 45                        # ink levels 13-15 are darker than this on screen


def mask(ch):
    """The letter's dark pixels, row by row, with the blank column before it."""
    step, ink = glyph(ch)
    return bytes(i < len(row) and row[i] >= 13 for row in ink for i in range(step))


def dark_pixels(image):
    return image.convert("L").point([int(i < DARK) for i in range(256)])


# Widest first: a narrow letter may match the start of a wide one.
LETTERS = sorted(((glyph(ch)[0], mask(ch), ch) for ch in CHARS if ch not in BLANKS), reverse=True)
assert len({(step, ink) for step, ink, ch in LETTERS}) == len(LETTERS)


def read_line(dark, x, y, end):
    text = ""
    # A portrait's outline may touch the blank column before the first letter.
    dark.paste(0, (x, y, x+1, y+16))
    while x < end:
        for step, ink, ch in LETTERS:
            if dark.crop((x, y, x+step, y+16)).tobytes() == ink:
                break
        else:
            step = BLANKS[" "]
            ch = "~" if any(dark.crop((x, y, x+step, y+16)).tobytes()) else " "
        text += ch
        x += step
    return text.rstrip(" ~")


def read(path):
    with Image.open(path) as frame:
        dark = dark_pixels(frame)
        for x0 in [88, 48]:
            yield "|".join(read_line(dark, x0, y, x0+160)
                           for y in [104, 128, 152]).rstrip("|")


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
