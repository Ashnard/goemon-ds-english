"""Write the script of a chapter as a readable page: who speaks, Japanese, translation.

    python -X utf8 tools/readscript.py CHAPTER...    # work/guion-capitulo-N.md

CHAPTER is 1 to 8, or the name of another scene: ending, goe12, or town1 to town7
for the townspeople (work/guion-NAME.md). Any other file goes by its name without
ss_ and .dat, such as purazuma or dojo.
"""
import re
import sys

import ndspy.rom

import worklist
from check_rom import ROOT


def main(chapters):
    rom = ndspy.rom.NintendoDSRom((ROOT / "rom/goemon.nds").read_bytes())
    table = (ROOT / "translation/dialogue.tsv").read_text(encoding="utf8").splitlines()[1:]
    names = list(dict.fromkeys(row.split("\t")[0] for row in table))
    for chapter in chapters:
        found = [n for n in names if re.fullmatch(rf"ss_(demo_(a{chapter}_n\d+|{chapter})|npc_{chapter}_(n\d+|in)|{chapter})\.dat", n)]
        found.sort(key=lambda n: int((re.search(r"_n(\d+)", n) or [0, 0])[1]))
        title = f"capitulo-{chapter}" if chapter.isdigit() else chapter
        out = [f"# {title.capitalize().replace('-', ' ').replace('Capitulo', 'Capítulo')}", "", "〇 is a character that has not been identified. "
               "Scenes are in file order, which is not always the order of play."]
        for name in (["court"] if chapter == "1" else []) + found:
            out += ["", f"## {name}", "", "| | Quién | Japonés | Español |", "| --- | --- | --- | --- |"]
            for start, _, _, _, who, japanese, text in worklist.script(rom, name):
                japanese = re.sub(r"\[....\]", "〇", japanese).replace("|", "").replace("\u3000", " ").strip()
                speaker = "—" if who is None else worklist.NAMES.get(who, f"#{who}")
                out.append(f"| {start:04X} | {speaker} | {japanese} | {text.replace('|', ' ').strip()} |")
        path = ROOT / f"work/guion-{title}.md"
        path.write_text("\n".join(out) + "\n", encoding="utf8", newline="\n")
        print(path, len(out))


if __name__ == "__main__":
    main(sys.argv[1:] or sys.exit(__doc__))
