"""QA only. Replay translated spans in the first hearing's dialogue window."""
import struct
import sys
import ndspy.rom
from check_rom import ROOT
from frames import read


def main():
    rows = [line.split("\t") for line in
            (ROOT/"translation/dialogue.tsv").read_text(encoding="utf8").splitlines()[1:]]
    targets = [("ss_demo_"+name+".dat", offset) for name, offset in (
        ("a1_n9","03D0"), ("a2_n1","085A"), ("a3_n11","31A2"),
        ("a4_n11","0A20"), ("a5_n6","07BC"), ("a6_n1","1D4C"),
        ("a7_n8","0AD0"), ("a8_n4","03A4"), ("ending","32B0"),
        ("goe12","451A"))]
    if "side" in sys.argv:
        targets = [
            ("ss_npc_town4_n1.dat","1078"), ("ss_npc_town5_n3.dat","0E28"),
            ("ss_npc_town6_n2.dat","110A"), ("ss_npc_town7_n5.dat","1706"),
            ("ss_dojo.dat","051E"), ("ss_npc_extra.dat","0AD0"),
            ("ss_purazuma.dat","18A8")]
    lookup = {(name,a):(b,t) for name,a,b,t in rows}
    tag = "story-side" if "side" in sys.argv else "story-sample"
    if "--check" in sys.argv:
        found = {}
        for path in sorted((ROOT/"work/qa"/tag).glob("f??????.png")):
            for text in read(path):
                found[text] = path.name
        missing = 0
        for key in targets:
            text = lookup[key][1].rstrip()
            print(*key, found.get(text, "MISSING"), text)
            missing += text not in found
        raise SystemExit(int(bool(missing)))
    image = bytearray((ROOT/"build/goemon-court.nds").read_bytes())
    rom = ndspy.rom.NintendoDSRom(image)
    show = bytearray()
    expected = []
    for name,a in targets:
        b,t = lookup[name,a]
        expected.append((name,a,t))
        show += struct.pack("<BBHHH",3,167,3,0,0)+bytes.fromhex("00a901070700")
        show += rom.getFileByName(name)[int(a,16):int(b,16)]
        show += bytes.fromhex("000600aa000d000a00ad")
    show += bytes.fromhex("000f")
    fat, = struct.unpack_from("<I",image,72)
    base,end = struct.unpack_from("<II",image,fat+8*1458)
    pos = base+0x16b4
    assert image[pos:pos+2]==bytes.fromhex("03a7") and pos+len(show)<=min(end,base+0x28bc)
    image[pos:pos+len(show)] = show
    (ROOT/"work").mkdir(exist_ok=True)
    (ROOT/"work"/(tag+".nds")).write_bytes(image)
    (ROOT/"work"/(tag+".tsv")).write_text("".join("\t".join(row)+"\n" for row in expected),encoding="utf8")


if __name__=="__main__":
    main()
