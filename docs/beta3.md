# Goemon DS English translation — Beta 3 preview

The preview adds 758 segments and 18 choice blocks to [Beta 2](beta2.md). Towns 4–7 account for 496 segments, the dojo, extra NPCs and Plasma for 105, and the illustrated narration for 157. The build reads back 3,765 segments, 74 choice blocks, 130 nameplates, 76 glyphs and 3,904 graphics ranges with no unexpected writes.

## Reproduce the patch

Apply the 185,547-byte xdelta in `build/beta3-preview/` once to a clean A5EJ dump. The patch passed the local patch audit and a byte-for-byte comparison after reapplication.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-court.xdelta | `a372df8ee7e419ce06aea982859a363c300ca5ab` |
| goemon-court.nds | `4523ec17871d9dca72600796dcd2a66c0efd3f1e` |

## Editorial pass

The English review covered all eight chapters, the ending and Goemon 12. Suspect readings were checked against the Japanese. Perry's name now matches his nameplate throughout. Ebisu is distinguished from Ebisumaru. The ending clarifies who promised to help Perry, and Goemon answers the promised gift with “I won't hold my breath!” Some rare glyphs and names remain provisional. Plasma's festival clue at 18A8 deserves a gameplay check.

The dialogue window reserves two cells for the advance icon. The build now limits the third line to 18 characters. The ship and walking quizzes use True/False and Yes/No to preserve option order without abbreviating names. The yen and poet/artist answers use fixed-width space padding to fill their original text records. Preserve these spaces when editing.

## DeSmuME captures

New Game shows the opening book and the first card with the two translated production credits. The narrator reads down the right page first. The English narration is condensed for this vertical layout.

![Chapter 1 card](screenshots/beta3-card.png)

For Chapters 2–8, `python tools/book_preview.py 2` through `8` point New Game to the corresponding area recap in a separate QA image. Run the resulting `work/bookN.nds` with `tools/routes/storybook.txt` through frame 3664. The captures below show frame 3500 of each test. The shortcut does not advance game progress.

| Chapter | Chapter |
| --- | --- |
| ![Chapter 1](screenshots/beta3-book1.png) | ![Chapter 2](screenshots/beta3-book2.png) |
| ![Chapter 3](screenshots/beta3-book3.png) | ![Chapter 4](screenshots/beta3-book4.png) |
| ![Chapter 5](screenshots/beta3-book5.png) | ![Chapter 6](screenshots/beta3-book6.png) |
| ![Chapter 7](screenshots/beta3-book7.png) | ![Chapter 8](screenshots/beta3-book8.png) |

## Dialogue rendering

`python tools/story_preview.py` creates a QA image at `work/story-sample.nds`. Add `side` for `work/story-side.nds`. Run each with `tools/routes/court-read.txt`, capturing every 30 frames through frame 9000 or 7900 respectively in `work/qa/story-sample` or `work/qa/story-side`. Repeat the generator command with `--check` to compare glyph pixels against the current tables.

All 10 story samples and seven side samples matched. The test substitutes a common courtroom portrait and background. It checks one page per chapter, the ending, Goemon 12, each later town and all three side scripts.

![Staged Chapter 7 dialogue](screenshots/beta3-perry.png) ![Staged Plasma clue](screenshots/beta3-plasma.png)

## Remaining checks

Play through the original scenes and quiz branches, inspect the full narration and confirm sprite ordering on chapter cards 2–8. Those titles were inferred from shared tile order. This pass did not cover hardware, all decorative graphics, the hero-select guide or end credits. The title OPTIONS overlap remains. Unused test scripts and isolated control-like runs in ss_eneb04/05 were left alone.
