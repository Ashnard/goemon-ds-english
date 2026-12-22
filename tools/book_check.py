"""QA: read captured storybook pages letter by letter.

    python tools/book_preview.py 2
    python .agents/skills/translate-retro-game/scripts/emu.py work/book2.nds --out DIR \\
        --route tools/routes/storybook-all.txt --frames 6200 --shot-every 20
    python -X utf8 tools/book_check.py 2 DIR

Every page must be seen complete before it is turned, and the right page must
stay empty until the left one is complete.  The prologue (1) needs
--frames 14000 --timeout 900.
"""
import sys
from pathlib import Path

from PIL import Image

import storybook
from book_preview import sequence
from frames import mask, trim

WINDOWS = ((12, 8), (140, 8))    # first letter of the left and the right page
ROW, CELL = 18, (8, 16)


def spreads(chapter):
    """[(left lines, right lines)] of a sequence, in order."""
    data, report = storybook.original_file(), []
    storybook.build(data, report=report)
    start, end = storybook.sequences(data)[sequence(chapter)]
    return [("\n".join(left), "\n".join(right))
            for at, left, right in storybook.spreads(report) if start <= at < end]


def printed(cell, ch):
    """True if cell shows ch; a head may reach into the blank rows below it."""
    ink = trim(mask(ch))
    used = ink.rindex(1) // 7 * 7 + 7
    return trim(cell)[:used] == ink[:used]


def letters(dark, side, text):
    """How many letters of text are on the page, in typing order."""
    x0, y0 = WINDOWS[side]
    seen = 0
    for row, line in enumerate(text.split("\n")):
        for col, ch in enumerate(line):
            if ch == " ":
                continue
            x, y = x0 + 8 * col, y0 + ROW * row
            if not printed(dark.crop((x, y, x + CELL[0], y + CELL[1])).tobytes(), ch):
                return seen
            seen += 1
    return seen


def main(chapter, folder):
    pages = [(a, b, *(len("".join(t.split())) for t in (a, b))) for a, b in spreads(chapter)]
    complete, early = set(), set()
    for path in sorted(Path(folder).glob("f0*.png")):
        with Image.open(path) as shot:
            dark = (shot.convert("L").crop((0, 192, 256, 384))
                    .point([int(i < 45) for i in range(256)]))
        for k, (left, right, nl, nr) in enumerate(pages):
            a, b = letters(dark, 0, left), letters(dark, 1, right)
            if (a, b) == (nl, nr):
                complete.add(k)
            # Three letters are enough to know the spread.
            elif a >= 3 and b and a < nl:
                early.add((k, path.name))
    for k, page in enumerate(pages):
        if k not in complete:
            print(f"chapter {chapter} spread {k + 1}: never complete: {page[:2]}")
    for k, name in sorted(early):
        print(f"chapter {chapter} spread {k + 1}: right page starts early in {name}")
    print(f"chapter {chapter}: {len(complete)} of {len(pages)} spreads complete, "
          f"{len({k for k, name in early})} started early")
    return len(complete) < len(pages) or bool(early)


if __name__ == "__main__":
    raise SystemExit(main(int(sys.argv[1]), sys.argv[2]))
