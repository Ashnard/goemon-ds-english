# Story script format

`ss_demo_a1_n0.dat` through `ss_demo_a1_n10.dat` are compiled story scripts. Records are `count byte, opcode byte, count * little-endian uint16 args`. The text opcodes used by the translation pipeline are:

| Opcode | Meaning |
|---|---|
| 3 | text run; each arg is a glyph ID |
| 5 | pause; arg is a frame count |
| 6 | new line, once the text before it is typed |
| 7 | text-speed command; arg is one value |
| 96 / 97 | open / close ruby reading |

Other opcodes control scene movement, portraits, branches and sound; the translation leaves them untouched. A dialogue page is a consecutive run of text-support records starting with opcode 3, not crossing any other opcode, with its trailing opcode 6 kept outside the replaced span. `tools/pages.py` lists these page spans with decoded Japanese for any named script.

Glyph IDs below 1500 are the original Japanese font. IDs 1500 and above are the 78 English glyphs drawn by `tools/lettering.py` and appended to `ssssf.dat` / `ssfont.dat`. Each translated span has a fixed byte budget: the sum of all glyphs on a page must fit `floor((span_bytes - speed_bytes) / 2) - 2*lines + 1` for 1-3 lines; [fonts.md](../fonts.md) gives their width. `tools/build.py` fills leftover space with one-tick pauses; `tools/fit.py` reports over-budget rows before a build during script expansion.

The Yes/No choice block in `ss_demo_a1_n11.dat` runs from 0x07A2 to 0x07CC and contains opcode 30, two opcode-32 position records, the two opcode-3 labels separated by opcode 6, then opcode 34 and opcode 10. `translation/menus.tsv` lists the block and replacement labels; `tools/build.py` rewrites only the opcode-3 records and requires the resulting block to keep the original byte length. `Yes|No` uses five glyphs, matching the original はい/いいえ five-glyph total, so the first choice grows by two bytes and the second shrinks by two while every control record stays intact.

A page can hold two opcode-7 speed commands. The build keeps both, in order, at the end of the span.

## Storybook (`tools/storybook.py`)

`ss_stage_demo.dat` holds eleven named sequences; the table at `0x90` has 20-byte entries (name, code, number of 16-bit words, two pointers; offsets carry bit 31). `init_demo` sets up two text windows, chosen with opcode 98:

| Opcode | Meaning |
|---|---|
| 103 | window rectangle: left, top, right, bottom |
| 132 | vertical text on (1) or off (0) |
| 133 | extra pixels between letters and between lines |
| 136 | extra pixels between letters, and the number of lines to spread over the window |

The text library handles both directions, so the horizontal layout needs no code change. The speakers' heads (opcode 61) appear at the text cursor and follow it. Sequences are compiled again as a whole, so text can use any free space in its sequence instead of a fixed budget per page.

The script runs on while the game types. Opcodes 3, 6, 7 and 10 first wait for the text to finish (check at `0x02081BA8`); 13, 98, 4 and 178 do not. `tools/storybook.py` therefore ends every row with a 7. Opcode 178 `(voice, 1)` waits for a voice to start and hangs if that voice is already over, so nothing that waits for text may stand between it and the 175 that starts the voice.

The two pages together show 120 letters, spaces included; the game drops the rest. `tools/fit.py` allows 116.
