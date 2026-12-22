"""Check the storybook's vertical columns against the pictures on its pages.

The narrator sits at the bottom of the right page and a speaker's head hangs
over the top of the first column of a speech.  Both hide text:

- a column under a head must start with two spaces, as in the original;
- on the right page the columns may hold LIMITS letters, spaces included.

Opcodes in ss_stage_demo.dat: 98 chooses the page (0 right, 1 left), 6 ends a
column, 13 turns to a new spread, 61 with (2, 0, 5, 2, 0, n) shows speaker n
(1-4) over the next column or hides the heads (5).

    python -X utf8 tools/bookfit.py    # list every column with its room
"""
import struct
import sys

BOOK = "ss_stage_demo.dat"
LIMITS = (9, 7, 7, 9)            # right page, from the first (rightmost) column
LEFT = 11                        # left page: down to the lower edge
FIRST = 0x500                    # the scripts start after the name tables


def columns(data, rows):
    """Yield (row starts, right page?, column number, text, head above?).
    rows: {start: (end, lines)} from dialogue.tsv."""
    p, side, heads, newest = FIRST, 0, set(), None
    number, text, used = [0, 0], "", []

    def headed():
        # A head stays over the first column when the page turns; one that
        # appears later hangs over the column that comes next.
        return side in heads and not number[side] or newest == (side, number[side])

    while p + 2 <= len(data):
        n, op = data[p], data[p + 1]
        args = struct.unpack_from(f"<{n}H", data, p + 2) if p + 2 + 2 * n <= len(data) else ()
        if p in rows:
            end, lines = rows[p]
            used.append(p)
            for k, line in enumerate(lines):
                if k:
                    if text:
                        yield used, side == 0, number[side], text, headed()
                        number[side] += 1
                    text, used = "", [p]
                text += line
            p = end
            continue
        if op in (6, 13, 98) and text:
            yield used, side == 0, number[side], text, headed()
            number[side] += 1
            text, used = "", []
        if op == 13:
            number, side, newest = [0, 0], 0, None
        elif op == 98:
            side = args[0]
        elif op == 61 and args[:5] == (2, 0, 5, 2, 0):
            if args[5] == 5:
                heads, newest = set(), None
            else:
                heads.add(side)
                newest = side, number[side]
        p += 2 + 2 * n


def problems(data, rows, everything=False):
    found = list(columns(data, rows))
    for k, (used, right, number, text, head) in enumerate(found):
        # A head in the middle of a page also reaches over the column before it.
        head = head or k + 1 < len(found) and found[k + 1][4] and found[k + 1][2] == number + 1
        room = LIMITS[min(number, 3)] if right else LEFT
        bad = len(text) > room or head and not text.startswith("  ")
        if bad or everything:
            yield (f"{'!!' if bad else '  '} {' '.join(f'{p:04X}' for p in used):14} "
                   f"{'right' if right else 'left '} {number + 1} {len(text):2}/{room:<2} "
                   f"{'head ' if head else '     '}{text!r}")


def load():
    import ndspy.rom
    from check_rom import ROOT
    rom = ndspy.rom.NintendoDSRom((ROOT / "rom/goemon.nds").read_bytes())
    rows = {}
    for line in (ROOT / "translation/dialogue.tsv").read_text(encoding="utf8").splitlines()[1:]:
        name, a, b, text = line.split("\t")
        if name == BOOK:
            rows[int(a, 16)] = (int(b, 16), text.split("|"))
    return rom.getFileByName(BOOK), rows


if __name__ == "__main__":
    print("\n".join(problems(*load(), everything="all" in sys.argv[1:])))
