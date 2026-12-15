# Goemon DS English Translation — Beta 2

Beta 2 completes the main story translation: every story script from Chapter 1 through Chapter 8, the ending, and the Goemon 12 (`ss_demo_goe12.dat`) script are now in English. It also includes the regional shops, help/controls, Hagure Town interiors, Chapter 2 Tengu-town NPCs, Chapter 3 Hakone NPCs, and the translated interface/title graphics.

## Build files

- ROM: `build/beta2/goemon-court.nds` — SHA-1 `edfd834502310156a25973fe142a1f11bda314d5`
- Patch: `build/beta2/goemon-court.xdelta` — SHA-1 `ab324c46d8a04ea81552c35580b3c81ec8f6ffa9`
- Clean A5EJ dump: SHA-1 `a90e1c3491a3120567385245fdb7302c9866fcd4`

The same files are mirrored in `build/`. Reapplying the patch to the clean dump reproduces the Beta 2 ROM byte for byte, and `patchaudit.py` passes.

## What is translated in Beta 2

- All main-story dialogue scripts (`ss_demo_a1_n0` through `ss_demo_a8_*`), `ss_demo_ending.dat`, and `ss_demo_goe12.dat`
- 3,007 dialogue pages and 56 Yes/No-style menus
- 130 speaker nameplates and 3,749 interface tile ranges
- Regional shops, inns and baths; Palanquin travel/save prompts; tutorial hints
- Hagure Town interiors (`ss_npc_town1_n1`–`n4`), Chapter 2 Tengu-town NPCs (`ss_npc_town2_n0`–`n4`, `town2_in`), and Chapter 3 Hakone NPCs (`ss_npc_town3_n1`–`n5`, `town3_in`)
- Title logo/subtitle, title plaques, file-select labels, sound options, pause menu, controls/help guides, equipment labels, location signs, route maps, boss cards and the minigames guide

Still untranslated or unverified: the illustrated storybook (`ss_stage_demo.dat`), chapter cards, remaining later town NPCs (`town4`–`town7`, `ss_npc_extra`, `ss_dojo.dat`, `ss_purazuma.dat`), some separate graphics/props, ending credits, and hardware testing. Normal in-game visual QA of the newly added story/NPC pages is still pending; they are byte-verified by the build and `tools/verify.py`.

## Screenshots

Captured from the Beta 2 ROM in DeSmuME:

### Title screen

![Beta 2 title screen](screenshots/beta2-title.png)

### Sound options

![Beta 2 sound options](screenshots/beta2-sound-options.png)

### File select

![Beta 2 file select](screenshots/beta2-file-select.png)

### Minigames guide and boss card

![Beta 2 minigames guide](screenshots/beta2-minigames.png)

### Court hearing

![Beta 2 courtroom dialogue](screenshots/beta2-court.png)

### Jail scene

![Beta 2 jail scene](screenshots/beta2-jail.png)

### Controls help guide

![Beta 2 controls help](screenshots/beta2-controls.png)

### Pause menu

![Beta 2 pause menu](screenshots/beta2-pause-menu.png)

## Verification

- `tools/check.py`: clean ROM dump check and byte-identical rebuild
- `tools/fit.py`: 2,954 dialogue pages and 56 menus, 0 problems
- `tools/verify.py`: 3,007 pages, 56 menus, 130 plates, 76 glyphs, no unexpected writes
- Cold-boot smoke tests passed for title, file-select, minigames, story and UI routes
- xdelta round-trip matches the Beta 2 ROM SHA-1; `patchaudit.py` reports no original data carried
