# Spanish release candidate 2

Tag `es-rc2` on `es-latam` brings the [English RC12](https://github.com/Ashnard/goemon-ds-english/releases/tag/rc12) lettering changes to the [Spanish RC1](es-rc1.md) translation.

- Dialogue uses heavier brush strokes with antialiased edges, including accented letters and inverted punctuation.
- All 130 portrait nameplates use compact brush lettering. Narrow labels such as `Sra.` have custom spacing.
- Location signs and all seven town signs read horizontally. The travel menu wraps after Yui to leave room for the current location.

![Opening trial in DeSmuME](screenshots/es/dialogue.png)

## Files

Run `python -X utf8 tools/release.py es-rc2` to build the patch and Spanish instructions. Only the ZIP is distributed.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-spanish-rc2.xdelta (382,103 bytes) | `4de764927972044972a652711d3a7cccf9eeded8` |
| Ganbare Goemon - Enredo Tengu en el Tokaido.nds | `d1d479912509ad5062f8a26effcd6ac5cc4c875b` |

## Verification

The release build passed `check.py`, `fit.py` and `verify.py`. Applying the patch to the clean dump reproduced the tested build byte for byte. Verification covered 3,765 pages, 74 menus, 130 nameplates and 94 glyphs. All 118 palettes were unchanged.

DeSmuME checks covered the trial, jail, tunnel and selected town scenes. A test script opened the travel menu to check all seven selections. The nameplate test compared every label against emulator screenshots on a shared portrait. Individual character encounters were not replayed.

RC2 has not been tested on physical hardware. See [known issues](es.md#open-problems).
