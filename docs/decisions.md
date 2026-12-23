# Translation decisions

## Style

Natural English, official English names where they exist and Hepburn otherwise. Most honorifics are dropped. Keep the humor and use full terms. Translate menus, graphics and credits too. Test from a new game. Names are in the [glossary](../glossary.md).

## Dialogue

- Text uses the brush alphabet with natural letter widths, chosen over a bold grid font, GrapeSoda and a lighter brush because it is closest to the Japanese lettering. It stays inside each page's original byte budget.
- The third line stops at 144 px to leave room for the advance icon.
- Choice blocks keep their original length: Yes is one glyph longer than はい and No one shorter than いいえ. True/false quizzes use T|F where space is short. The ship quiz uses True/False and the walking quiz Yes/No, to keep the option order without shortening names. The yen and poet/artist answers are padded with spaces at the end.
- The storybook is horizontal and starts on the left page, unlike the original's vertical text from the right. English set one letter per row was slow to read and left no room for the narration. Lines beside a speaker's head are indented, the right page stops above the narrator, and the text speed follows the length of the original line, so it keeps pace with the voices.
- Perry's name matches his nameplate throughout, and Ebisu (the god) is kept distinct from Ebisumaru. In the ending, Goemon answers the promised gift with “I won't hold my breath!”

## Menus and item cards

- The pause buttons read そうさ/アイテム/ちず/セーブ/タイトル. In the original ROM the first opens the controls and the fourth asks to save, so they are CONTROLS, ITEM, MAP, SAVE and TITLE (were SAVE/ITEMS/MAP/HELP/TITLE).
- 武器チェンジ/アイテムチェンジ are SWAP WEAPON and SWAP ITEM.
- Item cards follow the Japanese and the dialogue: おでん ODEN (was FAN), 人魚 MERMAID (was TAIL), 武者の兜 HELMET (was SCROLL), 信者のツボ JAR (was RELIC), 勾玉 JEWEL (was ORB, which clashed with the Seven Lucky Orbs), 小判 KOBAN and SUPER KOBAN (was COIN), バズーカ BAZOOKA and HOMING BAZOOKA (was GUN), 風船 BALLOON (was BALL), 鮭おにぎり SALMON RICE (was FISH RICE).
- Item cards keep the original picture whole: `translation/gear.tsv` holds a traced outline for each one. Only the Japanese name is removed. Keeping the kanji under outlined English was tried, but the text covered the art.
- Card names are white with a dark edge, below the L and R tags that cover the top corners on the map screen.
- The minigame card スペースマンボウ is SPACE MANBOW (was IMPACT).

## Signs, pottery and sound test

- **Sign names:** corrected against the Japanese: 由比忍び村 YUI NINJA VILLAGE (was YUI GATE), 藤枝牢屋 FUJIEDA JAIL (was TEAHOUSE), 池鯉鮒 CHIRYU (was CARP), 天狗教支部 TENGU CULT BRANCH (was TENGU ROCK), 天狗教の家 TENGU CULT HOME (was TENGU HIDEOUT). Fuller names where two columns allow: HOROHORO TEMPLE, KANNON HALL, TOKUTARO'S HOME, HYOTTOKO HOME, GRANNY'S HOME, OTAFUKU ESTATE (was OKAME; matches the dialogue), TRAINING ROOM, and MITSUMAME, the teahouse's own name.
- **Pottery grades:** 優/良/不 are GREAT/GOOD/FAIL on the big stamps and A/B/F on the small seals. 級/段 stay KYU/DAN, the red 危 (danger) at the end of the tilt gauge is `!`, and the signboard 今右衛門 | 陶芸工房 is IMAEMON | POTTERY.
- **Pottery ranks:** 見習い/師範/名人/人間国宝 are NOVICE, EXPERT, MASTER and NATIONAL TREASURE. Furigana is dropped.
- **Sound-test song:** やったぜ天晴れ日本晴れ is HOORAY FOR SUNNY JAPAN! (was GOEMON ONDO).

## Bosses

- ガブリエル is GABRIEL (was KARAKURI EL), ニセペルリ FAKE PERRY (was ONE-EYED PERRY), 大チャンコ DAI-CHANKO as in the credits (was TENCHINKO), タイサンバ TAISANBA, the series' fish-shaped mecha (was DYSON X), and 天狗りキング TENGURI KING, the pun in the game's title (was TENGU KING).
- Japanese Wikipedia and a fan wiki confirm the boss list. The first boss とうろうき, a giant candle yōkai, is TOROKI.
- Two spellings follow the card in the game, not the wiki: はにわりゅう HANIWA DRAGON (wiki: ハニハリュウ) and タイサンバ TAISANBA (wiki: タイサンバDS).

## Title and menu lettering

