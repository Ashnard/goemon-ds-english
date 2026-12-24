"""The illustrated storybook (ss_stage_demo.dat): horizontal pages, word-wrapped.

The original is vertical and starts on the right page.  The page setup is script
data, so init_demo is changed to horizontal lines and the two text windows trade
places: the left page is read first.  Each sequence is then compiled again from
translation/storybook.tsv.  Every command but text, new lines and text speed
stays, in order; the words saved or spent stay inside the sequence, which keeps its size.

storybook.tsv: start and end of the original text, and the English.  The rows of
a page run on as one paragraph; '|' starts a new line.  Words wrap at WIDTH.
The narrator sits at the bottom of the right page, so it holds fewer lines, and
the two lines beside a speaker's head are indented.

Commands: 3 text, 4 wait, 6 new line, 7 frames per letter, 13 turn the page,
61 with (2, 0, 5, 2, 0, n) shows speaker n (1-4) at the text cursor or hides the
heads (5), 98 chooses the window, 103 its rectangle, 132 vertical text,
133 letter and line spacing, 136 letter spacing and number of lines, 175/178 voice.

The game types text while the script runs on.  Only some commands hold the script
until the text is done: 3, 6, 7 and 10 do, 13, 98, 4 and 178 do not.  So every
row is followed by a 7, which also sets the pace of the next row.  It comes after
the row's voice commands: 178 (voice, 1) waits for a voice to start, and would
wait for ever if the voice were already over.  A row of several lines has that
178 before its first line break, as a 6 waits for the text too.

    python -X utf8 tools/storybook.py    # print every page as it is laid out
"""
import struct

from check_rom import ROOT
from lettering import CHARS, INDENT, width

BOOK = "ss_stage_demo.dat"
WIDTH = 103                      # pixels across a page; wider lines need more letters
LINES = (8, 6)                   # left page, right page (above the narrator)
LETTERS = 116                    # on both pages: the game shows 120 and drops the rest
HEAD_LINES = 2                   # lines indented beside a head
SETUP = {                        # init_demo: offset: (command, old, new)
    0x1ba: (103, (144, 8, 240, 173), (12, 8, 116, 173)),
    0x1c8: (132, (1,), (0,)),
    0x1cc: (136, (0xffff, 4), (0, 2)),
    0x1d6: (103, (16, 8, 112, 173), (140, 8, 244, 173)),
    0x1e4: (132, (1,), (0,)),
    0x1e8: (136, (0xffff, 4), (0, 2)),
}
SPACING = 133                    # replaces 136: 18 px from line to line


def table():
    rows = {}
    for line in (ROOT / "translation/storybook.tsv").read_text(encoding="utf8").splitlines()[1:]:
        a, b, text = line.split("\t")
        assert text and all(ch in CHARS or ch == "|" for ch in text), line
        rows[int(a, 16)] = (int(b, 16), text)
    return rows


def record(op, *args):
    return struct.pack(f"<BB{len(args)}H", len(args), op, *args)


def commands(data, p, end):
    while p < end:
        n, op = data[p], data[p + 1]
        yield p, op, struct.unpack_from(f"<{n}H", data, p + 2)
        p += 2 + 2 * n
    assert p == end, hex(p)


def sequences(data):
    """{name: (start, end)} of the scripts, from the table at 0x90."""
    out = {}
    for off in range(0x90, 0x16c, 20):
        name, code, words = struct.unpack_from("<III", data, off)
        name, code = name - 0x80000000, code - 0x80000000
        out[data[name:data.index(0, name)].decode()] = code, code + 2 * words
    return out


def original_text(data, start, end, speed):
    """Letters and frames of an original row, readings left out."""
    letters = frames = 0
    reading = False
    for p, op, args in commands(data, start, end):
        assert op in (3, 5, 6, 7, 96, 97), hex(p)
        if op in (96, 97):
            reading = op == 96
        elif op == 7:
            speed = args[0]
        elif op == 3 and not reading:
            letters += len(args)
            frames += speed * len(args)
    return letters, frames, speed


class Page:
    """The text window of one side: where the next word goes."""

    def __init__(self):
        self.head = None
        self.clear()

    def clear(self):
        self.lines = [""]

    def start(self):
        """Indent a line that begins beside a head."""
        k = len(self.lines) - 1
        if self.head is not None and self.head <= k < self.head + HEAD_LINES:
            return INDENT
        return ""

    def add(self, text):
        """Lay out text; returns pieces to print, with None for a new line."""
        out = []
        for part_no, part in enumerate(text.split("|")):
            fresh = part_no > 0
            for word in part.split():
                line = self.lines[-1]
                blank = not line
                if not blank and (fresh or width(line + " " + word) > WIDTH):
                    out.append(None)
                    self.lines.append("")
                    blank = True
                fresh = False
                if blank:
                    piece = self.start() + word
                    self.lines[-1] += piece
                else:
                    piece = " " + word
                    self.lines[-1] += piece
                out.append(piece)
        return out


def waits(code):
    """True if no page is left, turned or voiced over while its text is typed,
    and no voice is waited for after a wait for text."""
    typing, started = False, None
    for p, op, args in commands(code, 0, len(code)):
        if op == 3:
            typing = True
        elif op in (6, 7, 10):
            typing, started = False, None
        elif op == 175:
            if typing:
                return False
            started = args
        elif op == 178:
            if args[2] == 1 and args[:2] != started:
                return False
        elif typing and op != 4:
            return False
    return True


