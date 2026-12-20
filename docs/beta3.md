# Goemon DS English translation — Beta 3 preview

The preview adds 758 segments and 18 choice blocks to [Beta 2](beta2.md). Towns 4–7 account for 496 segments, the dojo, extra NPCs and Plasma for 105, and the illustrated narration for 157. The build reads back 3,765 segments, 74 choice blocks, 130 nameplates, 76 glyphs, 3,850 interface graphics ranges, 24 credit-page ranges, 8 ARM9 layout ranges, 60 pottery ranges and 18 HUD ranges with no unexpected writes.

## Reproduce the patch

Apply the 238,157-byte xdelta in `build/beta3-preview/` once to a clean A5EJ dump. The patch passed the local patch audit and a byte-for-byte comparison after reapplication.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-court.xdelta | `2c62ffcb326b2f421fee1263d024c69c9d415d9a` |
| goemon-court.nds | `5b9581d644c9c30b52e1f36a1b10159bb50559ec` |

## Replacement text graphics fonts

Text graphics are rendered from the pixel TTF fonts in `fonts/` by `tools/fontrender.py`. GrapeSoda is the primary display face for headings, plaques and large labels; Comicoro is the fallback when GrapeSoda cannot fit a larger box; Microserif at 10 px is used for small label boxes, including the station route-map labels. The renderer places text with inner padding in controls and guide screens so key boxes and headings no longer touch or overlap their borders, and the title subtitle fits the full width. Outlines now draw black borders around both the outer and inner (enclosed-counter) edges of glyphs, so letters such as A and p keep consistent borders. The scrolling end-credit columns and `THE END` card use the same font renderer. GrapeSoda is the selected chapter-card main font at its recommended 16 px size. The ordinal top labels (`1st Chapter`–`7th Chapter`, `Final Chapter`) render **every character at double size (32 px)**: each unique ordinal prefix occupies the left 64 px label window and the shared `Chapter` suffix spans the two right windows of the full three-window 192 px label line. The second-screen red title lines use double-size GrapeSoda 32 px where they fit (`TENGU CULT`, `HIDE AND SEEK`, `GREAT TENGU` and `GENERAL PERRY` fall back to regular 16 px because of the 64-cell / 1024-tile card budget); both production-credit lines use Comicoro 16 px. The actual-game emulator comparison of the previous 16 px title lines vs the new double-where-it-fits title lines is `work/chapter-cards-actual-16title-vs-32title.png`; the earlier mixed vs all-32 px top-label comparison remains `work/chapter-cards-actual-current-vs-all32.png`. `work/chapter-fonts-comparison.png` compares all 30 fonts in `fonts/` at their recommended pixel-perfect sizes using these chapter-card parameters and the inner/outer black outline. The current emulator captures of the eight chapter cards and four sample credit pages are in `docs/screenshots/beta3-cards1-4.png`, `beta3-cards5-8.png` and `beta3-credits.png`.

## Chapter cards and end credits

The chapter cards now compile their titles against the real ARM9 row tables. Chapter 1 stays `GOEMON` / `RETURNS?`; the other cards are `RAID` / `TENGU CULT`, `CAPTIVE` / `SISTER`, `FESTIVAL` / `MYSTERY`, `YAMATAI` / `MASAKADO`, `LUCKY GODS` / `HIDE AND SEEK`, `GREAT TENGU` / `GENERAL PERRY` and `DUEL` / `EDO CASTLE`. The top labels are `1st Chapter`–`7th Chapter` and `Final Chapter`, rendered entirely at double size (32 px) in GrapeSoda by `tools/cardlabels.py`: each row points at its ordinal prefix sprite in the left window and the two shared halves of the `Chapter` suffix in the two right windows of the 192 px label line, and the ARM9 label-origin instruction is patched for centring. Both production-credit lines use Comicoro. All eight cards were captured in DeSmuME through the QA chapter poke (`work/qa/cardlabel1`–`cardlabel8`); the sprite order, two-line titles, ordinal top labels and Comicoro credit lines are correct.

![Chapters 1–4](screenshots/beta3-cards1-4.png)
![Chapters 5–8](screenshots/beta3-cards5-8.png)

The end credits are compiled into the original `staffroll.dat` page sheets by `tools/credits.py`. The 23 non-blank scrolling pages (40–66) are redrawn as rotated English credit columns in reading order using the pixel TTF fonts via `tools/fontrender.py`, keeping the original page capacities, palette bank and shared blank pages (44, 49, 61 and 64); the standalone final descriptor (page 67) becomes a `THE END` card. Names follow the game's published English credits (for example Madoka Yamauchi, Takanori Mori, Fumiko Hino, Nobuhito Sue, Hideaki Shinkawa, Yasunori Matsumoto, Sanae Kobayashi and Utamaru Katsura), including the parenthetical credits `(SMC)`, `(Production Baobab)` and the official `(Moronzona)`, `(Oniba)`, `(Matryomecha)` spellings. The release ROM contains no warp code. QA used a separate image (`work/staffwarp2.nds`, regenerated from the current build) with the opening script opcode redirected to the credits and the chapter flags poked at `0x0210f216`; every scrolling page was captured in `work/qa/font-final-credits` and the scroll ends after `KONAMI CORPORATION` fades to black.

![End credits pages](screenshots/beta3-credits.png)

The final ROM passed a 900-frame cold-boot smoke (`work/qa/font-final-smoke`), and the title/options, file/station-map and minigames guide routes passed fresh emulator QA in `work/qa/font-final-title`, `work/qa/font-final-files` and `work/qa/font-final-minigames`. `tools/check.py`, `tools/fit.py`, `tools/build.py` and `tools/verify.py` pass; the xdelta reapplies byte-identically and passes `patchaudit.py`.

## Signs, pottery and clear banner

The location and town signs share one lettering style (`tools/signs.py`). The pottery minigame art is fully translated (`tools/pottery.py`), and `tools/hudart.py` covers the chapter-clear banner, the BOSS gauge label and the IN/OUT map seals. Emulator captures reached through `tools/scene_warp.py` confirmed START, BEGIN, RUB!, the FAIL stamp and retry prompt, the clear banner with numbers 1 and 7, and the IN OUT seal. The rank titles, the GREAT and GOOD stamps, the BOSS label and the town signs have only been checked as rendered sheets.

![Clear banner, map seal and pottery](screenshots/beta3-signs-pottery.png)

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

Normal progression and visual QA of the newly translated story and NPC pages, live quiz branches and the full narration still need a playthrough. Architectural signs and the officer's handheld prop remain separate Japanese graphics. The hero-select guide screen (`env_cs.dat`, guide 5) is compiled into the build and its original screen is now exported as `graphics/guides/CHOOSE A HERO.png` by `tools/textgraphics.py`, but it was not reached in normal emulator play; the title OPTIONS overlap also remains. Hardware was not tested. Unused test scripts and isolated control-like runs in ss_eneb04/05 were left alone.
