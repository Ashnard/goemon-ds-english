# Goemon DS English translation — Beta 3 preview

Play `build/goemon-court.nds` in a DS emulator or apply `build/goemon-court.xdelta` to a clean A5EJ dump with SHA-1 `a90e1c3491a3120567385245fdb7302c9866fcd4`. The [preview notes](docs/beta3.md) include checksums, screenshots and test coverage. Beta 2 remains in `build/beta2/` and its sources are tagged `beta2`.

## Find the translated scenes

1. Press Start at the title. Choose an empty slot marked NEW GAME and press A.
2. Confirm the new-game prompt with A, selecting YES with Left/Right if needed.
3. Watch the illustrated opening. Read the columns from top to bottom, starting on the right. Press Start to skip to the chapter card and A to advance.
4. At the courthouse, use A to advance through the verdict and arrest. After “Case closed!” the jail scene continues in English: Ebisumaru and Goemon talk, Yae rescues them, and the story continues through Horohoro Temple, the fake Goemon gang, Tokutaro, the talisman errand and Kensuke's shop/menu with Yes/No choices (scripts `ss_demo_a1_n1.dat` through `ss_demo_a1_n11.dat`).

The preview covers 3,765 text segments, 74 choice blocks, 130 speaker labels, 3,850 interface graphics ranges, 24 credit-page ranges and 4 chapter-card layouts. It includes Chapters 1–8, the ending and Goemon 12, regional shops and travel, all identified town scripts, the dojo, Plasma, the illustrated book, chapter cards and end credits.

Normal progression QA, live quiz branches, architectural signs, the officer's handheld prop, the hero-select guide in context and hardware remain to check. The OPTIONS plaque can show through the submenu. See [project status](docs/status.md).

## Rebuild from the project root

Use Python 3.14 with ndspy installed. Keep the clean file at `rom/goemon.nds`.

```powershell
python -X utf8 tools/check.py
python -X utf8 tools/pages.py ss_demo_a1_n1.dat
python -X utf8 tools/fit.py
python -X utf8 tools/build.py
python -X utf8 tools/verify.py
```

Translation tables use hexadecimal file offsets. Use `court.tsv` for hearings, `dialogue.tsv` for other text and `menus.tsv` for choices. Separate lines or options with vertical bars. Dialogue permits 20, 20 and 18 characters. In the vertical book a leading bar starts a fresh column. Preserve spaces in fixed-length quiz options.

The interface graphics come from the tables in `translation/`, `tools/interface.py` and `tools/stations.py` using the pixel TTF fonts in `fonts/` through `tools/fontrender.py` (GrapeSoda primary, Comicoro fallback, and 10 px Microserif for small labels). Chapter artwork and its two credits are compiled by `tools/storyart.py`, `tools/cardlayout.py` and `tools/cardcredits.py`; the scrolling end credits are compiled by `tools/credits.py`. Run `tools/verify.py` to check every translated range.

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
| `guides/` | 6 | 256x192 | All six guide screens (Sound Test, Choose a Hero, Minigames, Send, Boss Battles, Impact Battles) |
| `chapters/` | 28 | variable | 11 chapter-card labels (64x64), 16 title-line banners (height 32), and the 160x32 card credits image |
| `credits/` | 25 | 256x192 | Original scrolling end-credit pages (including the final card and shared blank page) |
| `stations/` | 7 | 256x192 | File-screen route maps |
| `gear/` | 39 | 64x64 | Equipment/item icons with their labels |
| `bosses/` | 14 | 64x64 | Boss cards |
| `locations/` | 96 | 61x132 | Vertical location signs |
| `title/` | 1 | 256x192 | Full title background/logo |

All six guide screens, including the hero-select screen (`env_cs.dat`, guide 5), are exported and editable. Chapter-card files use the translated label, title-line, or credit text in their filenames (for example `CHAPTER.png`, `GOEMON.png`, `Script Madoka Yamauchi - Goemon Production Committee.png`); the filename-safe `RETURNS_.png` corresponds to `RETURNS?`. The `credits/` PNGs are the original 256x192 end-credit page sheets named after their translated first column (blank pages collapse to `Blank.png`, and the standalone final card is `THE END.png`). The hero-select guide is compiled and its original screen exported, but it still needs an in-context emulator check.

Edit any PNG, then reinsert it:

```powershell
python -X utf8 tools/textgraphics.py import
```

This writes `translation/graphic_overrides.json`, rebuilds `build/goemon-court.nds`, and is honored by `tools/build.py` and `tools/verify.py`. Refresh the folder from the clean dump with `python -X utf8 tools/textgraphics.py export`.

Run `python tools/plate_sheet.py` with Pillow installed to compare the original and rebuilt sprites in `work/bank0.png` through `work/bank3.png`. The optional `python tools/preview_scene.py` stages samples in a separate QA ROM at `work/preview-scene.nds`.

The opening and jail scene can be replayed with `tools/routes/court-read.txt`. For QA only, `python tools/revisit.py` creates a temporary image at `work/revisit.nds` that substitutes the later hearing at the first trial. This shortcut is excluded from the patch. For both runs, use the headless DeSmuME runner `emu.py` with the route, `--smoke` and screenshots every 20 frames. With Pillow installed, `python tools/frames.py <capture-dirs>` matches visible text against `translation/court.tsv` and `translation/dialogue.tsv`; add `--files ss_demo_a1_n1.dat` while only the courtroom and jail scene have emulator captures. `docs/re/scripts.md` records the story-script record format and the fixed-budget rule.