def compile_sequence(data, start, end, rows, report):
    """The sequence with English text, as bytes of the same length."""
    out = bytearray()
    pages = (Page(), Page())
    side, speed, p = 0, 8, start
    barrier = None                   # the 7 after the last row
    shown = [None, None]

    def finish(k):
        page = pages[k]
        if any(page.lines):
            report.append((shown[k], k, page.head, list(page.lines)))

    while p < end:
        if p in rows:
            stop, text = rows[p]
            page = pages[side]
            shown[side] = shown[side] or p
            letters, frames, speed = original_text(data, p, stop, speed)
            pieces = page.add(text)
            count = sum(len(x) for x in pieces if x)
            # Keep the pace of the recorded voice.
            pace = max(1, round(frames / count))
            if barrier is None:
                out += record(7, pace)
            else:
                struct.pack_into("<H", out, barrier + 2, pace)
            p = stop
            if data[p:p + 2] == b"\x00\x06":
                p += 2                      # rows run on; Page places the breaks
            early = b""
            if data[p:p + 2] == b"\x03\xb2" and data[p + 6:p + 8] == b"\x01\x00":
                early = data[p:p + 8]       # wait for the voice before a line break
                p += 8
            run = ""
            for piece in pieces + [None]:
                if piece is not None:
                    run += piece
                    continue
                if run:
                    out += record(3, *(1500 + CHARS.index(ch) for ch in run))
                    run = ""
                    out += early
                    early = b""
                out += record(6)
            del out[-2:]                    # the last None only flushes
            while data[p + 1] in (4, 178):  # pauses and voice waits of this row
                out += data[p:p + 2 + 2 * data[p]]
                p += 2 + 2 * data[p]
            barrier = len(out)
            out += record(7, pace)
            continue
        n, op = data[p], data[p + 1]
        args = struct.unpack_from(f"<{n}H", data, p + 2)
        assert op not in (3, 96), hex(p)
        if op == 98:
            side = args[0]
        elif op == 7:
            speed = args[0]                 # replaced by the pace above
            p += 4
            continue
        elif op == 13:
            for k in (0, 1):
                finish(k)
                pages[k].clear()
                shown[k] = None
        elif op == 61 and args[:5] == (2, 0, 5, 2, 0):
            if args[5] == 5:
                for page in pages:
                    page.head = None
            else:
                page = pages[side]
                if page.lines[-1]:
                    out += record(6)
                    page.lines.append("")
                page.head = len(page.lines) - 1
        out += data[p:p + 2 + 2 * n]
        p += 2 + 2 * n
    assert p == end
    assert waits(out), hex(start)
    spare = end - start - len(out)
    report.append((start, spare))
    return bytes(out) + bytes(max(0, spare))


def build(data, rows=None, report=None):
    """The whole file, same size."""
    rows = table() if rows is None else rows
    report = [] if report is None else report
    new = bytearray(data)
    for off, (op, old, value) in SETUP.items():
        assert data[off:off + 2 + 2 * len(old)] == record(op, *old), hex(off)
        new[off:off + 2 + 2 * len(value)] = record(SPACING if op == 136 else op, *value)
    used = set()
    for name, (start, end) in sequences(data).items():
        if any(start <= a < end for a in rows):
            new[start:end] = compile_sequence(data, start, end, rows, report)[:end - start]
            used |= {a for a in rows if start <= a < end}
    assert used == set(rows) and len(new) == len(data)
    return bytes(new)


def spreads(report):
    """[(first row, left lines, right lines)] from a build report."""
    out, last = [], 1
    for item in report:
        if len(item) == 2:
            last = 1
            continue
        at, side, head, lines = item
        if side <= last:
            out.append([at, [], []])
        out[-1][1 + side] = lines
        last = side
    return out


def problems(data):
    report = []
    build(data, report=report)
    for at, left, right in spreads(report):
        letters = sum(map(len, left + right))
        if letters > LETTERS:
            yield f"{at:04X}: {letters} letters on two pages, the game shows {LETTERS}"
    for item in report:
        if len(item) == 2:
            if item[1] < 0:
                yield f"sequence {item[0]:04X} is {-item[1]} bytes too long"
            continue
        at, side, head, lines = item
        if len(lines) > LINES[side]:
            yield f"{at:04X}: {len(lines)} lines, the page holds {LINES[side]}"
        for line in lines:
            if width(line) > WIDTH:
                yield f"{at:04X}: {line!r} is too wide"


def original_file():
    import ndspy.rom
    return ndspy.rom.NintendoDSRom((ROOT / "rom/goemon.nds").read_bytes()).getFileByName(BOOK)


if __name__ == "__main__":
    data, report = original_file(), []
    build(data, report=report)
    for item in report:
        if len(item) == 2:
            print(f"== sequence {item[0]:04X}, {item[1]} bytes left\n")
        else:
            at, side, head, lines = item
            print(f"{at:04X} {('left', 'right')[side]}{' head' if head is not None else ''}")
            print("\n".join("    " + line for line in lines))
    print("\n".join(problems(data)) or "every page fits")