- The title logo is English: a large GOEMON over the original flower emblem and tengu mask, with a small GANBARE above it, as がんばれ is in the original, and TENGU TROUBLE / ON THE TOKAIDO staggered below. The letters are hand-drawn after the Japanese ones: heavy level strokes, blunt slanted ends, uneven heights, a thin white rim and a drop shadow. GOEMON shades from gold to red inside a dark outline, in the colours of the emblem; the original lettering is black. GANBARE and the subtitle stay dark so they read at their size. The tengu mask and the red stamp stay uncovered.
- The title's wooden planks alternate cream-edged black and black-edged cream lettering, as in the original.
- `art/title_emblem.png` is the emblem with the Japanese lettering removed and the art behind it repaired: its round golden lobes, the clouds and the blossoms.
- Large lettering fills its plaque as the Japanese did, and the original textured frames and minigame artwork are kept.
- ボス＆インパクト is BOSS & IMPACT (was BOSS + IMPACT).
- Menus, guides, cards and banners use the same brush letters as the title, so they match it.
- The minigame plaques keep their artwork. The light burst behind the name and the SPACE MANBOW night skyline are redrawn where the Japanese covered them.
- The controls screens keep their artwork too: the same console drawing and red seals, and on IMPACT CONTROLS the red GOEMON and blue IMPACT plaques (ゴエモン操作, インパクト操作).
- STEREO is red and MONO blue-grey, as in the original.
- The guide screens keep the brush drawing of the console, the paper title strip and the red button seals. The drawing is rebuilt from the five guides and the controls screen, which share it, because each one covers a different part with text; what none of them shows is blended in.
- Location and town signs use the brush letters, fitted into the part of the sign that stays visible above the dialogue box. Long place names split into two columns where the Japanese name divides (SHINA|GAWA); names that would still be too small use a plain pixel alphabet. The Tengu Cult signs read TENGU BRANCH and TENGU HOME, because the full name does not fit.
- The pause buttons use black brush letters on the coloured wave pattern, as in the original. ITEM is singular because five letters filled the button too tightly.
- Other small text keeps the 16 px or smaller faces: its boxes have no room for more.

## Goemon Impact battles

- The controller is a mobile phone, so its labels use a small phone-style alphabet: 左/右パンチ L/R PUNCH, 鼻小判 KOBAN, 左/右移動 MOVE L/R, ガード GUARD, 必殺 SPECIAL, つかみ GRAB. The mails call the buttons by the same names.
- マナー (manner mode, a phone's silent setting) is VIB, 圏外 is NO SIGNAL, 命 is HP, and the 金 mark is a drawn koban.
- 連撃 is HITS. The life bar reads B. KATO for Bakataru Kato, whose name does not fit.

## Chapter cards, banner and credits

- Titles: GOEMON RETURNS?, RAID TENGU CULT, CAPTIVE SISTER, FESTIVAL MYSTERY, YAMATAI MASAKADO, LUCKY GODS HIDE AND SEEK, GREAT TENGU ADMIRAL PERRY, DUEL EDO CASTLE. ペルリ提督 is ADMIRAL PERRY (was GENERAL PERRY).
- Labels are ordinals (`1st Chapter` to `Final Chapter`) at 32 px. They use the brush letters, and the production credits use Comicoro.
- The cards follow the Japanese art: red label, purple first line at the left, green second line at the right, all shaded with a white border and black edge. Every title is the same size.
- The clear banner is CHAPTER N CLEAR!, evenly spaced and centred, cut across the original eight sprites.
- End credits follow the game's published English credits, including the nicknames in parentheses.

## Text graphics

- The pixel fonts in `fonts/` are drawn only at native size. Large lettering is hand-drawn. See [fonts.md](fonts.md).
- Labels shown together share one face and size.
- Small Japanese sub-captions stay blank on purpose: the ミニゲーム/サウンド/データ headers and the GAME OVER sub-line.
- Nameplates use one hand-drawn alphabet at one size, `tools/platefont.py`. Suzu, Guest and Bushi have a 16 px plate and use narrower letters of the same height.
- Nameplate corrections: 織田さん MR. ODA (was MR. KANDA; neighbours call him Oda), 今川さん MR. IMAGAWA, 萬屋だんな and おかみ SHOPKEEPER and SHOP LADY (were BATH CLERK and BATH OWNER), 飯屋おかみ DINER LADY (was COOK), 呉服屋だんな and おかみ KIMONO DEALER and KIMONO LADY (were CLOTH DEALER and CLOTHIER), 棟梁 BUILDER (was SAILOR), かご屋 BEARER (was PORTER), すりすり地蔵 RUBBING JIZO, 旅人 TRAVELER (was HIKER), 新世代 NEW GEN (was NEW AGE).
- `graphics/` and `nameplates/` hold the Japanese originals, so that hand edits start from the original art.
