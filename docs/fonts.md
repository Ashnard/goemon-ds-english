# Fonts

## Dialogue

Dialogue uses 76 original glyphs drawn in `tools/lettering.py`; no font file is involved. The five-bit rows form an 8x16 cell with a soft right edge. Each appended English 4bpp glyph is two vertically stacked 8x8 tiles, low nibble first. The original Japanese glyphs are mostly 16x16 four-tile cells (TL, TR, BL, BR), plus 38 narrow 8x16 entries; the metadata width and height select the layout.

`ssssf.dat` stores the glyph count (originally 1500) at +4. Its table starts at +216 with six bytes per glyph: little-endian tile index, width, height. Pixels are in `ssfont.dat` at 32 + 32 × tile index. The renderer loads glyphs through file ID 1629. The build keeps that ID, points it to an expanded copy in ROM padding, and expands the metrics into the adjacent alignment space. All Japanese entries stay intact. That space is limited, so check it before adding glyphs.

A dialogue box holds three lines of 20, 20 and 18 characters; the advance icon takes the last two cells of the third line.

## Text graphics

Menus, cards, signs and credits are drawn from the pixel TTFs in `fonts/`.

**A pixel font is only legible at its native size.** Fitting one to a box had turned FILE into FZLE and KUNAI into RUMAI. GrapeSoda, which is closest to the game's chunky lettering, is drawn at 16 px or a whole multiple. Comicoro is enlarged by whole pixels for the MODEL header and the clear banner. The other faces stay at their native size.

| Face | Size | Used for |
| --- | --- | --- |
| GrapeSoda | 16, 32 | First choice everywhere: plaques, guides, signs, pottery, chapter cards, end credits |
| Microserif | 10 | First fallback for boxes GrapeSoda does not fit; pottery seals |
| 04B_03 | 8 | Second fallback; item cards and pause buttons |
| NanoBits | 10 | Last fallback |
| ImpactfulBits | 13 | Controls screen and Boss Battle cards |
| Comicoro | 16 and multiples | Card production credits, end-credit lines too long for GrapeSoda, clear banner, BOSS label, some pottery lettering |

`tools/fontrender.py` picks the first face that fits. Labels shown together (a menu's plaques, a guide's keys and actions) share one face and size through `group_font`. Outlines also surround enclosed counters. The nameplates do not use these fonts: `tools/plates.py` has its own hand-made lettering.

The other 24 files in `fonts/` are candidates that were compared but are not used; `RECOMMENDED_SIZES` in `tools/fontrender.py` lists the native size of all 30. Licences and credits are in [fonts/LICENSES.md](../fonts/LICENSES.md); 04B_03 is limited to non-commercial distribution.

FreeType on Linux renders some of these glyphs differently from Windows, so a build's SHA-1 only reproduces on the same OS and Pillow version.
