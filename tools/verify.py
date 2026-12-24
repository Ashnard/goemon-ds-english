"""Independently read back glyph metrics, pixels, dialogue and unchanged data."""
from pathlib import Path
from collections import Counter
import struct
import interface
import lettering
import cardlayout
import credits
import hudart
import impact
import pottery
import storyart
import storybook
import sys
import ndspy.rom
from ndspy import _common
import check as script_check
from check_rom import ROOT, check
from lettering import CHARS, tile
from plates import plate_specs, plate_writes


def records(data, start, stop):
    while start < stop:
        count, op = data[start:start+2]
        yield start, op
        start += 2+count*2
    assert start == stop


def check_rows(original, built, base, rows, allowed):
    for start, end, expected in rows:
        p, stop = base+start, base+end
        allowed.append((p, stop))
        original_speeds = []
        for offset, op in records(original, p, stop):
            assert op in (3, 5, 6, 7, 96, 97), hex(offset-base)
            if op == 7:
                n = original[offset]
                assert n == 1
                original_speeds.append(struct.unpack_from("<H", original, offset+2)[0])
        speeds = []
        text = ""
        while p < stop:
            n, op = built[p:p+2]
            p += 2
            args = struct.unpack_from(f"<{n}H", built, p)
            p += 2*n
            if op == 3:
                assert n and min(args) >= 1500
                text += "".join(CHARS[k-1500] for k in args)
            elif op == 6 and not n:
                text += "|"
            elif op == 7:
                assert n == 1
                speeds.append(args[0])
            else:
                assert (op, args) == (5, (1,))
        assert p == stop and text == expected and speeds == original_speeds


def check_palettes(original, built, bounds, rom_obj):
    """No edit may touch the colours stored beside the graphics."""
    rows = (ROOT / "tools/palettes.tsv").read_text(encoding="utf8").splitlines()[1:]
    for row in rows:
        name, offset = row.split("\t")
        at = bounds(original, rom_obj.filenames.idOf(name))[0] + int(offset, 16)
        assert built[at:at+32] == original[at:at+32], f"palette overwritten: {name} {offset}"
    return len(rows)


def check_storybook(original, built, base, end, allowed):
    """Every English word in order, every other command untouched, same size."""
    old, new = original[base:end], built[base:end]
    allowed.append((base, end))
    setup = {off: (133 if op == 136 else op, value)
             for off, (op, was, value) in storybook.SETUP.items()}
    rows = storybook.table()
    outside = 0

    def read(data, start, stop):
        words, rest, p = "", [], start
        for p, op, args in storybook.commands(data, start, stop):
            if op == 3:
                words += "".join(CHARS[k-1500] if k >= 1500 else "" for k in args)
            elif op == 6 or op == 98:
                words += " "
            if op not in (3, 5, 6, 7, 96, 97):
                rest.append((op, args))
        while rest and rest[-1] == (0, ()):
            rest.pop()
        return words.split(), rest

    for name, (start, stop) in sorted(storybook.sequences(old).items(), key=lambda x: x[1]):
        assert old[outside:start] == new[outside:start]
        outside = stop
        texts = [text for a, (b, text) in sorted(rows.items()) if start <= a < stop]
        if not texts:
            for (p, op, args), (q, op2, args2) in zip(storybook.commands(old, start, stop),
                                                      storybook.commands(new, start, stop)):
                assert p == q and (op2, args2) == setup.pop(p, (op, args)), hex(p)
            continue
        assert storybook.waits(new[start:stop]), name
        english, commands = read(new, start, stop)
        assert english == " ".join(texts).replace("|", " ").split(), name
        assert commands == read(old, start, stop)[1], name
    assert not setup and old[outside:] == new[outside:]
    return len(rows), [(a, b) for a, (b, text) in rows.items()]


def menu_chunks(data, start, stop, english):
    p = start
    out = []
    while p < stop:
        n, op = data[p], data[p+1]
        assert p+2+2*n <= stop, hex(p)
        chunk = bytes(data[p:p+2+2*n])
        if op == 3 and english:
            args = struct.unpack_from(f"<{n}H", data, p+2)
            assert n and min(args) >= 1500
            out.append((op, "".join(CHARS[k-1500] for k in args)))
        else:
            out.append((op, chunk))
        p += 2+2*n
    assert p == stop
    return out


def check_menus(original, built, base, items, allowed):
    for start, end, labels in items:
        p, stop = base+start, base+end
        allowed.append((p, stop))
        orig = menu_chunks(original, p, stop, False)
        new = menu_chunks(built, p, stop, True)
        assert len(orig) == len(new) and [t for op, t in new if op == 3] == labels
        for (oop, oval), (bop, bval) in zip(orig, new):
            assert oop == bop
            if oop != 3:
                assert oval == bval


