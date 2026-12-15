"""Read-only A5EJ survey. Candidate runs are not necessarily dialogue."""
import struct
import ndspy.rom
import check_rom
import ndsrom

ROWS = [
    "0123456789、。？！あい", "うえおかきくけこさしすせそたちつ",
    "てとなにぬねのはひふへほまみむめ", "もやゆよらりるれろわをんがぎぐげ",
    "ござじずぜぞだぢづでどばびぶべぼ", "ぱぴぷぺぽぁぃぅぇぉっゃゅょーゴ",
    "エモンオイラ達捕何ビス丸助ヤ死思", "早出役人追行待ワテ無実指名手配一",
    "体？盗犯予告言御用件少調探武器話", "家入Ｌボタ押左右キ切替使Ｙ逃今？",
    "杯？・寺？？真？目合ツ許船？場持", "怪天狗面クセノホニィヒド誰修頂鈴",
    "申ウサ知日宝来証明和尚様遊グ隠仕", "方大奪ェッ　守マ町住正義味レソ物",
    "殿？狙教通路悪霊ケ怖族封印解気シ", "五衛門仲間語メ頭カガミ高売臭違者",
    "茶戻湯屋根上良旅女度色？醤油金？", "惚乗徳太郎坊店見下所泣子黙桜満開",
    "花飯Ｘアョ梯壁十字←→投？続攻撃", "バブＲムチジＡＢャ敵障害理帰リフ",
]
assert all(len(row)==16 for row in ROWS)
GLYPHS = {i:c for i,c in enumerate("".join(ROWS)) if c!="？" or i==12}
GLYPHS.update({0x1c0:"業",0x19c:"事",0x1c3:"似",0x2c4:"顔",
               0x1ac:"党",0x1c4:"信",0x2f6:"慌",
               # Chapter 1 story glyphs mapped from the original 16x16 font
               0x081:"奉",0x0a1:"晴",0x0a4:"聞",0x0a5:"伏",0x0a7:"案",0x0ad:"着",
               0x0e1:"賊",0x146:"買",0x148:"両",0x14a:"足",0x14e:"ト",0x156:"前",
               0x15d:"他",0x15e:"変",0x162:"道",0x172:"払",0x173:"ブ",0x17c:"値",
               0x182:"長",0x195:"動",0x1a4:"中",0x1a6:"張",0x1b3:"落",0x1b5:"遠",
               0x1b7:"～",0x1b8:"倒",0x1b9:"ヘ",0x1ba:"コ",0x1bb:"情",0x1bc:"説",
               0x1bd:"納",0x1be:"得",0x1ce:"ロ",0x1cf:"荷",0x1d0:"京",0x1d1:"先",
               0x1d2:"生",0x1d4:"紙",0x1d5:"書",0x1d6:"弟",0x1d7:"才",0x1d8:"画",
               0x1d9:"呼",0x1db:"途",0x1dc:"会",0x1de:"急",0x1eb:"初",0x1f0:"価",
               0x1f3:"意",0x1f4:"必",0x1f5:"要",0x213:"頼",0x215:"付",0x21b:"直",
               0x226:"腹",0x227:"置",0x22a:"困",0x245:"頑",0x246:"丈",0x24d:"発",
               0x253:"岩",0x263:"夫",0x270:"私",0x28a:"昔",0x2ae:"欲",0x2b3:"古",
               0x2c5:"化",0x2da:"小",0x2dd:"渡",0x2f5:"治",0x301:"婆",0x302:"妖",
               0x31b:"定",0x321:"「",0x322:"」",0x33d:"久",0x36f:"射",0x3c8:"状",
               0x3c9:"況",0x3dc:"宜",0x3f2:"札",0x3f3:"退",0x3fd:"有",0x40a:"M",
               0x40b:"r",0x40e:"判",0x42a:"揺",0x42c:"離",0x42d:"装",0x46b:"溜",
               0x4c8:"駄",0x50e:"特",0x532:"遣",0x56a:"詳"})

def runs(data):
    for pos in range(0, len(data)-3, 2):
        count = data[pos]
        end = pos + 2 + 2*count
        if data[pos+1] != 3 or not 1 <= count <= 64 or end > len(data):
            continue
        ids = struct.unpack_from(f"<{count}H", data, pos+2)
        if max(ids) >= 1500:
            continue
        assert struct.pack(f"<BB{count}H", count, 3, *ids) == data[pos:end]
        ruby = data[pos-4:pos-2] == b"\x01\x60" and data[end:end+2] == b"\x00\x61"
        yield pos, ruby, "".join(GLYPHS.get(i,f"[{i:04X}]") for i in ids)

if __name__ == "__main__":
    check_rom.check()
    root = check_rom.ROOT
    orig = (root/"rom/goemon.nds").read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    if ndsrom.save(rom, orig) != orig:
        raise ValueError("ROM rebuild mismatch")
    rows = []
    sample = {}
    for i, data in enumerate(rom.files):
        name = rom.filenames.filenameOf(i) or ""
        if name.startswith("ss_"):
            for pos,ruby,jp in runs(data):
                kind = "reading" if ruby else "candidate"
                rows.append(f"{name}\t{pos:04X}\t{kind}\t{jp}\n")
                if name=="ss_demo_a1_n0.dat" and not ruby:
                    sample[pos] = jp
    lines = (root/"translation/a1_n0.tsv").read_text(encoding="utf8").splitlines()[1:]
    for line in lines:
        start,stop,jp,en = line.split("\t")
        original = "".join(t for p,t in sample.items() if int(start,16)<=p<int(stop,16))
        if original!=jp or not en.strip():
            raise ValueError((start,original,jp))
    (root/"work").mkdir(exist_ok=True)
    (root/"work/candidates.tsv").write_text("file\toffset\tkind\tjp\n"+"".join(rows), encoding="utf8")
    print(f"ROM identical. {len(rows)} candidate runs. {len(lines)} draft entries checked.")
