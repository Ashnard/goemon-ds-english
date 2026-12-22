"""Check dialogue.tsv line lengths, glyphs, fixed byte budgets and storybook
pages before a build."""
import ndspy.rom
from check_rom import ROOT
from lettering import CHARS
import storybook


def main():
    rom = ndspy.rom.NintendoDSRom((ROOT/"rom/goemon.nds").read_bytes())
    ids = {}
    for i in range(len(rom.files)):
        name = rom.filenames.filenameOf(i)
        if name:
            ids[name] = i
    bad = 0
    rows = (ROOT/"translation/dialogue.tsv").read_text(encoding="utf8").splitlines()[1:]
    for row in rows:
        name, a, b, text = row.split("\t")
        data = rom.files[ids[name]]
        start, end = int(a, 16), int(b, 16)
        p = start
        speed_len = 0
        while p < end:
            n, op = data[p], data[p+1]
            if op == 7:
                speed_len += 4
            p += 2+2*n
        if p != end:
            print("SPAN", name, a, b)
            bad += 1
            continue
        lines = text.split("|")
        if len(lines) == 3 and len(lines[2]) > 18:
            print("ADVANCE ICON", name, a, lines[2])
            bad += 1
        size = end-start
        for line in lines:
            if len(line) > 20 or any(ch not in CHARS for ch in line):
                print("LINE", name, a, len(line), repr(line),
                      [ch for ch in line if ch not in CHARS])
                bad += 1
        if len(lines) > 3:
            print("COUNT", name, a, lines)
            bad += 1
        extra = (size-speed_len)//2 - sum(map(len, lines)) - 2*len(lines) + 1 + lines.count("")
        if extra < 0:
            caps = [(size-speed_len)//2 - (2*n-1) for n in (1, 2, 3)]
            print("FULL", name, a, "size", size, "speed", speed_len,
                  "lines", [len(x) for x in lines], "total", sum(map(len, lines)), "caps", caps)
            bad += 1
    for problem in storybook.problems(storybook.original_file()):
        print("BOOK", problem)
        bad += 1
    menu_count = 0
    menus = ROOT/"translation/menus.tsv"
    if menus.exists():
        for row in menus.read_text(encoding="utf8").splitlines()[1:]:
            name, a, b, labels_text = row.split("\t")
            labels = labels_text.split("|")
            data = rom.files[ids[name]]
            start, end = int(a, 16), int(b, 16)
            p = start
            text_slots = 0
            rebuilt_size = 0
            while p < end:
                n, op = data[p], data[p+1]
                if op == 3:
                    text_slots += 1
                    rebuilt_size += 2 + 2*len(labels[text_slots-1])
                else:
                    rebuilt_size += 2 + 2*n
                p += 2+2*n
            if p != end or text_slots != len(labels) or rebuilt_size != end-start:
                print("MENU", name, a, b, "slots", text_slots, "labels", labels,
                      "bytes", rebuilt_size, "need", end-start)
                bad += 1
            for label in labels:
                if not label or any(ch not in CHARS for ch in label):
                    print("MENU LABEL", name, a, repr(label))
                    bad += 1
            menu_count += 1
    print(f"{len(rows)} dialogue pages and {menu_count} menus checked, {bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
