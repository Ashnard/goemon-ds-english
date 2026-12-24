"""List dialogue pages with their Japanese, for translating.

    python -X utf8 tools/worklist.py ss_demo_a1_n1.dat ...
    python -X utf8 tools/worklist.py court

Each row is: start, letters that fit, speaker, Japanese, current text.  The Japanese is
shown without readings, pauses or speed changes; [xxxx] is a glyph that has not
been identified.  A '+' before the start means the text may be added below the
page before it, so both together must stay within three lines.
"""
import re
import struct
import sys

import ndspy.rom

import pages
from check_rom import ROOT
from lettering import PAGE

COURT = "ss_demo_a1_n0.dat"
SPEAKER, NOBODY = 167, 173       # commands: show a portrait, take it away
NAMES = {0: "Goemon", 1: "Ebisumaru", 2: "Yae", 3: "Sasuke", 15: "Local", 4: "Tokutaro", 5: "Omitsu", 7: "Suzu",
         8: "Abbot", 9: "Mr. Goemon", 10: "Hirukomaru", 11: "Sasuke (gang)", 12: "Monster", 24: "Wise Old Man",
         39: "Kamohei", 49: "Porter", 59: "Imaemon", 44: "Old Man", 60: "Kamao", 69: "Mean Old Man",
         80: "Mean Old Lady", 94: "Elder", 95: "Hitoe", 187: "Ninja", 188: "Ninja", 203: "Perry", 210: "Lantern Genie", 216: "???",
         204: "Lord", 228: "McGuinness", 229: "Kurobee", 230: "Marble Red", 231: "Marble Blue",
         232: "Marble Yellow", 233: "Marble Green", 234: "Marble Black",
         100: "Hyottoko 1", 101: "Hyottoko 2", 104: "Hyottoko 5", 105: "Hyottoko 6",
         106: "Hyottoko Baby", 107: "Trainee", 108: "Granny", 109: "Yamanba",
         111: "Masakado", 112: "Susanoo", 113: "Amaterasu", 114: "Ooka Echizen", 115: "Ebisu",
         122: "Jurojin", 125: "Benzaiten", 197: "Mr. Oda", 198: "Mr. Imagawa", 206: "Bishamonten",
         207: "Hotei", 208: "Fukurokuju", 209: "Daikokuten",
         13: "Local", 17: "Local", 18: "Local", 29: "Woman", 31: "Woman", 37: "Woman",
         123: "Guard", 124: "Guard", 161: "Old Man", 199: "Okame 1", 200: "Okame 2", 201: "Okame 3", 129: "Local", 131: "Local",
         127: "Kin'emon",
         128: "Kin'emon (tattoo)", 215: "Guard", 223: "Prisoner", 239: "Kensuke"}


def plain(text):
    return re.sub(r"\{r.*?\}|\{[ws]\d+\}", "", text)


def room(data, start, end, lines=3):
    """Letters the original span can hold on a page of three lines."""
    speed, p = 0, start
    while p < end:
        speed += 4 * (data[p + 1] == 7)
        p += 2 + 2 * data[p]
    return min(PAGE, (end - start - speed) // 2 - 2 * lines + 1)


def rows(name):
    """[(start, end, current text)] of one file."""
    if name == "court":
        table = (ROOT / "translation/court.tsv").read_text(encoding="utf8").splitlines()[1:]
        return [(int(a, 16), int(b, 16), t) for a, b, t in (r.split("\t") for r in table)]
    table = (ROOT / "translation/dialogue.tsv").read_text(encoding="utf8").splitlines()[1:]
    return [(int(a, 16), int(b, 16), t) for n, a, b, t in (r.split("\t") for r in table) if n == name]


def joined(data, start, end):
    """True if nothing between two pages waits (10) or clears the box (13)."""
    while start < end:
        if data[start + 1] in (10, 13):
            return False
        start += 2 + 2 * data[start]
    return start == end


def speakers(data, spans):
    """Portrait number shown on each page, or None."""
    out, who, p = [], None, None
    if spans:
        # Commands before the first page: the longest run that ends exactly there.
        first = spans[0][0]
        for start in range(max(0, first - 1200), first, 2):
            q = start
            while q < first:
                q += 2 + 2 * data[q]
            if q == first:
                p = start
                break
    for start, end in spans:
        while p is not None and p < start:
            if data[p + 1] == NOBODY:
                who = None
            elif data[p + 1] == SPEAKER:
                who, = struct.unpack_from("<H", data, p + 2)
            p += 2 + 2 * data[p]
        out.append(who)
        p = end
    return out


def script(rom, name):
    """[(start, end, mark, room, portrait, Japanese, current text)] of one file."""
    data = rom.files[rom.filenames.idOf(COURT if name == "court" else name)]
    source, table, last, out = pages.clusters(data), rows(name), None, []
    for (start, end, text), who in zip(table, speakers(data, [r[:2] for r in table])):
        japanese = "/".join(plain(t) for a, b, t in source if a < end and b > start)
        mark = "+" if last is not None and joined(data, last, start) else ""
        out.append((start, end, mark, room(data, start, end), who, japanese, text))
        last = end
    return out


def main(names):
    rom = ndspy.rom.NintendoDSRom((ROOT / "rom/goemon.nds").read_bytes())
    for name in names:
        print("###", name)
        for start, _, mark, size, who, japanese, text in script(rom, name):
            print(f"{mark}{start:04X}\t{size}\t{NAMES.get(who, who)}\t{japanese}\t{text}")


if __name__ == "__main__":
    main(sys.argv[1:] or sys.exit(__doc__))
