# Release candidate 5

RC5 brings color to the title logo and restores the original artwork of the controls screens. The dialogue and story text are the same as in [RC4](rc4.md).

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc5` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc5.xdelta (279,070 bytes) | `69e93e3e0642d8d5a94bdf6ec1fed8cb521536ff` |
| goemon-ds-english-rc5.nds | `308365c1a41166f10a5d227c140ac67b0b84e921` |

## Changes since RC4

- **Title logo:** GOEMON shades from gold to red inside a dark outline.
- **Controls screen:** the original console drawing and red button seals are back, with brush lettering. RC4 had red boxes on a blank page.
- **Impact controls:** the whole drawing is back, with its red GOEMON and blue IMPACT plaques.
- **Guide screens:** no more blocky patches in the console drawing.
- **Clear banner:** CHAPTER N CLEAR! is centered and evenly spaced.
- **Pottery rules:** the marks left by the Japanese text are gone from the paper.

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte. The title screen, controls screen, PLAY MINIGAMES guide and chapter 1 clear banner were seen in the emulator. The Impact controls, the pottery rules, the other five guides and the banners of chapters 2–7 were checked as images only. [Status](status.md) lists what has not been seen in the game.

## Title, controls and guide

From top to bottom: Japanese original, RC4 and RC5. The Impact controls at the right are rendered images.

![Title, controls, minigame guide and Impact controls in Japanese, RC4 and RC5](screenshots/rc5-menus.png)
