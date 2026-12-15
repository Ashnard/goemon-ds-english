"""QA only. Dispatch the later hearing in place of the first on a scratch ROM."""
from check_rom import ROOT
import struct

image=bytearray((ROOT/"build/goemon-court.nds").read_bytes())
fat=struct.unpack_from("<I",image,0x48)[0]
base=struct.unpack_from("<I",image,fat+8*1458)[0]
assert struct.unpack_from("<II",image,base+0xa8)==(0x800012b8,0xb02)
assert struct.unpack_from("<II",image,base+0x94)==(0x8000013c,0x8bd)
image[base+0xa8:base+0xb0]=image[base+0x94:base+0x9c]
(ROOT/"work/revisit.nds").write_bytes(image)
