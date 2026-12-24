# Release candidate 9

RC9 corrects 20 mistranslated lines and one character's name. The graphics and features are the same as in [RC8](rc8.md).

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc9` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc9.xdelta (352,840 bytes) | `30d60a26e7a6ba268c9ccb1b94872da95e8debba` |
| goemon-ds-english-rc9.nds | `d75c99be8efdf6e4463f4250cc6276bbfe07c45c` |

## Changes since RC8

The mistakes were found while translating the story again from the Japanese.

- **McGuinness:** the dialogue and his nameplate called him Magginesu. The Impact phone mail already had the right name.
- **Chapter 3:** Yae's granny is worried, not her papa. Goemon and Sasuke talk about Ebisumaru, not to him. Sasuke greets both old people politely.
- **Chapter 5:** Sasuke warns Masakado about Perry, not "Zururi".
- **Chapter 6:** Ebisumaru learns the Fart spell, not the "Aura spell", as its item card says. Fukurokuju offers a bonus for 80 hits, not a boss. Perry's taunts at the bridge, two toilet-door jokes and three other lines have their proper meaning.
- **Chapter 7:** a townswoman's clue to the face puzzle was lost: Daifuku used his daughter's face as a key. Two lines about the giant weapon's head are corrected.
- **McGuinness's scene:** a third toilet-door joke is corrected.

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte.

The packaged ROM was started in the emulator and played to the opening trial. McGuinness's nameplate, his three corrected lines and the face puzzle clue were seen in the dialogue box, staged in the courtroom instead of their own scenes. The other corrected lines were checked as data only.

RC9 has not been tried on a real DS. [Status](status.md) lists what has not been seen in the game.