def check_impact(original, built, fat, start, allowed):
    """The battle files follow the font, unpack to the edited contents, and
    differ from the original only in blocks that hold text."""
    old = ndspy.rom.NintendoDSRom(original).files
    end = start
    for index, expected in impact.files(old).items():
        entry = fat+8*index
        at, stop = struct.unpack_from("<II", built, entry)
        assert at == end+511 & ~511 and stop <= len(built), index
        assert all(b == 255 for b in built[end:at])
        end = stop
        raw = built[at:stop]
        data, size = impact.unlz(raw)
        assert data == expected and size == len(raw), index
        assert len(data) <= struct.unpack_from("<I", old[index])[0] >> 8, index
        allowed.append((entry, entry+8))
        before = old[index]
        before = impact.unlz(before)[0] if before[0] == 0x10 else impact.unhuff(before)
        # Same load records: only the place and packed size of a block may change.
        moved = 0
        for p in range(0, len(before)-15, 4):
            kind, source, target, count = struct.unpack_from("<4I", before, p)
            if kind != 0x20 or not 0x80000000 <= source < 0x80000000+len(before) or target >> 24 != 6:
                continue
            kind, place, target2, count2 = struct.unpack_from("<4I", data, p)
            assert (kind, target2, bool(count2)) == (0x20, target, bool(count)), (index, hex(p))
            block, size = impact.unlz(data, place & 0x7fffffff)
            was, _ = impact.unlz(before, source & 0x7fffffff)
            assert not count2 or count2 == size, (index, hex(p))
            assert len(block) == len(was) or index == impact.MAIL, (index, hex(p))
            moved += 1
        assert moved, index
    return end


