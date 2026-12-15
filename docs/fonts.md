# Dialogue lettering

The test uses 76 original glyphs drawn in tools/lettering.py. No external font files are required. The five-bit rows form an 8×16 cell with a soft right edge. Each appended English 4bpp glyph occupies two vertically stacked 8×8 tiles, low nibble first. Original Japanese glyphs in the font are mostly 16×16 four-tile cells (TL,TR,BL,BR), plus 38 narrow 8×16 entries; the metadata width and height select the layout.

ssssf.dat stores the original count of 1500 at +4. Its table starts at +216 with six bytes per glyph (little-endian tile index, width, height). Look up the pixel data in ssfont.dat at 32 + 32 × tile index. Mixed character widths account for the apparent alignment changes in the first survey. The renderer loads individual glyphs through file ID 1629. The build keeps that ID and points it to an expanded file in ROM padding. It expands the metrics into adjacent unused alignment space, keeping all Japanese entries intact.

The original metadata has room for this alphabet before the next boundary. Check the limit before adding more. The test uses 20 columns and three lines beside portraits. Additional scenes need their own measurements.
