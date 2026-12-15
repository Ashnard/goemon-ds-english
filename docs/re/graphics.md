# Court graphics

The game stores the nameplates as 4bpp OBJ tiles in env_sub_chara.dat, file 985. Index 0 is transparent, 1 black, 15 white. Multi-sprite labels usually store the right sprite first. Mr. Goemon uses the opposite order (OAM at 0x17B10). The portraits and expression data stay intact.

The original 12 entries below are in `tools/plates.py`. The other 118 are in `translation/plates.tsv` with hexadecimal offset and byte count for each piece, ordered from right to left on screen. Some pieces are only eight pixels wide. The six Hyottoko brothers share one piece. The builder checks that all writes to a shared piece agree. Three further labels are question marks.

Run `python tools/plate_sheet.py` to render the original and built ROMs side by side. This checks the tile pixels using the configured order. Actual sprite order needs confirmation in-game.

| Speaker | Offset | Width |
|---|---|---|
| Goemon | 0x23C8 | 48 |
| Ebisumaru | 0x73D0 | 48 |
| Suzu | 0x14984 | 16 |
| Kin'emon | 0x76E50 | 64 |
| Officer | 0xB698C | 48 |
| Yae | 0xA760, 0xCB518 | 32 |
| Tokutaro | 0x11004 | 48 |
| Omitsu | 0x129DC | 48 |
| Omitsu's Father | 0x14518 | 64 |
| Horohoro Monk | 0x1705C | 64 |
| Mr. Goemon | 0x17FF0 | 64 |

The nameplates are shared across scenes. Suzu has a single 16-pixel sprite, so her mixed-case lettering is condensed into it (4px S, 3px lowercase u/z with lowercase x-height) rather than using the 5px glyphs of the wider labels. Longer English labels use tight 5px spacing when it fits, otherwise the same condensed mixed-case face with x-height; `tools/plates.py` picks the layout automatically. Pointing a wider sprite into an extended file caused the name to disappear in DeSmuME; the changed labels stay within their original sprite widths and offsets.

For manual pixel editing, `tools/nameplates.py export` defaults to `rom/goemon.nds` and writes the 102 unique original nameplate images (covering all 130 speaker layouts) to `nameplates/` as 72x16 PNGs (the maximum plate width and height), named after the speaker. Pass `--rom build/goemon-court.nds` to export the translated graphics instead. Identical repeated nameplates share one PNG, so one edit updates every copy; same-name labels with different artwork or size get a parenthesized number such as `Sasuke (2).png`. `nameplates/manifest.tsv` lists each file's name, width, pieces and all offset groups that use it. The plate is anchored top-left in the transparent canvas. After editing the PNGs, `tools/nameplates.py import` writes the pieces into `translation/plate_overrides.json` and patches the built ROM; `tools/build.py` and `tools/verify.py` merge the overrides over the generated plates.

The vertical location marker comes from env_sub_ko04f.dat, file 1007. The original 所 tiles at 0x3730 are reused by other locations. Keep those tiles intact and point the bottom court sprite at the two former reading tiles at 0x3530 instead. The upper cells use 0x3930 and 0x3B30. The text scroll obscures the bottom of the location marker, so all five letters fit in the upper two cells.

## Interface and title graphics

`tools/interface.py` and `tools/stations.py` edit the game's existing 4bpp tiles and tile maps in place, without relocating data. Covered screens include the title logo and subtitle (`translation/title.txt`), title menu plaques, file-select labels and slots, sound options, pause menu, controls/help guides, equipment labels, location signs, file-screen route maps, boss cards and the minigames guide. The translation tables are `translation/interface.tsv` (hex tile layouts), `controls.tsv`, `guides.tsv`, `bosses.tsv`, `locations.tsv`, `stations.tsv` and `gear.tsv`. `tools/verify.py` reads back all 3,749 written tile ranges. The chapter cards, storybook, architectural signs and officer's handheld prop remain separate graphics and stay in Japanese in this patch.

For manual pixel editing of these assets, `tools/textgraphics.py export` writes the original graphics to `graphics/` in sections (`interface`, `controls`, `guides`, `stations`, `gear`, `bosses`, `locations`, `title`) as indexed PNGs with section-maximum canvases, plain-text names and deduplication. `graphics/manifest.tsv` maps each file to all its occurrences. After editing, `tools/textgraphics.py import` writes the re-encoded tiles/maps into `translation/graphic_overrides.json` and rebuilds the ROM; `tools/interface.py` skips overridden sections and applies the manual writes. Five linear guide screens are exported; the hero-select guide screen in `env_cs.dat` is not decoded by this exporter.
