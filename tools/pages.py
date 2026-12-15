"""Dump decoded story-page spans from the A5EJ script files."""
import struct
import sys
import ndspy.rom
from check_rom import ROOT
import check

ALLOWED = {3, 5, 6, 7, 96, 97}


def decode(data, pos, n):
    vals = struct.unpack_from(f"<{n}H", data, pos+2)
    return "".join(check.GLYPHS.get(x, f"[{x:04X}]") for x in vals)


def clusters(data):
    """Return (start, end, text) for each consecutive text-support span."""
    all_op3 = sorted(p for p, ruby, jp in check.runs(data))
    done = set()
    result = []
    for pos in all_op3:
        if pos in done:
            continue
        p = pos
        recs = []
        while p+1 < len(data):
            n, op = data[p], data[p+1]
            if op not in ALLOWED or p+2+2*n > len(data):
                break
            recs.append((p, n, op))
            p += 2+2*n
        if not recs:
            continue
        if recs[-1][2] == 6 and recs[-1][1] == 0:
            end = recs[-1][0]
            recs = recs[:-1]
        else:
            end = p
        if not recs:
            continue
        text = ""
        for rp, rn, rop in recs:
            if rop == 3:
                text += decode(data, rp, rn)
                for q in all_op3:
                    if q == rp:
                        done.add(q)
            elif rop == 6:
                text += "|"
            elif rop == 5:
                text += "{w%s}" % data[rp+2]
            elif rop == 7:
                text += "{s%s}" % data[rp+2]
            elif rop == 96:
                text += "{r"
            elif rop == 97:
                text += "}"
        result.append((pos, end, text))
    return result


if __name__ == "__main__":
    rom = ndspy.rom.NintendoDSRom((ROOT/"rom/goemon.nds").read_bytes())
    names = {rom.filenames.filenameOf(i): i for i in range(len(rom.files))
             if rom.filenames.filenameOf(i)}
    wanted = sys.argv[1:] or sorted(n for n in names if n.startswith("ss_demo_"))
    for name in wanted:
        data = rom.files[names[name]]
        print(f"### {name}")
        for start, end, text in clusters(data):
            print(f"{start:04X}\t{end:04X}\t{end-start}\t{text}")
