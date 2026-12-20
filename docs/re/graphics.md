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

`tools/interface.py` and `tools/stations.py` edit the game's existing 4bpp tiles and tile maps in place, without relocating data. Covered screens include the title logo and subtitle (`translation/title.txt`), title menu plaques, file-select labels and slots, sound options, pause menu, controls/help guides, equipment labels, location signs, file-screen route maps, boss cards and the minigames guide. The translation tables are `translation/interface.tsv` (hex tile layouts), `controls.tsv`, `guides.tsv`, `bosses.tsv`, `locations.tsv`, `stations.tsv` and `gear.tsv`. `tools/fontrender.py` rasterizes the text with the pixel TTF fonts in `fonts/`: GrapeSoda for display headings/plaques/large labels (at clean fitted sizes), Comicoro as the fallback for larger constrained boxes, and 10 px Microserif for small labels and station route maps. Controls and guide screens include inner text padding, and map 4's FUTAGAWA panel is aligned to the 8 px tile column to stay within its 360-tile dictionary. `tools/verify.py` reads back all 3,850 written tile ranges, 24 credit-page ranges and the chapter-card layout ranges. The storybook and chapter cards use `tools/storyart.py`/`tools/cardlayout.py`; architectural signs and the officer's handheld prop remain separate untranslated graphics.

For manual pixel editing of these assets, `tools/textgraphics.py export` writes the original graphics to `graphics/` in sections (`interface`, `controls`, `guides`, `chapters`, `credits`, `stations`, `gear`, `bosses`, `locations`, `title`) as indexed PNGs with plain-text names and deduplication; `graphics/manifest.tsv` lists all 279 manifest rows (one per file) and every occurrence. After editing, `tools/textgraphics.py import` writes the re-encoded tiles/maps into `translation/graphic_overrides.json` and rebuilds the ROM; `tools/interface.py` skips overridden sections and applies the manual writes. All six guide screens are exported; the hero-select screen (`env_cs.dat`, guide 5) uses its permuted 4x4-block map order in both export and import. The `credits/` section holds the 25 unique 256x192 original end-credit page sheets (23 scrolling pages, the standalone final card and one shared blank page for pages 44/49/61/64), named after the translated first column with `Blank.png` and `THE END.png` for those special cases; edits are re-encoded within each descriptor's original block-map and tile capacities, so painting into previously empty screen blocks can be rejected when that page has no spare block.

## Chapter-card editable graphics

The `graphics/chapters/` section exports the original chapter-card art with translated text used in the filenames: eleven 64x64 top-label sprites (`CHAPTER`, `1`–`7`, `FINAL`, `CHAPTER (2)`, `Blank`), sixteen title-line banners (height 32; widths follow the original sprite layout, with English target room), and the 160x32 production-credits strip (`Script Madoka Yamauchi - Goemon Production Committee.png`). The title-line PNGs are composed from the row-table cells at the game's 25-pixel sprite stride and use transparent index 0; editing them replaces the card's line graphics. Import maps unchanged files back to the original shared cells; edited title lines are decomposed into 25-pixel sprite chunks (32 pixels for the last one) and allocated within the 64-cell budget, preserving any cells still used by unedited lines. Because the card storage holds only 64 unique 32x32 cells, an edit set that needs more than 64 unique cells (or changes a shared glyph while leaving another line unedited) is rejected with an error. Edited chapter cards are written through `graphic_overrides.json`, including ARM9 row-table and X-offset overrides when line allocation changes.

## Chapter cards

