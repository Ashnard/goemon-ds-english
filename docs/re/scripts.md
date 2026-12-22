# Story script format

`ss_demo_a1_n0.dat` through `ss_demo_a1_n10.dat` are compiled story scripts. Records are `count byte, opcode byte, count * little-endian uint16 args`. The text opcodes used by the translation pipeline are:

| Opcode | Meaning |
|---|---|
| 3 | text run; each arg is a glyph ID |
| 5 | pause; arg is a frame count |
| 6 | line / page terminator |
| 7 | text-speed command; arg is one value |
| 96 / 97 | open / close ruby reading |

Other opcodes control scene movement, portraits, branches and sound; the translation leaves them untouched. A dialogue page is a consecutive run of text-support records starting with opcode 3, not crossing any other opcode, with its trailing opcode 6 kept outside the replaced span. `tools/pages.py` lists these page spans with decoded Japanese for any named script.

Glyph IDs below 1500 are the original Japanese font. IDs 1500 and above are the 76 English glyphs drawn by `tools/lettering.py` and appended to `ssssf.dat` / `ssfont.dat`. Each translated span has a fixed byte budget: the sum of all glyphs on a page must fit `floor((span_bytes - speed_bytes) / 2) - 2*lines + 1` for 1-3 lines of at most 20 glyphs. `tools/build.py` fills leftover space with one-tick pauses; `tools/fit.py` reports over-budget rows before a build during script expansion.

The Yes/No choice block in `ss_demo_a1_n11.dat` runs from 0x07A2 to 0x07CC and contains opcode 30, two opcode-32 position records, the two opcode-3 labels separated by opcode 6, then opcode 34 and opcode 10. `translation/menus.tsv` lists the block and replacement labels; `tools/build.py` rewrites only the opcode-3 records and requires the resulting block to keep the original byte length. `Yes|No` uses five glyphs, matching the original はい/いいえ five-glyph total, so the first choice grows by two bytes and the second shrinks by two while every control record stays intact.

A page can hold two opcode-7 speed commands. The build keeps both, in order, at the end of the span.
