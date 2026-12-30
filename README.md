# Goemon DS English translation

An English translation of the Nintendo DS game *Ganbare Goemon: Tōkaidōchū Ōedo Tengurigaeshi no Maki* (A5EJ). **[Release candidate 14 (RC14)](docs/rc14.md)** smooths the lettering on the file selection screen, confirmation buttons and pause menu. All eight chapters, the ending, towns, shops, minigames, menus, text graphics and end credits are in English.

**En español:** la traducción al español latinoamericano está en la [rama `es-latam`](https://github.com/Ashnard/goemon-ds-english/tree/es-latam) ([descarga](https://github.com/Ashnard/goemon-ds-english/releases/tag/es-rc4)).

| Title screen | Storybook | Storybook dialogue | Chapter card |
| :---: | :---: | :---: | :---: |
| ![Title screen with a START plaque](docs/screenshots/title.png) | ![Storybook: A calm, sunny afternoon here in Hagure, a town in Great Edo.](docs/screenshots/storybook.png) | ![Ebisumaru in the storybook: Goemon, I went and bought this! It's tasty oden! Want some? Too bad, it's mine!](docs/screenshots/storybook-speaker.png) | ![1st Chapter: Goemon Returns?](docs/screenshots/chapter.png) |
| **Magistrate Kin'emon** | **Exploring** | **Controls and pause menu** | **Pottery minigame** |
| ![Kin'emon: You can't play dumb with me! These blossoms...](docs/screenshots/trial.png) | ![Tunnel map with its English sign and item slots](docs/screenshots/tunnel.png) | ![Controls list above the pause menu](docs/screenshots/controls.png) | ![Pottery wheel with the model board, tilt and speed gauges, DONE and REDO](docs/screenshots/pottery.png) |
| **Impact controls** | **Goemon Impact** | **Impact battle** | **Impact phone mail** |
| ![Tengu Rock title card above the Impact controls](docs/screenshots/impact-intro.png) | ![VS card: Goemon Impact, west, against Tengu Rock, east](docs/screenshots/impact-versus.png) | ![Impact punches Tengu Rock: 3 hits, above the phone controller](docs/screenshots/impact-battle.png) | ![Mail from Wise Old Man: Open with R PUNCH to start a combo.](docs/screenshots/impact-mail.png) |

- [RC14 notes](docs/rc14.md) with checksums and test coverage, plus [RC13](docs/rc13.md), [RC12](docs/rc12.md) and [RC11](docs/rc11.md)
- [Status](docs/status.md): what is done and what is left to check
- [Decisions](docs/decisions.md): wording and layout choices, and why
- [Testing scenes](docs/qa.md): how to reach any scene in an emulator
- [Fonts](docs/fonts.md), [graphics formats](docs/re/graphics.md), [Impact battle files](docs/re/impact.md), [script format](docs/re/scripts.md), [glossary](glossary.md)
- Earlier releases: [RC10](docs/rc10.md), [RC9](docs/rc9.md), [RC8](docs/rc8.md), [RC7](docs/rc7.md), [RC6](docs/rc6.md), [RC5](docs/rc5.md), [RC4](docs/rc4.md), [RC3](docs/rc3.md), [RC2](docs/rc2.md) (tag `rc2`), [RC1](docs/rc1.md) (tag `rc1`), [Beta 2](docs/beta2.md) (tag `beta2`)

## Play

Download [the RC14 ZIP](https://github.com/Ashnard/goemon-ds-english/releases/tag/rc14) and apply `goemon-ds-english-rc14.xdelta` to a clean A5EJ dump with SHA-1 `a90e1c3491a3120567385245fdb7302c9866fcd4`, then open the result in a DS emulator. ROMs, patches and other build output are not in Git.

## Build

You need Python 3.14 with `ndspy` and `Pillow`, and the clean dump at `rom/goemon.nds`.

```powershell
python -X utf8 tools/check.py    # clean dump, byte-identical rebuild
python -X utf8 tools/fit.py      # dialogue and menus fit their space
python -X utf8 tools/build.py    # writes build/Ganbare Goemon - Tengu Trouble on the Tokaido.nds
python -X utf8 tools/verify.py   # reads everything back, finds stray writes
```

To package a release, put an xdelta3 executable in `tools/xdelta3/` and run `python -X utf8 tools/release.py VERSION`. It repeats the checks above, tests the patch and writes `VERSION/` in a releases folder beside the repository (`goemonds-releases/` for a repository in `goemonds/`).

`tools/check.py` is also the pre-commit hook. Enable it in a new clone with `git config core.hooksPath tools/hooks`.

## Edit the text

The tables in `translation/` hold all the text. Vertical bars separate lines or options.

| Table | Contents |
| --- | --- |
| `dialogue.tsv`, `court.tsv` | Dialogue; `court.tsv` has the two court hearings |
| `storybook.tsv` | The illustrated storybook |
| `menus.tsv` | Choices such as Yes/No |
| `plates.tsv` | Speaker nameplates |
| `interface.tsv`, `controls.tsv`, `guides.tsv`, `title.txt` | Menus, controls, guide screens, title |
| `gear.tsv`, `bosses.tsv`, `pottery.tsv` | Item cards, boss cards, pottery minigame |
| `impact.tsv` | Goemon Impact battles: controller, mails, cards, pop-ups |
| `locations.tsv`, `towns.tsv`, `stations.tsv` | Signs and route maps |

- Offsets are hexadecimal positions in the game file.
- A dialogue page has at most three lines, 160, 160 and 144 pixels wide.
- The storybook wraps its words by itself; a bar starts a new line. `python -X utf8 tools/storybook.py` prints every page as laid out.
- Keep the padding spaces in quiz options; those records have a fixed length.
- `python -X utf8 tools/pages.py ss_demo_a1_n1.dat` lists a script's pages with the Japanese.

Chapter-card titles are in `tools/cardlayout.py` and the end credits in `tools/credits.py`.

## Edit the graphics by hand

`nameplates/` and `graphics/` hold the original Japanese graphics as PNGs, named after their English text. Identical graphics share one file, so one edit changes every copy. `(2)` marks different artwork with the same name. Each folder's `manifest.tsv` lists where every file is used. Keep the canvas size and palette.

To start from the English version of a graphic, export the current build to another folder, then copy the PNG you want over the Japanese one:

```powershell
python -X utf8 tools/nameplates.py export --out work/english/nameplates --rom "build/Ganbare Goemon - Tengu Trouble on the Tokaido.nds"
python -X utf8 tools/textgraphics.py export --dir work/english/graphics --rom "build/Ganbare Goemon - Tengu Trouble on the Tokaido.nds"
```

After editing, put the PNGs back into the game:

```powershell
python -X utf8 tools/nameplates.py import
python -X utf8 tools/textgraphics.py import
```

Files that still match the Japanese original are skipped and keep their generated English art. Edits are stored in `translation/plate_overrides.json` and `translation/graphic_overrides.json`, and later builds use them.

**Guides, chapter cards, end credits and location signs go in as a whole section.** Their files share tiles, so once you edit one, every file still in Japanese in that folder shows in Japanese in the game. Redraw the whole folder, or change the text tables instead.

To undo your edits, run both `export` commands without options, which restores the Japanese PNGs, then import again.

| `graphics/` folder | Files | Canvas | Contents |
|---|---:|---|---|
| `interface/` | 61 | 192x48 | Title plaques, file select, pause, options, sound, tabs |
| `controls/` | 2 | 256x192 | Controls and Impact controls |
| `guides/` | 6 | 256x192 | Guide screens |
| `chapters/` | 28 | varies | Chapter-card labels, titles and credits |
| `credits/` | 25 | 256x192 | End-credit pages |
| `stations/` | 7 | 256x192 | File-screen route maps |
| `gear/` | 39 | 64x64 | Item cards |
| `bosses/` | 14 | 64x64 | Boss cards |
| `locations/` | 96 | 61x132 | Location signs |
| `title/` | 1 | 256x192 | Title screen |

`nameplates/` has 102 files on a 72x16 canvas for all 130 speaker labels. The six Hyottoko brothers share one half of their plate, so keep that half identical. An edit that needs more tiles than the original graphic has is rejected; [graphics formats](docs/re/graphics.md) gives the limits.

## Credits

- **Original game:** Konami, 2005. This is an unofficial fan translation, not affiliated with or endorsed by Konami.
- **Fonts:** GrapeSoda, Microserif and Comicoro by [jeti](https://fontenddev.com/fonts/) (CC BY 4.0); 04B_03 by [Yuji Oshimoto](http://www.dsg4.com/04/extra/bitmap/about.html) (freeware, non-commercial distribution only); Impactful Bits and Nano Bits by [SpicyGame Studios](https://spicygame.itch.io/fonts) (CC0). See [fonts/LICENSES.md](fonts/LICENSES.md).
- **Tools:** [ndspy](https://github.com/RoadrunnerWMC/ndspy), [Pillow](https://python-pillow.org/), [xdelta3](https://github.com/jmacd/xdelta), [DeSmuME](https://desmume.org/) and [translate-retro-game](https://github.com/mtlgames/translate-retro-game).

## AI disclaimer

This translation, its tools and its documentation were made largely with AI agents, under human direction. Expect some mistakes: most later scenes have not been played through. Corrections are welcome.
