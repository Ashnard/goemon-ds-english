"""Build the A5EJ translation without overwriting any original glyph."""
import struct
import interface
import cardlayout
import credits
import hudart
import impact
import pottery
import storyart
import storybook
import ndspy.rom
from ndspy import _common
from check_rom import ROOT, check
import lettering
from lettering import CHARS, tile
from plates import plate_writes


def page(lines, size, speed=b""):
    assert not lettering.page_problem(lines), lettering.page_problem(lines)
    # Keep the run count low. Reuse short pauses for spare words.
    extra = (size-len(speed))//2 - sum(map(len,lines)) - 2*len(lines)+1 + lines.count("")
    assert extra >= 0, (lines, extra)
    waits, extra = divmod(extra, 2)
    result = bytearray()
    for no, line in enumerate(lines):
        if no:
            result.extend(b"\x00\x06")
        while line:
            n = 1 if extra else len(line)
            if extra and len(line) > 1:
                extra -= 1
            result.extend((n, 3))
            for ch in line[:n]:
                result.extend(struct.pack("<H", 1500+CHARS.index(ch)))
            line = line[n:]
    result.extend(speed)
    result.extend(b"\x01\x05\x01\x00"*waits)
    assert len(result) == size
    return result


def page_speed(data, start, end):
    """Keep a text-speed command that sat inside the original page."""
    speeds = []
    p = start
    while p < end:
        n, op = data[p], data[p+1]
        args = data[p+2:p+2+2*n]
        assert p+2+2*n <= end, hex(p)
        if op == 7:
            assert n == 1
            speeds.append(bytes(data[p:p+2])+args)
        p += 2+2*n
    assert p == end, hex(start)
    return b"".join(speeds)


def apply_pages(rom, original, base, rows):
    last = 0
    for a, b, lines in rows:
        assert last <= a < b, (hex(a), hex(b))
        last = b
        speed = page_speed(original, base+a, base+b)
        rom[base+a:base+b] = page(lines.split("|"), b-a, speed)


def encode_text(text):
    assert text and all(ch in CHARS for ch in text), text
    return bytes([len(text), 3]) + b"".join(
        struct.pack("<H", 1500+CHARS.index(ch)) for ch in text)


def menu_bytes(data, start, end, labels):
    """Replace op3 choice records inside an existing menu block, keeping its bytes."""
    p = start
    chunks = []
    texts = 0
    while p < end:
        n, op = data[p], data[p+1]
        assert p+2+2*n <= end, hex(p)
        chunk = bytes(data[p:p+2+2*n])
        if op == 3:
            chunks.append(None)
            texts += 1
        else:
            chunks.append(chunk)
        p += 2+2*n
    assert p == end and texts == len(labels), (hex(start), texts, labels)
    it = iter(labels)
    out = bytearray()
    for chunk in chunks:
        out.extend(encode_text(next(it)) if chunk is None else chunk)
    assert len(out) == end-start, (hex(start), len(out), end-start, labels)
    return bytes(out)


def table(path):
    rows = []
    for row in path.read_text(encoding="utf8").splitlines()[1:]:
        assert len(row.split("\t")) == (3 if path.name == "court.tsv" else 4), row
        rows.append(row.split("\t"))
    return rows