def verify(path):
    check()
    original = (ROOT/"rom/goemon.nds").read_bytes()
    built = path.read_bytes()
    assert len(original) == len(built)
    fat = struct.unpack_from("<I", original, 0x48)[0]
    def bounds(data, index):
        return struct.unpack_from("<II", data, fat+index*8)
    assert struct.unpack_from("<H", built, 0x15e)[0] == _common.crc16(built[:0x15e])
    fs, fe = bounds(built, 1629)
    ms, me = bounds(built, 1630)
    allowed = []
    used = check_impact(original, built, fat, fe, allowed)
    assert ms == used+511 & ~511 and all(b == 255 for b in built[used:ms])
    used = me
    assert struct.unpack_from("<I", built, 0x80)[0] == used
    assert struct.unpack_from("<I", built, ms+4)[0] == 1500+len(CHARS)
    assert me-ms == 220+6*(1500+len(CHARS))
    oldfs, oldfe = bounds(original, 1629)
    oldms, oldme = bounds(original, 1630)
    assert original[oldfs:oldfe-4] == built[fs:fs+oldfe-oldfs-4]
    assert original[oldms+8:oldms+216] == built[ms+8:ms+216]
    ruby, ruby_end = bounds(original, 1360)
    for before, after, count in ((oldms+216, ms+216, 1500), (ruby+216, ruby+216, 94)):
        for at in range(0, 6*count, 6):
            pos, w, h = struct.unpack_from("<HHH", original, before+at)
            assert struct.unpack_from("<HHH", built, after+at) == (pos, w | w << 8, h)
    letters = [ch for ch in CHARS if ch not in lettering.BLANKS]
    assert len(set(tile(ch) for ch in letters)) == len(letters)
    for i, ch in enumerate(CHARS, 1500):
        pos, w, h = struct.unpack_from("<HHH", built, ms+216+i*6)
        at = fs+32+pos*32
        ink = tile(ch)
        assert (w, h) == (len(ink)//8 | lettering.width(ch) << 8, 16) and at+len(ink) <= fe
        assert built[at:at+len(ink)] == ink
    allowed += [(0x80, 0x84), (fe, used), (0x15e, 0x160), (fat+8*1629, fat+8*1631),
               (fs, fe), (ruby+216, ruby+216+6*94)]
    base, _ = bounds(original, 1458)
    portraits, _ = bounds(original, 985)
    rom_obj = ndspy.rom.NintendoDSRom(original)
    files = rom_obj.files
    ui = interface.writes(files)
    cards = storyart.writes(files)
    credit_pages = credits.writes(rom_obj)
    assert ui.keys().isdisjoint(cards)
    assert ui.keys().isdisjoint(credit_pages)
    assert cards.keys().isdisjoint(credit_pages)
    ui.update(cards)
    for (index, offset), data in ui.items():
        at = bounds(original,index)[0]+offset
        assert built[at:at+len(data)] == data
        allowed.append((at,at+len(data)))
    for (index, offset), data in credit_pages.items():
        at = bounds(original,index)[0]+offset
        assert built[at:at+len(data)] == data
        allowed.append((at,at+len(data)))
    pottery_art = pottery.writes(files)
    hud = hudart.writes(files)
    for (index, offset), data in (pottery_art | hud).items():
        at = bounds(original,index)[0]+offset
        assert built[at:at+len(data)] == data
        allowed.append((at,at+len(data)))
    print(check_palettes(original, built, bounds, rom_obj), "palettes unchanged")
    arm9, = struct.unpack_from("<I", original, 0x20)
    card_writes = ({} if "chapters" in interface.overridden_sections()
                   else cardlayout.writes(files[975]))
    arm9_overrides = (hudart.arm9_writes(rom_obj.arm9) | interface.manual_arm9_writes()
                      | lettering.arm9_writes(rom_obj.arm9))
    for offset, data in (card_writes | arm9_overrides).items():
        at = arm9+offset
        assert built[at:at+len(data)] == data
        allowed.append((at,at+len(data)))
    print(f"{len(ui)} interface ranges, {len(credit_pages)} credit-page ranges and "
          f"{len(card_writes) + len(arm9_overrides)} ARM9 layout ranges, "
          f"{len(pottery_art)} pottery ranges and {len(hud)} HUD ranges verified")
    specs = list(plate_specs())
    # The other three OAM labels are already question marks.
    assert Counter(row[1] for row in specs) == {16:11,32:25,40:1,48:49,64:41,72:3}
    assert len({tuple(row[3]) for row in specs}) == len(specs)
    for offset, part in plate_writes().items():
        at = portraits+offset
        assert built[at:at+len(part)] == part
        if (at,at+len(part)) not in allowed:
            allowed.append((at, at+len(part)))
    untranslated = set()
    for lo, hi in [(0x13c, 0x12b6), (0x12b8, 0x28bc)]:
        untranslated.update(p for p, op in records(original, base+lo, base+hi) if op == 3)
    court = []
    for row in (ROOT/"translation/court.tsv").read_text(encoding="utf8").splitlines()[1:]:
        a, b, expected = row.split("\t")
        court.append((int(a, 16), int(b, 16), expected))
        start, end = base+int(a, 16), base+int(b, 16)
        for offset, op in records(original, start, end):
            if op == 3:
                untranslated.remove(offset)
    check_rows(original, built, base, court, allowed)
    assert not untranslated, [hex(p-base) for p in untranslated]

    rom = ndspy.rom.NintendoDSRom(original)
    covered = {}
    extra = ROOT/"translation/dialogue.tsv"
    extra_count = 0
    if extra.exists():
        by_file = {}
        for row in extra.read_text(encoding="utf8").splitlines()[1:]:
            name, a, b, expected = row.split("\t")
            by_file.setdefault(name, []).append((int(a, 16), int(b, 16), expected))
        for name, rows in by_file.items():
            file_base = bounds(original, rom.filenames.idOf(name))[0]
            check_rows(original, built, file_base, rows, allowed)
            extra_count += len(rows)
            covered.setdefault(name, []).extend((a, b) for a, b, expected in rows)

    menus = ROOT/"translation/menus.tsv"
    menu_count = 0
    if menus.exists():
        by_file = {}
        for row in menus.read_text(encoding="utf8").splitlines()[1:]:
            name, a, b, labels = row.split("\t")
            by_file.setdefault(name, []).append((int(a, 16), int(b, 16), labels.split("|")))
        for name, items in by_file.items():
            file_base = bounds(original, rom.filenames.idOf(name))[0]
            check_menus(original, built, file_base, items, allowed)
            menu_count += len(items)
            covered.setdefault(name, []).extend((a, b) for a, b, labels in items)

    book_base, book_end = bounds(original, rom.filenames.idOf(storybook.BOOK))
    book_count, covered[storybook.BOOK] = check_storybook(original, built, book_base, book_end, allowed)

    # Every text run found in a translated script must belong to a translated page/menu.
    for name, ranges in covered.items():
        file_base, file_end = bounds(original, rom.filenames.idOf(name))
        for pos, ruby, jp in script_check.runs(original[file_base:file_end]):
            # Sound test character inventory, indexed by position (includes digits).
            if name=="ss_create_font.dat" and pos==0xb3c:
                assert jp.endswith("0123456789")
                continue
            assert any(a <= pos < b for a, b in ranges), (name, hex(pos), jp)

    cursor = 0
    for a, b in sorted(allowed):
        assert cursor <= a and original[cursor:a] == built[cursor:a]
        cursor = b
    assert original[cursor:] == built[cursor:]
    print(f"{len(court)+extra_count+book_count} pages, {menu_count} menus, {len(specs)} plates and {len(CHARS)} glyphs verified. No unexpected writes.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if sys.argv[1:] else ROOT/"build/goemon-court.nds")
