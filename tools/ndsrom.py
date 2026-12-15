"""ndsrom.py ROM.nds   -- ndspy rebuild with no edits; exit 0 if byte-identical, else print the first diffs, exit 1.

In a build: `out = ndsrom.save(rom, orig)` instead of `rom.save()` (copy this file into tools/). ndspy's save is not
byte-exact against a retail dump; save() undoes it:
  - ndspy writes its RSA-signature offset into the zero gap at 0x1000;
  - it trims the image to the used size, a cart is 0xFF-padded to its full size;
  - it zero-pads the last file to 0x20 and rounds header 0x80 (used size) up, where a retail ROM with no
    signature (0xFF there) ends at the last file's unaligned end. Header 0x80 and its CRC must still follow an
    edit (trimmers cut at 0x80), so they are recomputed, not copied.
"""
import struct
import sys

import ndspy.rom
from ndspy import _common


def save(rom, orig):
	out = bytearray(rom.save())
	# A5EJ uses zero padding before the first named file. Restore only
	# verified alignment gaps when both layouts still match.
	if orig[12:16] == b"A5EJ":
		fat = struct.unpack_from("<I", orig, 0x48)[0]
		ends = [0xfaca4, 0xfafe0, 0x1e48d4, 0x1ecab1, 0x1eff58, 0x1f0840]
		ends.extend(struct.unpack_from("<I", orig, fat + i*8 + 4)[0] for i in range(15))
		for a in ends:
			b = (a + 511) & ~511
			if orig[a:b] == bytes(b-a) and out[a:b] == b"\xff" * (b-a):
				out[a:b] = orig[a:b]
	out[0x1000:0x1004] = orig[0x1000:0x1004]
	used = struct.unpack_from("<I", orig, 0x80)[0]
	if set(orig[used:used + 0x88]) <= {0xFF}:  # no signature: shortcut, a signed (download play) ROM keeps ndspy's layout
		fat, size = struct.unpack_from("<II", out, 0x48)
		end = max(struct.unpack_from("<%dI" % (size // 4), out, fat)[1::2], default=used)
		del out[end:]
		struct.pack_into("<I", out, 0x80, end)
		struct.pack_into("<H", out, 0x15E, _common.crc16(out[:0x15E]))
	return bytes(out + b"\xff" * (len(orig) - len(out)))


if __name__ == "__main__":
	if sys.argv[1:] in (["-h"], ["--help"]):
		sys.exit(print(__doc__))
	if len(sys.argv) != 2:
		sys.exit(__doc__)
	orig = open(sys.argv[1], "rb").read()
	new = save(ndspy.rom.NintendoDSRom(orig), orig)
	if new == orig:
		sys.exit(print("identical"))
	diffs = [c for c in range(0, max(len(new), len(orig)), 0x1000) if new[c:c + 0x1000] != orig[c:c + 0x1000]]
	print("sizes %#x %#x; %d differing 4 KiB blocks, first at %s" % (len(orig), len(new), len(diffs), ", ".join(hex(c) for c in diffs[:8])))
	sys.exit(1)
