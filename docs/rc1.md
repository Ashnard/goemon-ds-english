# Release candidate 1

RC1 has the same game data as the Beta 3 preview, repackaged for release. It adds everything [Beta 2](beta2.md) still had in Japanese: the later towns, side scripts, illustrated book, chapter cards, signs, pottery minigame and end credits. It also revises the story text and redraws the text graphics.

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc1` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc1.xdelta (225,848 bytes) | `0851af9671a78db49bb7afe4608d90bba18b8582` |
| goemon-ds-english-rc1.nds | `d72f1455ab02a0e93d9d0d993abb33f2d14b45e5` |

## Changes since Beta 2

- **Text:** 758 more pages and 18 more choice menus. Towns 4–7 account for 496 pages, the storybook for 157, and the dojo, extra NPCs and Plasma for 105.
- **Story review:** all eight chapters, the ending and Goemon 12 were edited, with doubtful lines checked against the Japanese.
- **Graphics:** location and town signs, chapter cards, clear banner, map seals, boss gauge and pottery minigame are translated.
- **Corrections:** the pause menu, item cards, boss cards, minigame card and sound-test title had wrong labels. [Decisions](decisions.md) lists each one.
- **Legibility:** pixel fonts are no longer stretched to fit. See [fonts](fonts.md).

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass. The build reads back 3,765 pages, 74 menus, 130 nameplates, 76 glyphs, 3,848 interface ranges, 24 credit pages, 60 pottery ranges, 18 HUD ranges and 8 ARM9 ranges, with no unexpected writes. The patch reproduces the ROM byte for byte, passes the patch audit, and the ROM passes a 900-frame cold boot. The title, file select, minigame menu, storybook, opening trial (up to the jail), pottery and clear-banner routes were replayed on this build.

[Status](status.md) lists what has not been tested. [Testing scenes](qa.md) explains how the captures below were made.

## Chapter cards

![Chapters 1–4](screenshots/beta3-cards1-4.png)
![Chapters 5–8](screenshots/beta3-cards5-8.png)

## Storybook

The narrator reads down the right page first.

| | |
| --- | --- |
| ![Chapter 1](screenshots/beta3-book1.png) | ![Chapter 2](screenshots/beta3-book2.png) |
| ![Chapter 3](screenshots/beta3-book3.png) | ![Chapter 4](screenshots/beta3-book4.png) |
| ![Chapter 5](screenshots/beta3-book5.png) | ![Chapter 6](screenshots/beta3-book6.png) |
| ![Chapter 7](screenshots/beta3-book7.png) | ![Chapter 8](screenshots/beta3-book8.png) |

## Clear banner, map seal and pottery

![Clear banner, map seal and pottery](screenshots/beta3-signs-pottery.png)

## Dialogue

These pages are staged in the courtroom, so the portrait and background are not the real ones. Ten story pages and seven side-script pages were captured this way, and all matched the tables.

![Staged Chapter 7 dialogue](screenshots/beta3-perry.png) ![Staged Plasma clue](screenshots/beta3-plasma.png)

## End credits

![End credits pages](screenshots/beta3-credits.png)
