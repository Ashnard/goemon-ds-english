# Release candidate 7

RC7 fixes the black background of the pottery minigame. Apart from the pottery screens, the game is the same as [RC6](rc6.md).

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc7` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc7.xdelta (284,761 bytes) | `ee56172e1f689091639552b35f76bb9e88de357b` |
| goemon-ds-english-rc7.nds | `aef868bd745df889ad8afd2babe2e631410df4ed` |

## Changes since RC6

- **Pottery background:** the wooden wall, model board, gauges and workshop are back, as are the clay choice and the rules page. The translation had blanked the colors of these four pictures in every earlier release candidate.
- **Tilt gauge:** the red danger mark is an exclamation mark. It was misread and drawn as a small x.
- **Lettering:** TILT and SPEED are larger, and CHOOSE YOUR CLAY is blue like the original.
- **Paper and seals:** torn edges on the model board and rules page are repaired, and the A, B and F seals are clean.

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte.

The other edited graphics were searched for the same fault and none has it. The title, file select, minigame menu, pause menu, chapter card, clear banner, chapter recap and pottery scenes were run in the emulator beside the Japanese original, and their colors match. `verify.py` now checks 118 palettes on every build.

The clay choice, the rank titles and the A, B and F seals were checked as images only. The fixes have not been tried on a real DS. [Status](status.md) lists what has not been seen in the game.

## Pottery minigame

Japanese original, RC6 and RC7.

![Pottery minigame in Japanese, RC6 and RC7](screenshots/rc7-pottery.png)