The real card title rows are ARM9 tables rather than sequential sprite cells: `env_eyecatch.dat` (file 975) holds 64 32x32 cell tiles, the ARM9 table at `0xdec5c` holds 16 rows x 9 cell-entry pointers, and `0xbcb34` holds the 16 per-line X offsets. `tools/cardlayout.py` writes those row pointers and offsets for the eight two-line English titles; `tools/storyart.py` writes the cell tiles and the eleven top-label sprites via `tools/cardlabels.py`. GrapeSoda is the chapter-card main font. The top labels are `1st Chapter`–`7th Chapter` and `Final Chapter`, with every character at double size (32 px) across the full 192 px three-window label line: unique ordinal prefix sprites occupy slots 0–7 (`1st`–`7th`, `Final`) in the left window, the shared `Chapter` suffix is split across slots 8 and 9 in the two right windows, and slot 10 is blank. `tools/cardlayout.py` points each row at its prefix slot and the two suffix-half slots, patches the ARM9 label-origin instruction at `0x6b58`, and patches the title-row x stride at `0x66fc` (`add r6,r6,#0x3c` to `#0x43`) for 32 px cells. The second-screen title lines use double-size GrapeSoda 32 px when the text width fits the per-line cell budget (`<=154px`), otherwise regular 16 px; the four widest lines (`TENGU CULT`, `HIDE AND SEEK`, `GREAT TENGU`, `GENERAL PERRY`) use 16 px, and the reallocated title cell counts total exactly 64 cells (1024 OBJ tiles). `tools/cardcredits.py` uses Comicoro 16 px for both production-credit lines. All eight cards were captured in the emulator using the QA chapter poke; see `docs/beta3.md`.

## End credits

`staffroll.dat` (file 1631) is loaded by overlay 9 for the scrolling credits scene. Overlay 9 holds 0x28-byte resource descriptors; the text pages are the entries whose first two words are both `0x653`. Each page descriptor stores tile, palette, map and auxiliary-table offsets. The map is 48 screen blocks of 4x4 tiles, indexed by 48 little-endian words at the auxiliary offset; each 16-word block entry uses palette bank 3 (`0x3000 | tileIndex`). The tile capacity is the u32 at the metadata offset in descriptor field 6 (`0x2000` or `0x4000` bytes). Pages 40–66 form slices of a horizontal panorama; the viewport travels left across the panorama at roughly 0.73 pixels per frame and the scroll ends on page 66 (`KONAMI CORPORATION`) before fading to black. Pages 44, 49, 61 and 64 are shared blank pages. The non-contiguous page-67 descriptor is a standalone end card (originally `完`), not observed in the scrolling sequence.

`tools/credits.py` redraws the 23 scrolling non-blank pages and the standalone page-67 card in place using the pixel TTF fonts from `tools/fontrender.py` (GrapeSoda, with Comicoro as fallback), rotated 90 degrees clockwise into vertical columns. All original Japanese column positions are reflowed within each page's existing block and tile capacities; the helper shares blank tiles and identical 32x32 blocks, keeps palette bank 3, and preserves the descriptor offsets and shared palette. The final stack includes `tools/credits.py` writes in `tools/build.py` and `tools/verify.py`.

## Pottery minigame (tubo2d.dat, file 1634)

`tubo2d.dat` has no header; the minigame code uses fixed offsets (ARM9 file-name table entry at `0xde56c`).