def build():
    check()
    original = bytearray((ROOT/"rom/goemon.nds").read_bytes())
    rom = bytearray(original)
    fat, = struct.unpack_from("<I", rom, 0x48)
    def bounds(i):
        return struct.unpack_from("<II", rom, fat+8*i)
    start, end = bounds(1458)
    rows = [(int(a, 16), int(b, 16), lines)
            for a, b, lines in table(ROOT/"translation/court.tsv")]
    apply_pages(rom, original, start, rows)
    assert max(b for a, b, lines in rows) <= end-start

    rom_obj = ndspy.rom.NintendoDSRom(original)
    extra = ROOT/"translation/dialogue.tsv"
    if extra.exists():
        files = {row[0]: [] for row in table(extra)}
        for name, a, b, lines in table(extra):
            files[name].append((int(a, 16), int(b, 16), lines))
        for name, pages in files.items():
            index = rom_obj.filenames.idOf(name)
            fs, fe = bounds(index)
            for a, b, lines in pages:
                assert b <= fe-fs, (name, hex(a), hex(b))
            apply_pages(rom, original, fs, pages)

    menus = ROOT/"translation/menus.tsv"
    if menus.exists():
        by_file = {row[0]: [] for row in table(menus)}
        for name, a, b, labels in table(menus):
            by_file[name].append((int(a, 16), int(b, 16), labels.split("|")))
        for name, items in by_file.items():
            index = rom_obj.filenames.idOf(name)
            fs, fe = bounds(index)
            for a, b, labels in items:
                assert b <= fe-fs, (name, hex(a), hex(b))
                rom[fs+a:fs+b] = menu_bytes(original, fs+a, fs+b, labels)

    bs, be = bounds(rom_obj.filenames.idOf(storybook.BOOK))
    rom[bs:be] = storybook.build(original[bs:be])

    ui = interface.writes(rom_obj.files)
    cards = storyart.writes(rom_obj.files)
    credit_pages = credits.writes(rom_obj)
    pottery_art = pottery.writes(rom_obj.files)
    assert ui.keys().isdisjoint(cards)
    assert ui.keys().isdisjoint(credit_pages)
    assert cards.keys().isdisjoint(credit_pages)
    assert all(index == pottery.FILE for index, _ in pottery_art)
    assert all(index != pottery.FILE for index, _ in ui | cards | credit_pages)
    hud = hudart.writes(rom_obj.files)
    assert {index for index, _ in hud}.isdisjoint(
        {index for index, _ in ui | cards | credit_pages | pottery_art})
    for (index, offset), data in (ui | cards | credit_pages | pottery_art | hud).items():
        start, end = bounds(index)
        assert start <= start+offset <= end-len(data)
        rom[start+offset:start+offset+len(data)] = data
    arm9, = struct.unpack_from("<I", rom, 0x20)
    if "chapters" not in interface.overridden_sections():
        for offset, data in cardlayout.writes(rom_obj.files[975]).items():
            rom[arm9+offset:arm9+offset+len(data)] = data
    for offset, data in (hudart.arm9_writes(rom_obj.arm9) | interface.manual_arm9_writes()
                         | lettering.arm9_writes(rom_obj.arm9)).items():
        rom[arm9+offset:arm9+offset+len(data)] = data
    portraits, _ = bounds(985)
    for offset,part in plate_writes().items():
        pos = portraits+offset
        rom[pos:pos+len(part)] = part

    fs, fe = bounds(1629)
    ms, me = bounds(1630)
    meta = rom[ms:me-4]
    font = rom[fs:fe-4]
    assert len(meta) == 216+1500*6 and len(font) == 32+1484*128
    assert len(CHARS) == len(set(CHARS)) and not len(CHARS)%2
    lettering.both_widths(meta, 216, 1500)
    ruby, _ = bounds(1360)
    lettering.both_widths(rom, ruby+216, 94)
    for ch in CHARS:
        meta.extend(struct.pack("<HHH", (len(font)-32)//32, lettering.metrics(ch), 16))
        font.extend(tile(ch))
    struct.pack_into("<I", meta, 4, 1500+len(CHARS))
    meta.extend(bytes(4))
    font.extend(bytes(4))
    # The engine streams glyphs by FAT ID. Relocate the enlarged file to free space.
    used, = struct.unpack_from("<I", rom, 0x80)
    new = (used+511) & ~511
    stop = new+len(font)
    assert stop <= len(rom) and all(x == 255 for x in rom[used:stop])
    rom[new:stop] = font
    struct.pack_into("<II", rom, fat+8*1629, new, stop)
    # The battle files are packed again and follow the font.
    for index, data in impact.files(rom_obj.files).items():
        data = impact.lz(data)
        at, stop = stop+511 & ~511, (stop+511 & ~511)+len(data)
        assert stop <= len(rom) and all(x == 255 for x in rom[at:stop])
        rom[at:stop] = data
        struct.pack_into("<II", rom, fat+8*index, at, stop)
    # The letters' table has no room to grow where it was, so it goes last.
    ms, stop = stop+511 & ~511, (stop+511 & ~511)+len(meta)
    assert stop <= len(rom) and all(x == 255 for x in rom[ms:stop])
    rom[ms:stop] = meta
    struct.pack_into("<II", rom, fat+8*1630, ms, stop)
    struct.pack_into("<I", rom, 0x80, stop)
    struct.pack_into("<H", rom, 0x15e, _common.crc16(rom[:0x15e]))
    (ROOT/"build").mkdir(exist_ok=True)
    (ROOT/"build/goemon-court.nds").write_bytes(rom)
    print(len(CHARS), "new glyphs")


if __name__ == "__main__":
    build()
