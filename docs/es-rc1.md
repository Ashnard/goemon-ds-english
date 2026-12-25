# Spanish release candidate 1

The first release of the Latin American Spanish translation, tag `es-rc1` on the branch `es-latam`. It has its own numbers, separate from the English releases.

## Files

`python -X utf8 tools/release.py es-rc1` makes them outside the repository. Only the zip, with the patch and a readme, is published.

| File | SHA-1 |
| --- | --- |
| Clean dump | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| goemon-ds-spanish-rc1.xdelta (352,380 bytes) | `be1655b846b0b16bebd826355fe9dd154b4a24fe` |
| Ganbare Goemon - Enredo Tengu en el Tokaido.nds | `0cb732e2bd844cb18eaf8adb2165182463cac030` |

## Verification

`tools/check.py`, `fit.py` and `verify.py` pass, with no unexpected writes. The patch reproduces the ROM byte for byte.

Seen in the emulator, with no crash:

- title, file select, storybook, chapter 1 card and the opening trial;
- all four Goemon Impact battles, one of them up to the victory card and the scene after it;
- pottery: the rules, two rounds and the failed result;
- the end credits, up to FIN.

Seen only as pictures: some Impact mails, two Impact buttons, the Bakataru Kato cards and the time-trial screen; the good pottery results, ranks and clay choice; most item cards, boss cards and signs.

It has not been tried on a real DS. [es.md](es.md) lists the open problems.
