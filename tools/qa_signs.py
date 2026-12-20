"""QA only: Beta-style test images for the sign redraw.

Splices the newly generated sign (and pottery) files into the current
build/goemon-court.nds, so every other byte stays as built:
  work/qa-signs/qa-signs.nds            all signs as in translation/*.tsv
  work/qa-signs/qa-court-<tag>.nds      the COURT board (opening trial) shows another name
"""
import struct
import ndspy.rom
import signs
import pottery
from check_rom import ROOT

TESTS = {"nihonbashi": "NIHON|BASHI", "goemon": "GOEMON'S|HOME", "yokkaichi": "YOKKAICHI",
         "ishiyakushi": "ISHI|YAKUSHI"}


def main():
    files = ndspy.rom.NintendoDSRom.fromFile(str(ROOT / "rom/goemon.nds")).files
    built = bytearray((ROOT / "build/goemon-court.nds").read_bytes())
    fat, = struct.unpack_from("<I", built, 0x48)

    def put(image, index, data):
        s, e = struct.unpack_from("<II", image, fat + 8 * index)
        assert e - s == len(data)
        image[s:e] = data

    def apply(writes, image):
        new = {}
        for (k, off), data in writes.items():
            new.setdefault(k, bytearray(files[k]))[off:off + len(data)] = data
        for k, data in new.items():
            put(image, k, data)

    out = ROOT / "work/qa-signs"
    out.mkdir(parents=True, exist_ok=True)
    image = bytearray(built)
    apply(signs.writes(files) | pottery.writes(files), image)
    (out / "qa-signs.nds").write_bytes(image)
    real = signs.names
    for tag, name in TESTS.items():
        signs.names = lambda path, name=name: [name if i == 3 and "locations" in path else n
                                               for i, n in enumerate(real(path))]
        test = bytearray(image)
        apply(signs.writes(files), test)
        signs.names = real
        (out / f"qa-court-{tag}.nds").write_bytes(test)
    print("wrote", out)


if __name__ == "__main__":
    main()
