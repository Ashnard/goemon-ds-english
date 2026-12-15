"""QA-only montage: show selected real script spans in the opening courtroom."""
import struct
from check_rom import ROOT

rom=bytearray((ROOT/"build/goemon-court.nds").read_bytes())
fat=struct.unpack_from("<I",rom,72)[0]
def at(index):
    return struct.unpack_from("<I",rom,fat+8*index)[0]

# Keep the original scroll setup, then use standard portrait and wait opcodes.
show=bytearray()
for speaker,index,a,b in [
    (3,1477,0x376,0x394),(24,1476,0x980,0x9ec),(59,1475,0x396,0x3c0),
    (60,1475,0xd9a,0xe42),(39,1470,0x418,0x434),(49,1470,0xcc,0xda),
    (9,1467,0x37c,0x424),(239,1461,0x6ee,0x73a),
    (60,1616,0x492,0x4ee),(3,1560,0xb8,0x136),
    (59,1475,0x4e6,0x510)]:
    show+=struct.pack("<BBHHH",3,167,speaker,0,0)+bytes.fromhex("00a901070700")
    show+=rom[at(index)+a:at(index)+b]+bytes.fromhex("000600aa")
    if a==0x4e6:
        show+=rom[at(index)+0x514:at(index)+0x53e]
    else:
        show+=bytes.fromhex("000d000a")
    show+=bytes.fromhex("00ad")
show+=bytes.fromhex("000f")
pos=at(1458)+0x16b4
assert rom[pos:pos+2]==bytes.fromhex("03a7") and len(show)<0x1200
rom[pos:pos+len(show)]=show
(ROOT/"work/preview-scene.nds").write_bytes(rom)
