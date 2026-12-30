# Graphics formats

Font choices and sizes are in [fonts.md](../fonts.md).

## Nameplates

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

The nameplates are shared across scenes. `tools/platefont.py` draws every name with capitals 9 px tall, small letters 6 px and tails 3 px, one pixel between letters and a full white outline. Names that do not fit get narrower B and t shapes, and the 16 px plates (Suzu, Guest, Bushi) use a narrow set of the same height. The six Hyottoko names start at the same x because they share one left sprite. Pointing a wider sprite into an extended file caused the name to disappear in DeSmuME; the changed labels stay within their original sprite widths and offsets.

Hand edits go through `tools/nameplates.py`; the workflow is in the [README](../../README.md#edit-the-graphics-by-hand). Each PNG is a 72x16 transparent canvas with the plate anchored top-left. `nameplates/manifest.tsv` lists the pieces and every offset group. Edited pieces are stored in `translation/plate_overrides.json` and laid over the generated plates by `tools/build.py` and `tools/verify.py`.

The location signs come from env_sub_ko04f.dat, file 1007. See [Location and town signs](#location-and-town-signs-toolssignspy).

## Interface and title graphics

`tools/interface.py` and `tools/stations.py` edit the game's existing 4bpp tiles and tile maps in place, without relocating data. They cover the title logo and subtitle (`translation/title.txt`, drawn on `art/title_emblem.png` inside x 32–223, because the outer map blocks are shared), title plaques, file-select labels and slots, sound options, pause menu, controls and guide screens, item cards, boss cards and the file-screen route maps. The tables are `translation/interface.tsv` (hex tile layouts), `controls.tsv`, `guides.tsv`, `bosses.tsv`, `stations.tsv` and `gear.tsv`. Map 4 has a 360-tile dictionary and uses all of it, so its FUTAGAWA panel is aligned to an 8 px tile column. `tools/verify.py` reads back every written range.

Hand edits go through `tools/textgraphics.py`; the workflow is in the [README](../../README.md#edit-the-graphics-by-hand). Edits are stored in `translation/graphic_overrides.json`.

- Interface labels, controls, route maps, item cards and boss cards own their tiles, so `tools/interface.py` lays each edited file over the generated art.
- Guides, chapter cards, credits, location signs and the title are replaced as whole sections. The town signs are not exported and stay generated.
- `tools/guides.py` rebuilds the six guide screens and the two controls screens; `python -X utf8 tools/guides.py preview` writes them to `work/guides.png`. The hero-select guide (`env_cs.dat`, guide 5) uses a permuted 4x4-block map order and its own palette.
- Route maps and the title reject edits to blocks the game reuses elsewhere.
- Credit pages keep their original block-map and tile capacities, so painting into an empty block can be rejected.

## Chapter-card editable graphics

The `graphics/chapters/` section exports the original chapter-card art with translated text used in the filenames: eleven 64x64 top-label sprites (`CHAPTER`, `1`–`7`, `FINAL`, `CHAPTER (2)`, `Blank`), sixteen title-line banners (height 32; widths follow the original sprite layout, with English target room), and the 160x32 production-credits strip (`Script Madoka Yamauchi - Goemon Production Committee.png`). The title-line PNGs are composed from the row-table cells at the game's 25-pixel sprite stride and use transparent index 0; editing them replaces the card's line graphics. Import maps unchanged files back to the original shared cells; edited title lines are decomposed into 25-pixel sprite chunks (32 pixels for the last one) and allocated within the 64-cell budget, preserving any cells still used by unedited lines. Because the card storage holds only 64 unique 32x32 cells, an edit set that needs more than 64 unique cells (or changes a shared glyph while leaving another line unedited) is rejected with an error. Edited chapter cards are written through `graphic_overrides.json`, including ARM9 row-table and X-offset overrides when line allocation changes.

## Chapter cards

The card title rows are ARM9 tables rather than sequential sprite cells. `env_eyecatch.dat` (file 975) holds 64 cells of 32x32 pixels, the ARM9 table at `0xdec5c` holds 16 rows of 9 cell-entry pointers, and `0xbcb34` holds the 16 per-line X offsets. `tools/cardlayout.py` writes those tables and patches the title-row stride at `0x66fc` (`add r6,r6,#0x3c` to `#0x43`) for 32 px spacing.

An entry is `{u16 3, u16 4, u32 1, u32 id, u32 record}` and a record `{u32 tiles, u32 0, u32 0x10000 | byte size}`. The id also selects the sprite shape from the 8-byte OAM cells at `0x11e80`: ids 0–10 are the labels, 11 and up the 32x32 title cells. Each sprite uploads its own tiles, so the cell count is limited by file space, not video memory.

The English titles need 75 cells. The label lettering is under 32 px tall, so `tools/cardlabels.py` changes the eleven label shapes from 64x64 to 64x32 and packs their tiles; the 11 KB this frees holds the other 11 cells with their entries and records.

The labels `1st Chapter`–`7th Chapter` and `Final Chapter` span three 64 px windows. Slots 0–7 hold the ordinals, 8 and 9 the two halves of `Chapter`, and 10 the middle window of `Final Chapter`. The label table is at `0xdeb5c` and the label-origin instruction at `0x6b58`. `tools/cardstyle.py` draws the lettering in the original palettes: label colors 2–7, first line 5, 3 and 2, second line 4, 6, 8 and 10, border 15 and edge 1. `tools/cardcredits.py` draws the two production-credit lines.

## End credits

`staffroll.dat` (file 1631) is loaded by overlay 9 for the scrolling credits scene. Overlay 9 holds 0x28-byte resource descriptors; the text pages are the entries whose first two words are both `0x653`. Each page descriptor stores tile, palette, map and auxiliary-table offsets. The map is 48 screen blocks of 4x4 tiles, indexed by 48 little-endian words at the auxiliary offset; each 16-word block entry uses palette bank 3 (`0x3000 | tileIndex`). The tile capacity is the u32 at the metadata offset in descriptor field 6 (`0x2000` or `0x4000` bytes). Pages 40–66 form slices of a horizontal panorama; the viewport travels left across the panorama at roughly 0.73 pixels per frame and the scroll ends on page 66 (`KONAMI CORPORATION`) before fading to black. Pages 44, 49, 61 and 64 are shared blank pages. The non-contiguous page-67 descriptor is a standalone end card (originally `完`), not observed in the scrolling sequence.

`tools/credits.py` redraws the 23 scrolling non-blank pages and the page-67 card in place as text columns rotated 90 degrees clockwise. The columns are reflowed within each page's existing block and tile capacities; blank tiles and identical 32x32 blocks are shared. Palette bank 3, the descriptor offsets and the shared palette stay as they were.

## Palettes

Many files keep 16-colour palettes (32 bytes) right beside the tiles they colour. `tools/palettes.tsv` lists the ones found in the files the translation edits: those the original game loads in the title, menu, pause, chapter, recap and pottery scenes, and those in front of a full-screen map. `tools/verify.py` stops if one changes.

## Pottery minigame (tubo2d.dat, file 1634)

`tubo2d.dat` has no header; the minigame code uses fixed offsets (ARM9 file-name table entry at `0xde56c`).

- **Four full screens** at `0x0`, `0x6680`, `0xcd00`, `0x13380`: 768 4bpp tile slots (`0x6000` bytes, slot 0 blank), the 16-colour palette (32 bytes), then 768 u16 BG entries in 48 blocks of 4x4 tiles (`tile | 0x400 hflip | 0x800 vflip | palette << 12`), then 48 u16 block numbers (always 0..47). Screen 0 is the hanging model board (お手本), 1 the clay-select plaque (土を選んでください), 2 the tilt/speed gauges (傾き/速さ), 3 the rules page (つぼ作りの心得).
- **53 sprite cells** at `0x19a00` (8 bytes: s16 x, s16 y, u16 `tile | palette << 12`, u16 `shape << 14 | size << 6 | 5`), 1D 4bpp tiles from `0x19ba8` in 32-byte units. Text cells: 1/3/5 clay names, 6–9 DONE/REDO tall buttons (normal/pressed), 10+11 じかん (11 is the left half), 12–14 small graded seals 優良不, 15+16 signboard (16 left 今右衛門, 15 right 陶芸工房), 47/48 級/段, 49 危 (danger mark on the tilt gauge), 50/51 OK buttons.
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

`tools/pottery.py` decodes these, removes the Japanese by filling from neighbouring art (row fill for wood, banners and frames; diagonal fill along the paper grain; button paper rebuilt as a row gradient; stamp rings kept by connectivity), letters `translation/pottery.tsv` with the brush alphabet of `tools/brushfont.py` (GrapeSoda 16 px for small text, Microserif 10 px for the 16x16 seals), and re-deduplicates each screen into its own 768 slots (used: 706, 735, 699, 761). `python -X utf8 tools/pottery.py preview` writes original | English sheets to `work/pottery/`. `tools/build.py` and `tools/verify.py` apply and read back the 60 ranges.

## Clear banner, boss gauge and map seals (`tools/hudart.py`)

- **`env_main_clear.dat` (979)**: the same streamed-sprite format, descriptors at `0xe68`, cells at `0x1110`, one 32x32 sprite per character of 第N話クリアー！ (`0x1198` 第, `0x1398`–`0x1f98` 一–七, `0x2198` 話, `0x2398`–`0x2b98` ク リ ア ー ！). ARM9 code at `0x207ae34` places eight sprites at x = 24 + 32 * slot and picks each one through the branch table at `0x207b24c`; slot 1 reads the chapter byte `0x0210f216`. English is one line cut across the sprites, with the number in slot 4 (each number sprite also holds the edge of the next letter), so `arm9_writes()` swaps the slot 1 and slot 4 branches.
- **`env_main_km01.dat` (982)**: the boss-gauge label ぼす is one 32x16 sprite at `0x8e8`.
- **`env_sub_ko01f.dat` (1002)**: map seals, 32x32 at tiles 0 (入口 IN), 16 (出口 OUT) and 57 (出入 IN OUT). Tiles 41 and 73 are building pictograms and stay.
- QA: `tools/scene_warp.py clear|d|11 OUT.nds` with `tools/routes/scene-warp.txt` reaches the clear banner, the pottery minigame or the chapter-end recap about 9,800 frames after a cold boot.

## Location and town signs (`tools/signs.py`)

Both sign sets use the supersampled brush mask. The original 120 cutoff determines layout bounds. Inside those bounds, edge pixels use intermediate shades from the existing board and lettering palette (indices 1–15). The frame and transparent inset stay sharp.

The 96 generated location signs extend left from the original upper-right corner. The board and brush lettering share up to three sprites. Single lines use a 24 px high board and two lines use 32 px. In `translation/locations.tsv`, `|` marks a space where the name can wrap if it would exceed 96 px. Keep single words together. The manual PNG override still uses the original vertical layout.

The seven town names in `translation/towns.tsv` are choices in a single menu. Overlay 8 at offset `0x15718` creates seven sprites at x = 20 + 36n, y = 48. The selected sprite rises 12 pixels. Their cells in `env_sub_ko05c.dat` (1008) change from 32×64 to 64×32 and offset the sprites into two rows of three and four. Left and right still follow the original order. Each sign uses 32 tiles in `env_sub_ko05f.dat` (1009). Run `python -X utf8 tools/signs.py preview` to compare both sets against the originals in `work/signs/`.

## Finding sprite layouts

Minigame and HUD files have layout tables even when their sprites look code-built. Search the overlay for words with bit 31 set (file offset | `0x80000000`) to find the descriptor, cell and upload tables.
