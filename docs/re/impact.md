# Goemon Impact battle files

`tools/impact.py` redraws the text in six files, from `translation/impact.tsv`:

| File | Contents |
| ---: | --- |
| 1084 | VS, FIGHT!, VICTORY and DEFEAT cards, NO SIGNAL, bomb warning |
| 1085 | Phone controller |
| 1086 | Title cards |
| 1087 | Life-bar names and pop-ups |
| 1088 | Phone mails |
| 1089 | Release-date and time-trial screen; where it appears is unknown |

## Container

Each file is compressed as a whole, with 8-bit Huffman (type `0x28`) or LZ10 (`0x10`). The game also accepts LZ10 where the original used Huffman, so the build packs all six with LZ10. They sit after the dialogue font in the ROM padding, each on a 512-byte boundary, with new FAT entries.

Inside are 16-byte load records: kind, source offset with bit 31 set, VRAM address, count. Kind `0x20` is a nested LZ10 block; its count, when not zero, is the compressed size. LZ10 back-references must reach at least two bytes back, because the block is unpacked straight into video memory.

**The unpacked file must not be longer than the original.** File 1084 at 0x85C4 bytes instead of 0x7534 crashed DeSmuME as the battle loaded. New blocks go into the room the old ones leave. Screens also carry 16 palettes of which the records (kind `0x18`, target 15, count 16) load only the last; the other 15 are used as room.

## Sprites

A sprite is four halfwords: x, y, `tile | palette << 12`, attributes. Attribute bits 14-15 are the shape, 6-7 the size, `0x10` and `0x20` the flips, and bit 0 ends a group.

The mail table starts at `0x1466` in file 1088, one group for each of the 29 mails. Groups keep their length, and spare entries repeat the last sprite. The mail text shares 768 tiles; tiles 712-720 are the stylus icon and stay in place.

The game hides the last 8 columns of the battle screens, so text at the right edge ends before x 248.
