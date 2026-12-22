# Release candidate 6

RC6 rebuilds the storybook so it reads like a book, and keeps location signs readable during dialogue. The rest of the text is the same as in [RC5](rc5.md).

## Files

The release is a patch, a playable ROM for testing, and a zip with only the patch and a readme. They are kept outside the repository. `python -X utf8 tools/release.py rc6` makes all of them.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-english-rc6.xdelta (284,811 bytes) | `5fc13a49458421ec73f4d27709d8b5a5697a8d2c` |
| goemon-ds-english-rc6.nds | `450d4ed5cd3dd077c84ce3ae62bf5337137f6d87` |

## Changes since RC5

- **Storybook layout:** the prologue, chapter recaps and ending are in horizontal lines, left page first. RC5 had one letter per row.
- **Storybook text:** the narration is fuller, now that whole sentences fit.
- **Storybook pictures:** text stays clear of the speakers' heads and the narrator.
- **Storybook timing:** the right page waits for the left one, and every page is typed to its last letter.
- **Location signs:** names on location and town signs fit above the dialogue box instead of being cut off.

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte. All 40 storybook page pairs were played in the emulator and read back with `tools/book_check.py`: each one shows its full text, and no right page starts early.

A build shortly before RC6 was tried on a real DS, which is where the timing and cut-text faults were found. The fixes have only been tested in the emulator. [Status](status.md) lists what has not been seen in the game.

## Storybook and signs

RC5 at the left and RC6 at the right of each pair.

![Storybook page and court sign in RC5 and RC6](screenshots/rc6-before-after.png)
