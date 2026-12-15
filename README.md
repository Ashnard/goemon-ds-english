# Goemon DS English translation preview (Beta 2)

Open `build/goemon-court.nds` (the Beta 2 snapshot is archived with its matching patch in `build/beta2/`; Beta 1 remains in `build/beta1/`) in a Nintendo DS emulator. The xdelta patch is for a clean A5EJ dump with SHA-1 `a90e1c3491a3120567385245fdb7302c9866fcd4`. Use either the existing test ROM or apply the patch once to your clean dump; reapplying it to the clean dump matches the current Beta 2 build SHA-1 `edfd834502310156a25973fe142a1f11bda314d5`. See [Beta 2 notes and screenshots](docs/beta2.md).

## Find the translated scenes

1. Press Start at the title. Choose an empty slot marked NEW GAME and press A.
2. Confirm the new-game prompt with A, selecting YES with Left/Right if needed.
3. Once the illustrated storybook appears, press Start to skip it. Advance the chapter card with A.
4. At the courthouse, use A to advance through the verdict and arrest. After “Case closed!” the jail scene continues in English: Ebisumaru and Goemon talk, Yae rescues them, and the story continues through Horohoro Temple, the fake Goemon gang, Tokutaro, the talisman errand and Kensuke's shop/menu with Yes/No choices (scripts `ss_demo_a1_n1.dat` through `ss_demo_a1_n11.dat`).

The patch covers every main-story script from Chapter 1 through Chapter 8, the ending and Goemon 12, eight regional shop scripts, tutorial hints, travel prompts, Hagure Town interior NPCs, Chapter 2 Tengu-town NPCs and Chapter 3 Hakone NPCs. It also translates the title screen logo and menu plaques, file-select labels, sound options, pause menu, controls/help guides, equipment labels, location signs, file-screen route maps and boss cards. It includes 3,007 text segments, 56 Yes/No-style menus, 130 speaker labels and 3,749 interface tile ranges. The three mystery labels retain their original question marks. See [project status](docs/status.md) for testing and remaining work.

The illustrated prologue/storybook, chapter cards, remaining later town NPC scripts, some graphics/props and the credits still need translation. A small sliver of the wider English OPTIONS label remains visible between the title's options sub-plaques. This is a partial build.

## Rebuild from the project root

Use Python 3.14 with ndspy installed. Keep the clean file at `rom/goemon.nds`.

```powershell
python -X utf8 tools/check.py
python -X utf8 tools/pages.py ss_demo_a1_n1.dat
python -X utf8 tools/fit.py
python -X utf8 tools/build.py
python -X utf8 tools/verify.py
```

The tables in `translation/` use hexadecimal file offsets. Edit `court.tsv` for both hearings, `dialogue.tsv` for other pages, `menus.tsv` for choice blocks and `plates.tsv` for the additional portrait graphics. Vertical bars separate lines or options. Keep to three lines of 20 characters or fewer. Leave space at the end of the third line for the advance icon. Check byte budgets with `tools/fit.py`.

Interface and title graphics are compiled from `interface.tsv`, `controls.tsv`, `guides.tsv`, `bosses.tsv`, `locations.tsv`, `stations.tsv`, `gear.tsv` and `title.txt` by `tools/interface.py` and `tools/stations.py`. `tools/verify.py` reads back all 3,749 interface tile ranges along with the text and speaker labels.

## Manually edit nameplates

`nameplates/` holds the original nameplate graphics from the clean Japanese dump (`rom/goemon.nds`) as PNGs with a consistent 72x16 canvas (the maximum nameplate size), named after the speaker in plain text. The 102 unique original images cover all 130 speaker layouts. Identical repeated nameplates share one PNG, so editing it updates every copy that reuses the same original image (`Yae.png` covers both scenes, `Guest.png` covers all eight). Same-name labels with different artwork or size get a parenthesized number (`Sasuke (2).png`, `Bath Clerk (2).png`, `Local (2).png`, `Girl (2).png`, `Porter (2).png`). `nameplates/manifest.tsv` records each file's name, width, piece widths and every offset group that uses it. The plate is anchored at the top-left and the rest of the 72x16 canvas is transparent padding.

Edit any PNG in `nameplates/`, then reinsert it:

```powershell
python -X utf8 tools/nameplates.py import
```

This writes the images as overrides in `translation/plate_overrides.json`, patches `build/goemon-court.nds`, and is honored by `tools/build.py` and `tools/verify.py`. To refresh the original-graphics folder from the clean dump, run `python -X utf8 tools/nameplates.py export --rom rom/goemon.nds` (the default). To export the current translated graphics instead, pass `--rom build/goemon-court.nds`. The six Hyottoko brothers share one piece; keep their shared half identical if editing it.

## Manually edit other text graphics

`graphics/` contains editable original graphics for the other text-bearing assets, all with consistent per-section canvases and plain-text filenames, deduplicated so identical graphics share one PNG. Repeated names with distinct artwork use a parenthesized number such as `IMPACT (2).png`. `graphics/manifest.tsv` records each file's section, size and every occurrence it maps to.

| Folder | Unique PNGs | Canvas | Contents |
|---|---:|---|---|
| `interface/` | 61 | 192x48 | Title plaques, file-select labels, pause/option/sound/game-over labels, tabs, slots |
| `controls/` | 2 | 256x192 | Controls guide and Impact Controls screen |
| `guides/` | 5 | 256x192 | Five linear guide screens (Sound Test, Minigames, Send, Boss Battles, Impact Battles) |
| `stations/` | 7 | 256x192 | File-screen route maps |
| `gear/` | 39 | 64x64 | Equipment/item icons with their labels |
| `bosses/` | 14 | 64x64 | Boss cards |
| `locations/` | 96 | 61x132 | Vertical location signs |
| `title/` | 1 | 256x192 | Full title background/logo |

The five guide screens in the linear guide table are exported; the hero-select guide screen (`env_cs.dat`, guide 5) is not decoded by this export and stays original.

Edit any PNG, then reinsert it:

```powershell
python -X utf8 tools/textgraphics.py import
```

This writes `translation/graphic_overrides.json`, rebuilds `build/goemon-court.nds`, and is honored by `tools/build.py` and `tools/verify.py`. Refresh the folder from the clean dump with `python -X utf8 tools/textgraphics.py export`.

Run `python tools/plate_sheet.py` with Pillow installed to compare the original and rebuilt sprites in `work/bank0.png` through `work/bank3.png`. The optional `python tools/preview_scene.py` stages samples in a separate QA ROM at `work/preview-scene.nds`.

The opening and jail scene can be replayed with `tools/routes/court-read.txt`. For QA only, `python tools/revisit.py` creates a temporary image at `work/revisit.nds` that substitutes the later hearing at the first trial. This shortcut is excluded from the patch. For both runs, use the headless DeSmuME runner `emu.py` with the route, `--smoke` and screenshots every 20 frames. With Pillow installed, `python tools/frames.py <capture-dirs>` matches visible text against `translation/court.tsv` and `translation/dialogue.tsv`; add `--files ss_demo_a1_n1.dat` while only the courtroom and jail scene have emulator captures. `docs/re/scripts.md` records the story-script record format and the fixed-budget rule.
