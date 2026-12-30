# Status

[Release candidate 15 (RC15)](rc15.md) builds on [RC14](rc14.md). DeSmuME comparisons cover Sound Options and the Play and Send menus. The Sound Test guide and the Impact and Space Manbow plaques were checked directly in the ROM graphics.

The working build has 96 horizontal location signs and seven horizontal town menu choices. All 96 location signs passed sprite reconstruction checks. DeSmuME showed COURT, JAIL and TUNNEL in gameplay. The [town warp](qa.md#town-maps) verified all seven town maps and their upper-right labels. Yui uses YUI NINJA VILLAGE on two lines. The Mitsuke label partly covers red map markers at the top edge. The separate town-selection menu was tested during the opening scene.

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
| Goemon Impact phone mails | 29 |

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
- Seen in the emulator: title, file select, pause menu, controls, title submenus, sound options, minigame menu, GAME OVER, opening trial and jail, all storybook pages, all eight chapter cards, the clear banner, a pottery round, the end credits, and the start of the first Goemon Impact battle (title card, Impact controls, controller, one mail, VS card, hit pop-ups and bomb warning).
- Every text graphic was compared with its Japanese original.

## Still to check

- A normal playthrough. Most story and NPC pages have been checked as data, not in play. That includes the quiz branches and the shop menu in `ss_demo_a1_n11.dat`.
- All 130 compact brush nameplates passed the staged DeSmuME pixel check. Kin'emon, Goemon, Ebisumaru and Yae were also checked in normal dialogue. Other portrait placements still need playtesting.
- Graphics seen only as rendered images: pottery rank titles and clay choice, GREAT and GOOD stamps, the IMPACT and SPACE MANBOW plaques, the title's BOSS, IMPACT and TEST planks, BOSS label on the health gauge, item, boss and minigame cards, every guide screen except PLAY MINIGAMES.
- Goemon Impact graphics seen only as rendered images: 28 of the 29 mails, the VICTORY and DEFEAT cards, some item pop-ups, and the release-date and time-trial screen (file 1089), whose place in the game is unknown.
- Plasma's festival clue (`ss_purazuma.dat` at 18A8).
- Real hardware. A build shortly before RC6 was tried on a DS; the storybook faults found there are fixed in RC6 but have only been rechecked in the emulator.

## Known gaps

- The two games sent to a second DS by SEND MINIGAMES (`mb/impact_sgn.srl`, `mb/quarth_sgn.srl`) are separate programs and are still in Japanese.
- On a real DS a white flash sometimes shows between dialogue lines. The cause is unknown. In the guard scene at the Yui gate the portrait once stayed the same when the speaker changed; the scene has not been replayed.
- Architectural signs in the scenery and the officer's handheld prop are still in Japanese.
- On the title's Minigames and Options submenus, a sliver of the plaque behind shows between the two sub-plaques. The original has the same flaw.
- Some rare glyph readings, names and short job titles are provisional.
- Three nameplates read only question marks and are unchanged.
- Unused test scripts and stray control-like runs in `ss_eneb04`/`05` were left alone.
