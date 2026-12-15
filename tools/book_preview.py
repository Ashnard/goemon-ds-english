"""QA only. Run one of the eight actual storybook sequences on New Game."""
import argparse
import struct
from check_rom import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapter", type=int, choices=range(1, 9))
    chapter = parser.parse_args().chapter
    image = bytearray((ROOT/"build/goemon-court.nds").read_bytes())
    fat, = struct.unpack_from("<I", image, 72)
    base, end = struct.unpack_from("<II", image, fat + 8*1624)
    entries = {}
    for off in range(base+0x90, base+0x16c, 20):
        name, code, count = struct.unpack_from("<III", image, off)
        start = base + name - 0x80000000
        assert base <= start < end and base <= base+code-0x80000000 < end
        entries[image[start:image.index(0,start,end)].decode("ascii")] = off+4
    src = entries[f"area{chapter-1}_demo" if chapter>1 else "openning_demo"]
    dst = entries["openning_demo"]
    image[dst:dst+8] = image[src:src+8]
    (ROOT/"work").mkdir(exist_ok=True)
    (ROOT/f"work/book{chapter}.nds").write_bytes(image)


if __name__ == "__main__":
    main()