- **Four full screens** at `0x0`, `0x6680`, `0xcd00`, `0x13380`: 769 4bpp tile slots (`0x6020` bytes, slot 0 blank), then 768 u16 BG entries in 48 blocks of 4x4 tiles (`tile | 0x400 hflip | 0x800 vflip | palette << 12`), then 48 u16 block numbers (always 0..47). Screen 0 is the hanging model board (お手本), 1 the clay-select plaque (土を選んでください), 2 the tilt/speed gauges (傾き/速さ), 3 the rules page (つぼ作りの心得).
- **53 sprite cells** at `0x19a00` (8 bytes: s16 x, s16 y, u16 `tile | palette << 12`, u16 `shape << 14 | size << 6 | 5`), 1D 4bpp tiles from `0x19ba8` in 32-byte units. Text cells: 1/3/5 clay names, 6–9 DONE/REDO tall buttons (normal/pressed), 10+11 じかん (11 is the left half), 12–14 small graded seals 優良不, 15+16 signboard (16 left 今右衛門, 15 right 陶芸工房), 47/48 級/段, 49 倍, 50/51 OK buttons.
- A second cell table at `0x1f738` (157 entries, cursor frame) and a third at `0x20a30` (33, effects) carry no text.
- **Effects cells** at `0x20a30` (33 entries), tiles from `0x20b38`. Entry 16 is the コスレ！ (RUB!) prompt beside the wheel's arrow.
- **Streamed sprites**: nine 16-byte descriptors at `0x26d98` (`u16 3, 1, 1, 0`, `u32` first cell, `u32` upload list), cells at `0x27014` (same 8-byte record; the last record of a set has flag bit 0), uploads of `{u32 source, u32 VRAM offset, u16 size, u16 1}` ended by a zero source. Each list is contiguous in the file, so tile `t` of a set is at its base `+ 32 * t`. File pointers are offsets with bit 31 set.

| First cell | Tiles | Size | Text |
|---|---|---|---|
| 0 | `0x27114` | 96x48 | 見習い NOVICE |
| 6 | `0x27a14` | 80x48 | 師範 EXPERT |
| 12 | `0x28194` | 80x48 | 名人 MASTER |
| 18 | `0x28914` | 96x48 | 人間国宝 NATIONAL TREASURE |
| 24 | `0x29214` | 64x32 | 開始 BEGIN |
| 25, 26, 27 | `0x29614`, `0x29e14`, `0x2a614` | 64x64 | 優 / 良 / 不 stamps |
| 28 | `0x2ae14` | 256x64 | スタート START banner with the button icon |

`tools/pottery.py` decodes these, removes the Japanese by filling from neighbouring art (row fill for wood, banners and frames; diagonal fill along the paper grain; button paper rebuilt as a row gradient; stamp rings kept by connectivity), letters `translation/pottery.tsv` with GrapeSoda 16 px (Comicoro for the signboard halves and, at 32 px with an ink-colour rim for weight, the MODEL header; Microserif 10 px for the 16x16 seals), and re-deduplicates each screen into its own 769 slots (used: 706, 730, 699, 761). `python -X utf8 tools/pottery.py preview` writes original | English sheets to `work/pottery/`. `tools/build.py` and `tools/verify.py` apply and read back the 60 ranges.

## Clear banner, boss gauge and map seals (`tools/hudart.py`)

- **`env_main_clear.dat` (979)**: the same streamed-sprite format, descriptors at `0xe68`, cells at `0x1110`, one 32x32 sprite per character of 第N話クリアー！ (`0x1198` 第, `0x1398`–`0x1f98` 一–七, `0x2198` 話, `0x2398`–`0x2b98` ク リ ア ー ！). ARM9 code at `0x207ae34` places eight sprites at x = 24 + 32 * slot and picks each one through the branch table at `0x207b24c`; slot 1 reads the chapter byte `0x0210f216`. English is two letters per sprite (CH AP TE R, number, CL EA R!), so `arm9_writes()` swaps the slot 1 and slot 4 branches.
- **`env_main_km01.dat` (982)**: the boss-gauge label ぼす is one 32x16 sprite at `0x8e8`.
- **`env_sub_ko01f.dat` (1002)**: map seals, 32x32 at tiles 0 (入口 IN), 16 (出口 OUT) and 57 (出入 IN OUT). Tiles 41 and 73 are building pictograms and stay.
- QA: `tools/scene_warp.py clear|d|11 OUT.nds` with `tools/routes/scene-warp.txt` reaches the clear banner, the pottery minigame or the chapter-end recap about 9,800 frames after a cold boot.

## Location and town signs (`tools/signs.py`)

Both kinds use stacked GrapeSoda capitals in one or two columns; the formats are in the module's header. `translation/locations.tsv` and `translation/towns.tsv` hold the names (`|` splits columns).
