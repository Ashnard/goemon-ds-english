# Release candidate 8

RC8 translates the Goemon Impact battles, draws the dialogue in brush letters and redraws the pause buttons. The script is the same as in [RC7](rc7.md).

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc8` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc8.xdelta (352,802 bytes) | `a06231e7fe2e187db21021106e2b812fbafd2c99` |
| goemon-ds-english-rc8.nds | `e1844fbb7c2ff2249353f538a556d7a4b09109f5` |

## Changes since RC7

- **Goemon Impact battles:** the phone controller, all 29 phone mails, the VS, title and result cards, life-bar names, pop-ups and the bomb warning were still in Japanese. They are now in English.
- **Dialogue font:** dialogue and the storybook use the brush letters of the title screen, each with its own width. The thin letters of earlier releases are gone.
- **Pause menu:** the five buttons have brush letters on the original's wave pattern. ITEMS is now ITEM.

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte.

Seen in the emulator: the opening storybook, the opening trial, the pause menu, and the start of the battle against Tengu Rock, with its title card, controls, VS and FIGHT! cards, one mail, hit pop-ups and bomb warning.

Checked as images only: the other 28 mails, VICTORY and DEFEAT, the item pop-ups and the cards of the later Impact battles. RC8 has not been tried on a real DS. [Status](status.md) lists what has not been seen in the game.

## Pause menu, Impact battle and mail

Japanese original above, RC8 below.

![Pause menu, Impact battle and phone mail in Japanese and in RC8](screenshots/rc8-impact.png)
