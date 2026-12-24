"""Put translated pages into the tables, wrapped to the dialogue box.

    python -X utf8 tools/settext.py FILE...

Each input file has '### name' headings as printed by tools/worklist.py, then
rows of 'start<TAB>text'.  Lines are broken here; write '|' only to force a new
line.  Nothing is saved unless every page fits.
"""
import sys

import ndspy.rom

import worklist
from check_rom import ROOT
from lettering import LINES, page_problem, width


def wrap(text):
    lines = []
    for part in text.split("|"):
        lines.append("")
        for word in part.split():
            longer = (lines[-1] + " " + word).strip()
            if lines[-1] and width(longer) > LINES[min(len(lines), len(LINES)) - 1]:
                lines.append(word)
            else:
                lines[-1] = longer
    if text.startswith(" "):     # follows a number the game prints
        lines[0] = " " + lines[0]
    return lines


def problem(data, start, end, lines):
    fault = page_problem(lines)
    room = worklist.room(data, start, end, len(lines))
    if not fault and sum(map(len, lines)) > room:
        fault = f"{sum(map(len, lines))} letters, this page holds {room}"
    return fault


def main(paths):
    rom = ndspy.rom.NintendoDSRom((ROOT / "rom/goemon.nds").read_bytes())
    new, name = {}, None
    for path in paths:
        for line in open(path, encoding="utf8").read().splitlines():
            if line.startswith("### "):
                name = line[4:].strip()
            elif line.strip():
                start, text = line.split("\t")
                assert (name, int(start.lstrip("+"), 16)) not in new, line
                new[name, int(start.lstrip("+"), 16)] = text
    bad = 0
    tables = {}
    for name in {n for n, _ in new}:
        data = rom.files[rom.filenames.idOf(worklist.COURT if name == "court" else name)]
        ends = {start: end for start, end, _ in worklist.rows(name)}
        left = sorted(set(ends) - {s for n, s in new if n == name})
        if left:
            print(name, "not given:", " ".join(f"{s:04X}" for s in left))
        for (n, start), text in new.items():
            if n != name:
                continue
            lines = wrap(text)
            fault = problem(data, start, ends[start], lines)
            if fault:
                print(f"{name} {start:04X} {'|'.join(lines)}: {fault}")
                bad += 1
            tables[name, start] = "|".join(lines)
    if bad:
        sys.exit(f"{bad} pages do not fit; nothing saved")
    for file in ("court", "dialogue"):
        path = ROOT / f"translation/{file}.tsv"
        rows = path.read_text(encoding="utf8").splitlines()
        for k, row in enumerate(rows[1:], 1):
            cells = row.split("\t")
            key = ("court", int(cells[0], 16)) if file == "court" else (cells[0], int(cells[1], 16))
            if key in tables:
                rows[k] = "\t".join([*cells[:-1], tables[key]])
        path.write_text("\n".join(rows) + "\n", encoding="utf8", newline="\n")
    print(len(tables), "pages saved")


if __name__ == "__main__":
    main(sys.argv[1:] or sys.exit(__doc__))
