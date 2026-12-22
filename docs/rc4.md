# Release candidate 4

RC4 redraws the title screen, menus, guide screens, chapter cards and banners by hand, in the style of the Japanese lettering. The dialogue and story text are the same as in [RC3](rc3.md).

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc4` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc4.xdelta (272,076 bytes) | `012dc16cc29db98486baec984afa7753a410576c` |
| goemon-ds-english-rc4.nds | `61ca2b95566742ea49ba54e0e940509da413bbf2` |

## Changes since RC3

- **Title logo:** drawn after the Japanese one, with GANBARE added above GOEMON. The flower emblem behind it is repaired.
- **Lettering:** one hand-drawn brush alphabet on the title planks, sound options, file select, minigame plaques, GAME OVER, chapter cards, clear banner and pottery minigame.
- **Guide screens:** the original console drawing, paper title strip and red button seals are back. RC3 had plain text on a blank page.
- **Small fixes:** STEREO is red and MONO blue-grey, as in the original, and the light burst and night skyline on the minigame plaques are complete.

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte. The title screen, sound options, file select, minigame list and its guide, GAME OVER, all eight chapter cards, the chapter 1 clear banner and a pottery round were seen in the emulator. The other five guides, the IMPACT and SPACE MANBOW plaques, three title planks and the pottery ranks, rules and stamps were checked as images only. [Status](status.md) lists what has not been seen in the game.

## Title, menus and chapter card

From top to bottom: Japanese original, RC3 and RC4.

![Title, sound options, minigame list and chapter card in Japanese, RC3 and RC4](screenshots/rc4-menus.png)
