# Goemon DS (A5EJ)

## Current build — Beta 1

Beta 2 is archived in `build/beta2/goemon-court.nds` and `build/beta2/goemon-court.xdelta`; the same files are in `build/`. The Beta 2 ROM has SHA-1 `edfd834502310156a25973fe142a1f11bda314d5`. The matching 163,756-byte xdelta has SHA-1 `ab324c46d8a04ea81552c35580b3c81ec8f6ffa9`, applies to the clean A5EJ dump and reapplies byte-identically; patch audit passed. Beta 1 remains archived in `build/beta1/` (SHA-1 `63f7e6a64a34f190df6292343b1bc7b931932b1e`). The earlier build (`b694c8320d5f355cf97e04ee9cf54166b0605a8c`, before the interface graphics pass) is archived in `build/before-ui/`; earlier builds are in `build/before-review/` and `build/demo/`. Screenshots for Beta 2 are in `docs/beta2.md`. The earlier build (`b694c8320d5f355cf97e04ee9cf54166b0605a8c`, before the interface graphics pass) is archived in `build/before-ui/`; earlier builds are in `build/before-review/` and `build/demo/`.

| Script group | English segments | Yes/No menus |
|---|---:|---:|
| Both hearings and other Chapter 1 story scripts | 204 | 1 |
| Chapter 2 story scripts | 198 | 4 |
| Eight regional shops, inns and baths | 368 | 24 |
| Help and controls | 19 | 0 |
| Palanquin travel and save prompts | 18 | 5 |
| Early NPCs in cha1_n0, horohoro1_n0, huro1_n1, tabe1_n0 and town1_n0 | 50 | 1 |
| System and interface text in ss_create_font.dat | 102 | 2 |
| Early Chapter 3 story scripts (a3_n1, n2, n5, n6, n8, n12) | 86 | 2 |
| Hagure Town interior NPCs (town1_n1–n4) | 183 | 6 |
| Chapter 2 town NPCs (town2_n0–n4 and town2_in) | 199 | 2 |
| Remaining Chapter 3 story scripts (a3_n4, n7, n9, n11, n13) | 228 | 1 |
| Chapter 3 Hakone NPCs (town3_in and town3_n1–n5) | 128 | 2 |
| Chapters 4–8, ending and goe12 story scripts | 1224 | 6 |
| **Total** | **3007** | **56** |

Rechecked the source glyph limit against the 1,500-entry Japanese table. This recovered the initial gray-block hint glyph. All translated files passed the script coverage and byte checks. The 130 English speaker layouts use 222 distinct tile ranges. Three question-mark labels remain unchanged. Some minor character readings and short job titles are provisional. The 16-pixel labels are particularly tight.

### Beta 2: Chapters 4–8, ending and goe12

The remaining 50 story scripts (`ss_demo_a4_*` through `ss_demo_a8_*`, `ss_demo_ending.dat`, and `ss_demo_goe12.dat`) were translated, adding 1,224 pages and six choice menus. One nested overlapping false-positive cluster in `ss_demo_a4_n13.dat` was removed because it sits inside the parent page span. `tools/fit.py` reports 2,954 dialogue pages and 56 menus with 0 problems; `tools/build.py` and `tools/verify.py` report 3,007 pages, 56 menus, 130 plates, 76 glyphs and no unexpected writes. Fresh Beta 2 emulator captures in `work/qa/beta2-*` passed cold-boot smoke and produced the screenshots in `docs/beta2.md`. The Beta 2 xdelta was generated with `-B 134217728 -N`, reapplies byte-identically and passes `patchaudit.py`. The new pages remain byte-verified and need normal in-game progression QA.

### Chapter 3 completion: story scripts and Hakone NPCs

