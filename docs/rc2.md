# Release candidate 2

RC2 redraws the large lettering. The dialogue and story text are the same as in [RC1](rc1.md).

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc2` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc2.xdelta (248,082 bytes) | `d7f02e3053f21bbcc7b4d517d5238574b9047fc4` |
| goemon-ds-english-rc2.nds | `e6e6a931e237ff2954d39ea46d49ea5c4aa3f307` |

## Changes since RC1

- **Title:** an English logo replaces the Japanese one, over the original flower emblem and tengu mask.
- **Chapter cards:** larger brush lettering with the title split across two colored lines, as in the original.
- **Menus:** title plaques, sound options, file select, minigame plaques and GAME OVER use larger lettering and keep the original textured frames and artwork.
- **Banner and pottery:** the clear banner, START, stamps, ranks, clay names and signboard are redrawn to match.
- **Wording:** BOSS + IMPACT is now BOSS & IMPACT, as in the original.

[Decisions](decisions.md) and [fonts](fonts.md) explain the choices.

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte. The screens below were captured from this build or from test ROMs made from it. [Status](status.md) lists what has not been seen in the game.

## Chapter cards

![Chapters 1–4](screenshots/rc2-cards1-4.png)
![Chapters 5–8](screenshots/rc2-cards5-8.png)

## Title submenu, sound options, file select and GAME OVER

![Title submenu, sound options, file select and GAME OVER](screenshots/rc2-menus.png)

## Clear banner and pottery

![Clear banner and pottery](screenshots/rc2-banner-pottery.png)
