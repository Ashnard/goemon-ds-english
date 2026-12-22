# Translation decisions

## Style

Natural English, official English names where they exist and Hepburn otherwise. Most honorifics are dropped. Keep the humor and use full terms. Translate menus, graphics and credits too. Test from a new game. Check with the project owner before major changes. Names are in the [glossary](../glossary.md).

## Awaiting review

Proposed and not yet confirmed:

- **Pottery grades:** 優/良/不 are GREAT/GOOD/FAIL on the big stamps and A/B/F on the small seals. 級/段 stay KYU/DAN, 倍 is `x` after the digit, and the signboard 今右衛門 | 陶芸工房 is IMAEMON | POTTERY.
- **Sound-test song:** やったぜ天晴れ日本晴れ is HOORAY FOR SUNNY JAPAN! (was GOEMON ONDO).
- **Sign names:** corrected against the Japanese: 由比忍び村 YUI NINJA VILLAGE (was YUI GATE), 藤枝牢屋 FUJIEDA JAIL (was TEAHOUSE), 池鯉鮒 CHIRYU (was CARP), 天狗教支部 TENGU CULT BRANCH (was TENGU ROCK), 天狗教の家 TENGU CULT HOME (was TENGU HIDEOUT). Fuller names where two columns allow: HOROHORO TEMPLE, KANNON HALL, TOKUTARO'S HOME, HYOTTOKO HOME, GRANNY'S HOME, OTAFUKU ESTATE (was OKAME; matches the dialogue), TRAINING ROOM, and MITSUMAME, the teahouse's own name.

## Dialogue

- Text uses the 76-glyph English font and stays inside each page's original byte budget.
- The third line stops at 18 characters to leave room for the advance icon.
- Choice blocks keep their original length: Yes is one glyph longer than はい and No one shorter than いいえ. True/false quizzes use T|F where space is short. The ship quiz uses True/False and the walking quiz Yes/No, to keep the option order without shortening names. The yen and poet/artist answers are padded with spaces.
- The storybook keeps its vertical layout, so its narration is condensed.
- Perry's name matches his nameplate throughout, and Ebisu (the god) is kept distinct from Ebisumaru. In the ending, Goemon answers the promised gift with “I won't hold my breath!”

## Menus and item cards

- The pause buttons read そうさ/アイテム/ちず/セーブ/タイトル. In the original ROM the first opens the controls and the fourth asks to save, so they are CONTROLS, ITEMS, MAP, SAVE and TITLE (were SAVE/ITEMS/MAP/HELP/TITLE).
- 武器チェンジ/アイテムチェンジ are SWAP WEAPON and SWAP ITEM.
- Item cards follow the Japanese and the dialogue: おでん ODEN (was FAN), 人魚 MERMAID (was TAIL), 武者の兜 HELMET (was SCROLL), 信者のツボ JAR (was RELIC), 勾玉 JEWEL (was ORB, which clashed with the Seven Lucky Orbs), 小判 KOBAN and SUPER KOBAN (was COIN), バズーカ BAZOOKA and HOMING BAZOOKA (was GUN), 風船 BALLOON (was BALL), 鮭おにぎり SALMON RICE (was FISH RICE).
- The minigame card スペースマンボウ is SPACE MANBOW (was IMPACT).

## Bosses

- ガブリエル is GABRIEL (was KARAKURI EL), ニセペルリ FAKE PERRY (was ONE-EYED PERRY), 大チャンコ DAI-CHANKO as in the credits (was TENCHINKO), タイサンバ TAISANBA, the series' fish-shaped mecha (was DYSON X), and 天狗りキング TENGURI KING, the pun in the game's title (was TENGU KING).
- Japanese Wikipedia and a fan wiki, saved by the project owner, confirm the boss list. The first boss とうろうき, a giant candle yōkai, is TOROKI.
- Two spellings follow the card in the game, not the wiki: はにわりゅう HANIWA DRAGON (wiki: ハニハリュウ) and タイサンバ TAISANBA (wiki: タイサンバDS).

## Chapter cards, banner and credits

- Titles: GOEMON RETURNS?, RAID TENGU CULT, CAPTIVE SISTER, FESTIVAL MYSTERY, YAMATAI MASAKADO, LUCKY GODS HIDE AND SEEK, GREAT TENGU ADMIRAL PERRY, DUEL EDO CASTLE. ペルリ提督 is ADMIRAL PERRY (was GENERAL PERRY).
- The project owner chose ordinal labels (`1st Chapter` to `Final Chapter`) at 32 px, GrapeSoda as the main face and Comicoro for the production credits.
- Both title lines on a card share one size.
- The clear banner is CHAPTER N CLEAR!, two letters per original sprite.
- Pottery ranks 見習い/師範/名人/人間国宝 are NOVICE, EXPERT, MASTER and NATIONAL TREASURE. Furigana is dropped.
- End credits follow the game's published English credits, including the nicknames in parentheses.

## Text graphics

- The project owner chose the pixel fonts in `fonts/`. They are drawn only at native size, or whole multiples for GrapeSoda and Comicoro. Many labels are smaller than before, but all are crisp. See [fonts.md](fonts.md).
- Labels shown together share one face and size.
- Small Japanese sub-captions stay blank on purpose: the ミニゲーム/サウンド/データ headers and the GAME OVER sub-line.
- Nameplates keep the hand-made lettering in `tools/plates.py`.
- `graphics/` and `nameplates/` hold the Japanese originals, so that hand edits start from the original art.