`translation/dialogue.tsv` adds 356 pages across the remaining Chapter 3 story scripts (`ss_demo_a3_n4.dat`, `n7`, `n9`, `n11`, `n13`; 228 pages and one choice block in a3_n13) and the six Hakone town NPC scripts (`ss_npc_town3_n1.dat`–`n5` and `ss_npc_town3_in.dat`; 128 pages with two choice blocks, `Yes|No` and `T|F`). `translation/menus.tsv` now has 50 menu blocks. All 1,730 dialogue pages and 50 menus pass `tools/fit.py`; `tools/build.py` and `tools/verify.py` report 1,783 pages, 50 menus, 130 plates, 76 glyphs and no unexpected writes. The build passed a cold-boot smoke in `work/qa/ch3-full-smoke`; the xdelta (made with `-B 134217728 -N` so the relocated font copies from the clean dump) round-trips byte-identically and passes `patchaudit.py`. The new Chapter 3 pages are byte-verified and still need normal in-game progression QA.

### Hagure Town interiors and Chapter 2 town NPCs

`translation/dialogue.tsv` adds 382 pages across the ten previously untouched interior/town NPC scripts: Hagure Town interiors `ss_npc_town1_n1.dat` through `ss_npc_town1_n4.dat` (183 pages, 6 menu blocks) and the Chapter 2 Tengu-town scripts `ss_npc_town2_n0.dat`, `n1`, `n2`, `n3`, `n4` and `ss_npc_town2_in.dat` (199 pages, 2 menu blocks). `translation/menus.tsv` adds 6 Yes/No blocks in town1_n1/n3/n4 and two blocks in town2_n0 (one Yes/No and one T|F). All 1,374 dialogue pages and 47 menus pass `tools/fit.py`; `tools/build.py` and `tools/verify.py` report 1,427 pages, 47 menus, 130 plates, 76 glyphs and no unexpected writes. The build passed a cold-boot smoke in `work/qa/town-npc-smoke`; the xdelta round-trip and patch audit passed. These new pages are byte-verified and still need normal in-game progression QA.

### Chapter 3 dialogue batch

