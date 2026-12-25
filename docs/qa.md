# Testing scenes

These tools make scratch ROMs or replay button presses to reach a scene quickly. None of them changes the release build. Their output goes to `work/`, which Git ignores.

## Run the emulator

`emu.py` is the headless DeSmuME runner from the [translate-retro-game](https://github.com/mtlgames/translate-retro-game) toolkit. Set `$emu` to your copy. It plays a route file in DeSmuME and saves screenshots:

```powershell
python -X utf8 $emu "build/Ganbare Goemon - Tengu Trouble on the Tokaido.nds" --out work/qa/title --route tools/routes/title.txt --frames 2000 --shot-every 100
```

Add `--smoke` with `--frames 900` and no route for a cold-boot check.

| Route in `tools/routes/` | Reaches |
| --- | --- |
| `title.txt`, `files.txt`, `minigames.txt`, `pause.txt`, `ui.txt` | Menus; `ui.txt` covers file select, pause menu and controls |
| `storybook.txt` | Opening book and chapter 1 card |
| `court.txt`, `court-full.txt`, `court-read.txt` | Opening trial; `court-read.txt` continues through the jail scene |
| `chapter-card.txt` | Any chapter card, with the script below |
| `scene-warp.txt` | The scene chosen with `scene_warp.py` |

## Jump to a scene

| Command | Result |
| --- | --- |
| `emu.py ROM --out DIR --route tools/routes/chapter-card.txt --frames 2970 --shots 2960 --script tools/lua/chapter_card.lua --var CH=7` | Card of chapter 7 (1–8) |
| `python tools/scene_warp.py clear OUT.nds` | Chapter-clear banner, about 9,800 frames in |
| `python tools/scene_warp.py d OUT.nds` | Pottery minigame |
| `python tools/scene_warp.py 11 OUT.nds` | Chapter-end recap and save |
| `python tools/book_preview.py 2` | `work/book2.nds`: New Game plays the chapter 2 book (1–8, or 9 for the ending); use `storybook.txt` to frame 3664 |
| `python -X utf8 tools/book_check.py 2 DIR` | Reads the captures of a book run with `storybook-all.txt` and reports cut text or a right page that starts early |
| `python tools/revisit.py` | `work/revisit.nds`: the later hearing replaces the first |
| `python tools/story_preview.py [side]` | Ten story pages, or seven side-script pages, in the courtroom window |
| `python tools/preview_scene.py` | `work/preview-scene.nds`: samples of other dialogue in the courtroom |

The staged pages borrow the courtroom's portraits and background. They show whether text renders, not whether a scene works.

## Compare results

- `python tools/frames.py DIR... [--files NAME.dat]` matches the text visible in screenshots against the translation tables.
- `python tools/story_preview.py [side] --check` does the same for its own captures in `work/qa/story-sample` or `work/qa/story-side`. Capture every 30 frames with `court-read.txt`, to frame 9000 or 7900.
- `python tools/plate_sheet.py` draws original and English nameplates side by side in `work/bank0.png`–`bank3.png`.
- `python -X utf8 tools/pottery.py preview` and `python -X utf8 tools/signs.py preview` do that for the pottery art and signs.

The minigame, boss and sound-test lists are locked on a new save, so most of those cards have only been checked as rendered graphics.
