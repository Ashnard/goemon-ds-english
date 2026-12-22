# Release candidate 3

RC3 redraws the speaker nameplates and the item cards. The dialogue and story text are the same as in [RC2](rc2.md).

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc3` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc3.xdelta (246,460 bytes) | `b1010ac4c2767b47592a2928fafd8527fe62ee91` |
| goemon-ds-english-rc3.nds | `4f7d778b08824043d258fafdfb3bdefad4f550b1` |

## Changes since RC2

- **Item cards:** the pictures are complete again. Earlier builds cut off parts of the art and left scraps of the Japanese lettering.
- **Card names:** white with a dark edge, and no longer hidden behind the L and R tags on the map screen.
- **Nameplates:** one alphabet at one size for all 130 names, with no squeezed letters or cut-off tails.
- **Corrected names:** Mr. Oda, Mr. Imagawa, Shopkeeper, Shop Lady, Diner Lady, Kimono Dealer, Kimono Lady, Builder, Bearer, Rubbing Jizo, Traveler and New Gen. [Decisions](decisions.md) gives the Japanese for each.

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte. The Goemon, Ebisumaru, Kin'emon, Yae and Imaemon plates and the NO GEAR and NO ITEM cards were seen in the emulator. Four picture cards were placed in those slots in a test ROM to check their position. [Status](status.md) lists what has not been seen in the game.

## Cards and nameplates

Cards: Japanese original, RC2 and RC3. Nameplates: RC2 on the left, RC3 on the right. The cards are in color in the game.

![Cards and nameplates before and after](screenshots/rc3-cards-plates.png)
