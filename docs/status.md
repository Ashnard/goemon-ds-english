# Status

The current release is release candidate 5 (RC5). Checksums, screenshots and evidence are in [rc5.md](rc5.md). The storybook text that was hidden by the pictures on its pages is fixed since RC5, and so are the location signs cut off by the dialogue box. Both will be in the next release.

## Translated

| Area | Amount |
| --- | ---: |
| Dialogue, storybook and system text | 3,765 pages |
| Choice menus | 74 |
| Speaker nameplates | 130 |
| Location and town signs | 96 + 7 |
| Item cards | 40 |
| Boss cards | 14 |
| End-credit pages | 24 |

The dialogue breaks down as follows:

| Scripts | Pages | Menus |
|---|---:|---:|
| Chapter 1 story and both hearings | 204 | 1 |
| Chapter 2 story | 198 | 4 |
| Chapter 3 story | 314 | 3 |
| Chapters 4–8, ending and Goemon 12 | 1,224 | 6 |
| Chapter 1–3 town and early NPCs | 560 | 11 |
| Chapter 4–7 towns | 496 | 12 |
| Regional shops, inns and baths | 368 | 24 |
| Dojo, extra NPCs and Plasma | 105 | 6 |
| Storybook, recaps and epilogue | 157 | 0 |
| Help, travel, save and system text | 139 | 7 |
| **Total** | **3,765** | **74** |

Text graphics are also done: title, menus, guides, route maps, chapter cards, the clear banner, the boss gauge, map seals and the pottery minigame.

## Checked

- Every translated range is read back by `tools/verify.py`, which also confirms nothing else in the ROM changed.
- Seen in the emulator: title, file select, pause menu, controls, title submenus, sound options, minigame menu, GAME OVER, opening trial and jail, all storybook pages, all eight chapter cards, the clear banner, a pottery round and the end credits.
- Every text graphic was compared with its Japanese original.

## Still to check

- A normal playthrough. Most story and NPC pages have been checked as data, not in play. That includes the quiz branches and the shop menu in `ss_demo_a1_n11.dat`.
- Graphics seen only as rendered images: pottery rank titles, clay choice and rules, GREAT and GOOD stamps, the IMPACT and SPACE MANBOW plaques, the title's BOSS, IMPACT and TEST planks, BOSS label on the health gauge, town signs, most nameplates, item, boss and minigame cards, every guide screen except PLAY MINIGAMES, and the Impact controls.
- Plasma's festival clue (`ss_purazuma.dat` at 18A8).
- Real hardware.

## Known gaps

- Architectural signs in the scenery and the officer's handheld prop are still in Japanese.
- On the title's Minigames and Options submenus, a sliver of the plaque behind shows between the two sub-plaques. The original has the same flaw.
- Some rare glyph readings, names and short job titles are provisional.
- Three nameplates read only question marks and are unchanged.
- Unused test scripts and stray control-like runs in `ss_eneb04`/`05` were left alone.