`translation/dialogue.tsv` adds 86 pages across `ss_demo_a3_n1.dat`, `ss_demo_a3_n2.dat`, `ss_demo_a3_n5.dat`, `ss_demo_a3_n6.dat`, `ss_demo_a3_n8.dat` and `ss_demo_a3_n12.dat` (the Hakone pass seller, boar/peach scene, Kamohei and Negisaku's dropped cargo, village gate guards and the dojo encounter). `translation/menus.tsv` adds the two Yes/No blocks at 0x085E–0x0888 and 0x0B22–0x0B4C in `ss_demo_a3_n2.dat`. All 992 dialogue pages and 39 menus pass `tools/fit.py`; `tools/build.py` and `tools/verify.py` report 1045 pages, 39 menus, 130 plates, 76 glyphs and no unexpected writes. The new build passed a cold-boot smoke in `work/qa/a3-smoke`, and the xdelta round-trip plus patch audit passed. The new pages have byte-level verification; normal in-game progression to them has not yet been visually QA'd.

### Latest interface and graphics pass

`tools/interface.py` and `tools/stations.py` now compile the English interface into the game's original 4bpp tiles and tile maps without moving data: the title logo and subtitle (`title.txt`), title menu plaques, file-select labels and slots, sound options, pause menu, controls/help guides, equipment labels, location signs, file-screen route maps, boss cards and the minigames guide. Inputs are `translation/interface.tsv` (62 layouts), `controls.tsv`, `guides.tsv` (6), `bosses.tsv` (14), `locations.tsv` (96), `stations.tsv` (60) and `gear.tsv` (40). The 3,749 interface tile ranges are read back by `tools/verify.py`; full verification reports 959 pages, 37 menus, 130 plates, 76 glyphs and no unexpected writes. The build is reproducible byte for byte from the clean dump.

Beta 1 was QA'd in DeSmuME with fresh cold-boot runs and `--smoke` on the final ROM:

- `work/qa/beta1-title`: title route; title logo/subtitle, START/MINIGAMES/BOSS + IMPACT/OPTIONS plaques, Sound Options list and the new `-`/`+` volume marks render in English.
- `work/qa/beta1-files`: file screen; FILE 1–3, NEW GAME, ERASE, COPY, the file prompt and YES/NO confirmation.
- `work/qa/beta1-minigames`: PLAY MINIGAMES guide, QUARTH boss card, EXIT.
- `work/qa/beta1-ui`: full UI route; file screen, pause menu (SAVE/ITEMS/MAP/HELP/TITLE), TUNNEL/NO GEAR/NO ITEM and the controls guide.
- `work/qa/beta1-story`: `tools/routes/court-read.txt`; opening trial, jail scene and Yae's arrival.

The visual frames match the earlier `interface-final` and `mini2` QA captures where they overlap. The xdelta was decoded back onto the clean dump and matched the Beta 1 ROM SHA-1; `patchaudit.py` reported no original data in the patch. Known cosmetic issue: on the title's options submenu, a sliver of the wider English OPTIONS plaque label remains visible in the gap between the two sub-plaques (the original Japanese layout leaves a character in the same spot). The storybook, chapter cards, most town/NPC dialogue, later chapters, ending and credits still need translation. Normal progression through a1_n2–a1_n11, the a1_n11 shop Yes/No menu in normal play, later chapters, hardware and the remaining Japanese graphics are still untested or untranslated.

All 130 speaker nameplate layouts' original graphics from the clean dump were exported for manual editing to `nameplates/` as 102 unique 72x16 PNGs with plain-text speaker filenames; identical repeats share one image so an edit applies to every copy, and `manifest.tsv` maps each image to all of its offset groups. `tools/nameplates.py import` reinserts edited PNGs via `translation/plate_overrides.json`; `tools/build.py` and `tools/verify.py` use the overrides. Reimporting the original PNGs into a copy of Beta 1 made `env_sub_chara.dat` match the clean dump exactly; exporting the translated graphics is still available with `--rom build/goemon-court.nds`, and the unchanged translated roundtrip reproduces Beta 1 SHA-1 `63f7e6a64a34f190df6292343b1bc7b931932b1e`.

`graphics/` now contains 225 editable original PNGs covering the other translated text graphics: 61 interface labels/slots (192x48), 2 controls screens and 5 linear guide screens (256x192), 7 route maps (256x192), 39 gear icons and 14 boss cards (64x64), 96 location signs (61x132) and the 256x192 title screen. Identical graphics are shared and `graphics/manifest.tsv` lists all occurrences. `tools/textgraphics.py import` encodes edits into `translation/graphic_overrides.json`; `tools/interface.py` skips overridden sections so the reimported original graphics reproduce the clean ROM exactly in those sections. The hero-select guide screen in `env_cs.dat` is the one exported-table screen not decoded by the exporter.

## Historical notes for earlier builds

DeSmuME started a new game on the previous release build and reached Yae in jail (`work/qa/review-final`). A separate staged ROM showed sample names, the pottery retry prompt, a shop description and a tutorial hint (`work/qa/review-staged`). Staging borrows courtroom portraits and does not test purchase, save, travel or branching behavior.

Run `python -X utf8 tools/check.py` from the root with Python 3.14 and ndspy. It verifies rom.sha1, compares an unchanged rebuild byte for byte and regenerates work/candidates.tsv. DeSmuME qa-3 passed the original ROM selfcheck including Start input and Lua. See work/qa/setup/start/final.png.

The survey scans ss_ files for aligned count/03 records followed by little-endian glyph IDs. 01 60 nn 00 before a run and 00 61 after it indicate a reading. There are 24,088 matches including readings, tests and possible false positives. The original story glyphs are 16x16 with four tiles per glyph; 38 narrow/special entries exist in the original font. New English glyphs use 8x16 two-tile cells. `tools/pages.py` decodes chapter-1 page clusters and `docs/re/scripts.md` records the record format and budget rule. The 14 original drafts in translation/a1_n0.tsv are reference material.

## English rendering milestone

The approved test uses the earlier-in-game trial at 15B2–1BF0, separate from the 14-entry draft above. See docs/fonts.md for the mixed-width table. Local Git identity is unset.

The first experiment stopped advancing after 16 single-character text runs. The working build uses at most four text runs per page, with one-tick pauses to fill unused space. This changes timing slightly while preserving every page boundary. Do not generalize the approach to longer text without checking script branches.

## Full courtroom sequence

The 53 pages cover all 27 opening trial segments and 26 later hearing segments in ss_demo_a1_n0.dat. The two functions occupy 0x12b8–0x28bc and 0x13c–0x12b6 (end exclusive). tools/verify.py walks both instruction streams, requires all original text runs to fall within translated spans, reads back English and checks every changed range. See docs/re/graphics.md for the nameplates and location marker.

## Chapter 1 story expansion

The pending story scripts were reviewed and extended. `translation/dialogue.tsv` now adds 151 pages across `ss_demo_a1_n1.dat` through `ss_demo_a1_n11.dat`: jail escape, Yae's weapons and Tengu mask, arriving at Horohoro Temple, Suzu, the fake Goemon gang, the monster/talisman errand, Tokutaro's Power Glove and Kensuke's Super Koban shop scene, plus 42 pages in `ss_demo_a2_n1.dat`, `ss_demo_a2_n2.dat` and `ss_demo_a2_n8.dat` (Tengu Rock road, villagers, the Goemon Impact/save-prompt scene and the Impact Controller). `translation/menus.tsv` replaces the two shop choice labels and the save prompt with `Yes|No`; the replacement keeps each original menu block length (Yes is one glyph longer than はい and No one shorter than いいえ) and leaves every control record untouched. `tools/build.py` applies the TSV files, preserves op7 speed commands (including pages with two speed commands) at the end of each span, fills remaining bytes with pauses, and validates every line. `tools/verify.py` reads back all 246 pages and 2 menus, requires every detected text run in each translated file to belong to a page or menu, and confirms no writes outside allowed ranges. `tools/fit.py` reports over-budget rows before building. No new font glyphs were needed: the existing 76-glyph alphabet covers all new text.

The matching build and xdelta reapplication SHA-1 is 4b747b549c0f2060ef55a4d1717062ccc7b6f9cb. Yae and the other Chapter 1 speaker nameplates were verified in work/qa/yae_fixed/f013180.png. The Suzu 16px nameplate now uses mixed-case condensed lettering (capital S, lowercase u/z x-height) matching the other labels; verified in work/qa/suzu_fixed/f006740.png. The Chapter 1 speaker nameplates were also translated in `tools/plates.py`: Yae, Tokutaro, Omitsu, Omitsu's Father, Horohoro Monk and Mr. Goemon (plus the existing court five). Longer names fall back to tight 5px or condensed mixed-case spacing within the original sprite widths. The bank still has a large set of generic NPC/shop/enemy speaker labels not used in the translated scripts; those stay Japanese pending a wider sweep. The new patch takes the clean ROM as input and reapplies byte-identically. The previous courtroom-only demo is archived under build/demo.

DeSmuME QA used tools/routes/court-read.txt on the final build in work/qa/final. The main run starts a new game and covers the opening trial and the jail/escape scene up to Yae's arrival; `python tools/frames.py work/qa/final work/qa/a1n1full work/qa/revisit3 work/qa/witness work/qa/arrest work/qa/supplement --files ss_demo_a1_n1.dat` checks all 64 pages reached by those routes plus the later-hearing captures (the later hearing is also reachable through `work/revisit.nds`). The final cold-boot smoke run passed, and the final shop/menu build passed a 900-frame cold-boot smoke in work/qa/smoke_n11; frame matches for the unchanged court/jail files are recorded in work/qa/coverage.txt. `work/qa/a1n1full` supplies the last three jail-scene frames and runs past the last line into the underground passage. The a1_n2–n11 additions are verified by build/verify byte checks only; normal progression to them, the a1_n11 shop/menu Yes/No rendering in-game, storybook, props, chapter graphics, NPC/town/shop dialogue outside a1_n11, later chapters, ending, credits and hardware remain untested or untranslated. QA ROM staging of a1_n11 into other scene slots did not execute the shop event (it skipped to gameplay), so the menu block is statically verified until normal progression reaches it.
