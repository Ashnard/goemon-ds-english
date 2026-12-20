"""QA only: a scratch ROM whose New Game opening jumps straight to a scene.

    python -X utf8 tools/scene_warp.py SCENE OUT.nds [SOURCE.nds]

SCENE is the hex argument of the script opcode 0xda: d = pottery minigame,
11 = chapter-end recap and save. SCENE clear = the chapter-clear banner
(object 0x158, as the last script of each chapter spawns it; chapter byte 0x0210f216).
Play it with tools/routes/scene-warp.txt.
"""
import struct
import sys

import ndspy.rom
from check_rom import ROOT

SCRIPT, OFFSET, SPAN = "ss_demo_a1_n1.dat", 0x17e, 0x3a


def main(scene, out, source=ROOT / "build/goemon-court.nds"):
    image = bytearray(open(source, "rb").read())
    index = ndspy.rom.NintendoDSRom(bytes(image)).filenames.idOf(SCRIPT)
    fat, = struct.unpack_from("<I", image, 0x48)
    base, = struct.unpack_from("<I", image, fat + 8 * index)
    if scene == "clear":
        code = bytes.fromhex("0647 0200 0000 5801 0200 0000 0000 01d9 1900 "
                             "064c 0200 0000 5801 0200 0000 0100 0104 b400 000f")
    else:
        code = bytes([1, 0xda, int(scene, 16), 0, 1, 4, 0xb4, 0, 0, 0x0f])
    image[base + OFFSET:base + OFFSET + SPAN] = code.ljust(SPAN, b"\0")
    open(out, "wb").write(image)


if __name__ == "__main__":
    main(*sys.argv[1:])
