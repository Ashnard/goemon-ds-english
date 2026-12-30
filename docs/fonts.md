# Fonts

## Dialogue

Dialogue uses the brush alphabet of `tools/brushfont.py`, the one on the title screen and chapter cards, drawn at text size by `tools/lettering.py`. No font file is involved. It follows the original's heavy brush letters; the thin 8 px grid used up to RC7 did not.

There are 78 glyphs: letters, digits, signs, a space and a 24 px blank that keeps storybook lines clear of a speaker's head. Each has its own width, with a blank column before the ink. The original glyphs are mostly 16x16, plus 38 narrow 8x16 entries.

The English dialogue renderer measures the original 8× brush mask for spacing, then rasterizes the visible strokes at 16× with a 0.24 px soft edge. It uses the original stroke width and averages the result into the existing 4-bit ink levels without the old contrast boost. The extra filtering applies only to this font, including the storybook and menus that share it.

**Files.** `ssssf.dat` stores the glyph count (originally 1500) at +4. Its table starts at +216 with six bytes per glyph: little-endian tile index, width, height. Pixels are in `ssfont.dat` at 32 + 32 × tile index: 8x8 4bpp tiles, left to right and top to bottom, low nibble first. The renderer loads glyphs through file ID 1629. The build keeps that ID, points it to an expanded copy in ROM padding, and expands the metrics into the adjacent alignment space, which holds six more glyphs.

**Widths.** The game steps to the next letter by the table's width, to the pixel, but also makes the letter's sprite from it, which must be 8, 16 or 32 wide. The build splits the number: the low byte is the sprite, the high byte the step. Nine instructions in ARM9 (`CODE` in `tools/lettering.py`) read one byte instead of both. The original glyphs and the reading font `rubyssf.dat` (94 glyphs, same format and code) get their old width in both bytes, so Japanese text keeps its spacing.

**Limits.** The lines of a dialogue box are 160, 160 and 144 px; the advance icon takes the end of the third. A page has at most 58 letters and 4,352 bytes of tiles, checked by `tools/fit.py` and the build. The game keeps 5,024 bytes for a page's letters, or 28,672 in the storybook. A letter over 8 px wide takes 128 bytes, others 64.

## Text graphics

Menus, cards, signs and credits are drawn from the pixel TTFs in `fonts/`.

**A pixel font is only legible at its native size.** Fitting one to a box had turned FILE into FZLE and KUNAI into RUMAI. GrapeSoda, which is closest to the game's chunky lettering, is drawn at 16 px for small text. The other faces stay at their native size.

**Large lettering** uses no font. `tools/brushfont.py` holds a brush alphabet drawn stroke by stroke after the Japanese lettering, with heavier letters for the title logo. It draws the title screen, sound options, file select, minigame plaques, guide and controls screens, GAME OVER, chapter cards, clear banner, pottery game, pause buttons and Impact battle cards. It has capitals, digits, a few signs and the lower-case letters the chapter labels need; a new character has to be drawn first.

`tools/cardstyle.py` lays the letters out and colours them at the size each place needs. Labels shown together share one height; a long one may be narrowed to 75%, to 62% on the minigame plaques or to 55% for the pottery ranks. Edges are blended where the original palette has the colours for it and stay hard elsewhere.

| Face | Size | Used for |
| --- | --- | --- |
| GrapeSoda | 16 | First choice for small text |
| Microserif | 10 | First fallback for boxes GrapeSoda does not fit; pottery seals |
| 04B_03 | 8 | Second fallback; item cards, Impact life-bar names and small pop-ups |
| NanoBits | 10 | Last fallback |
| ImpactfulBits | 13 | Boss Battle cards |
| Comicoro | 16 | Card production credits, end-credit lines too long for GrapeSoda, BOSS label |

`tools/fontrender.py` picks the first face that fits. Labels shown together share one face and size through `group_font`. Outlines also surround enclosed counters. The Impact mails use the hand-drawn alphabet of `tools/phonefont.py`.

Speaker names use `tools/platebrush.py` with the dialogue strokes from `brushfont.py`. Six tight names use extra pixel hints from `platefont.py`. The portrait palette supports grayscale antialiasing between the ink and white rim. The outer rim uses a filtered cutoff because the sprite has only one transparent index.

`RECOMMENDED_SIZES` in `tools/fontrender.py` lists the native sizes. Licences and credits are in [fonts/LICENSES.md](../fonts/LICENSES.md); 04B_03 is limited to non-commercial distribution.

FreeType on Linux renders some of these glyphs differently from Windows, so a build's SHA-1 only reproduces on the same OS and Pillow version.
