# Traducción al español latinoamericano

Branch `es-latam`. It uses the tools of `master` with Spanish text in `translation/`. Everything is translated. The current release is [RC3](es-rc3.md), tag `es-rc3`.

## Progress

| Part | State |
| --- | --- |
| Storybook, recaps and epilogue narration (157 rows) | Done |
| Chapter 1 story and both hearings (204 pages) | Done |
| Chapter 2 story (198 pages) | Done |
| Chapter 3 story (314 pages) | Done |
| Chapter 4 story (289 pages) | Done |
| Chapter 5 story (209 pages) | Done |
| Chapter 6 story (294 pages) | Done |
| Chapter 7 story (242 pages) | Done |
| Chapter 8 story and the ending (106 pages) | Done |
| McGuinness and the Marble Five, `ss_demo_goe12.dat` (83 pages) | Done |
| Choice menus (74) | Done; true/false quizzes answer `V` and `F` |
| Townspeople of chapters 1–3, `ss_npc_town1`–`town3` (532 pages) | Done |
| Townspeople of chapters 4–7, `ss_npc_town4`–`town7` (496 pages) | Done |
| Shops, inns and baths, `ss_shop_area*` (368 pages) | Done |
| System text, dojo, Plasma, travel, help and other townspeople (272 pages) | Done |
| Nameplates (130) | Done |
| Menus, buttons, controls, guide screens and title logo | Done |
| Signs, cards, Impact battles, pottery, credits | Done |

## Style

- Translate from the Japanese, not from the English. `python -X utf8 tools/worklist.py FILE` lists each page with its Japanese and the letters it can hold.
- Neutral Latin American Spanish: `ustedes`, never `vosotros` or `vos`. No slang that belongs to one country.
- Goemon speaks bluntly and uses `tú` with everyone, but `usted` with the abbot. In court he is rude to the magistrate and mixes both.
- Ebisumaru has an Osaka accent in Japanese. In Spanish his voice comes from `-han` and a lighter tone, not from misspelled words.
- Kin'emon is formal and old-fashioned. Kensuke is exaggeratedly polite and uses `usted`.
- Sasuke speaks like an old samurai: `Goemon-dono`, `permítanme`, `comprendo`. He uses `usted`.
- The wise old man is chatty; the heroes call him `abuelo` and use `usted`.
- Masakado speaks in short, broken phrases.
- Fukurokuju writes with emoticons (`:D`, `:/`), as in the English.
- A more colloquial version, close to a Mexican anime dub, was tried on chapter 1 and rejected on 2026-12-24. Keep the plain tone.
- System text, help and controls address the player as `tú`. Characters speak to the heroes as `ustedes`.
- Nameplates: 町男 and 村男 are `Vecino`, 町娘 and 村娘 `Vecina`. 客 has a 16 px plate, so diners are `Sr.` or `Sra.` by portrait. The two 弟子 are `Alumno`, 長老 (Hitoe's village) is `Anciana`. `tools/platefont.py` has á é í ó ú and ñ.
- Both opening signs are always written: `¡...!`, `¿...?`.

## Honorifics

They stay as each character says them, joined by a hyphen:

| Japanese | Spanish | Example |
| --- | --- | --- |
| さん | -san | Goemon-san |
| はん (Osaka) | -han | Goemon-han, Yae-han, Kin-han |
| ちゃん | -chan | Yae-chan |
| 様, さま | -sama | Kin'emon-sama |
| 殿, どの | -dono | Goemon-dono, Yae-dono (Sasuke) |
| 君, くん | -kun | |

- おみっちゃん is Omi-chan.
- With a full name the honorific goes last, so the Japanese order is kept: Toyama Kin'emon-sama.
- Titles without a name are translated: 和尚さん is `abad`, and `maestro` when Suzu speaks to him; お奉行さま is `el magistrado`; お頭 is `jefe`.
- Where the page has no room, the honorific goes before the meaning does. Chapter 1 loses four: court 1166 (Kin-han), `ss_demo_a1_n4.dat` 0386 (Goemon-san) and 0924 (Omi-chan), and `ss_demo_a1_n5.dat` 0B94 (Goemon-san).

## Glossary

| Japanese | Spanish |
| --- | --- |
| ほろほろ寺 | templo Horohoro |
| 和尚 | abad |
| 奉行所 | tribunal |
| 奉行 | magistrado |
| 役人 | guardias |
| 天狗面 | máscara de tengu |
| パワーグローブ | Superguante |
| スーパー小判 | Super Koban |
| 御札 | talismán |
| 妖怪 | monstruo |
| 宝物殿 | sala del tesoro |
| 偽五右衛門 | el falso Goemon |
| 三種の神器 | Tres Tesoros Sagrados |
| 七福珠 | Siete Orbes |
| 宝船 | Barco del Tesoro |
| 物知りじいさん | viejo sabio |
| 天岩戸 | Cueva Celestial |
| ホニィー | ¡Honyi! |
| 京 | Kyoto |
| 大江戸 | Gran Edo |
| 天狗岩 | Roca Tengu |
| 天狗教 | culto Tengu (`sucursal`, `sede`) |
| 天狗の壺 | vasija de tengu |
| 信者のツボ | Vasija del Creyente |
| 通行手形 | pase de viaje |
| インパクトコントローラー | control de Impact |
| サスケ気球 | Globo Sasuke |
| 五右衛門団 | la banda del falso Goemon |
| お団子 | dango |
| 江尻の里 | aldea de Ejiri |
| 府中 | Fuchu |
| 舞阪 | Maisaka |
| 京 | Kyoto |
| ひょっとこ | Hyottoko (the brothers and the dance) |
| ヤグラ | la torre |
| ちょうちん大人 | Genio Farol |
| ヤマンバ | Yamanba |
| マサカドのカブト | el casco de Masakado |
| 天岩戸 | Amano Iwato |
| ゴキゲン音頭 | Gokigen Ondo |
| 二川の村 | aldea de Futagawa |
| 関所 | puesto de control |
| ホーミングバズーカ | Bazuca Guiada |
| 七福神 | los Siete Dioses |
| オナラの術 | técnica del Pedo |
| 反射手裏剣 | shuriken de rebote |
| 大天狗 | Daitengu |
| おたふく姉妹 | las hermanas Otafuku |
| 大福さん | Daifuku-san |
| ヤサカニノマガタマ | la joya Yasakani |
| 福笑い | el juego de la sala (the face puzzle) |
| 伊勢 / 水口 / 大津 | Ise / Minakuchi / Otsu |
| 桜さん | Sakura-san |
| 一件落着 | caso cerrado |
| マーブル五人衆 | los Cinco Marble (Marble Red, Blue, Green, Black, Yellow) |
| マッギネス様 | McGuinness-sama |
| 殿さま | señor |
| ゆき姫 | la princesa Yuki |
| エドレンジャイ / ニンジャイ / テングンジャイ | Edorenjai / Ninjai / Tengunjai (puns, kept); カイレンジャイ is Kairenjai |
| 大江戸戦隊 | el Gran Escuadrón Edo |
| やどや / めし屋 | posada / restaurante |
| 湯屋 | casa de baños |
| よろず屋 | tienda general |
| かご屋 | palanquín |
| ウルトメクイズ | Ultra Quiz |
| まるかばつか | ¿V o F? (menu `V`, `F`) |
| 忍法 | ninpo |
| 財布 | bolsa |
| 決定 / やめる (shops) | Comprar / No |
| みの / 鎧 | capa de paja / armadura (cobre, hierro, plata, oro) |
| 梅・竹・松の部屋 | Cuarto Ciruelo / Bambú / Pino |
| 残機 | vida |
| 技 | técnica (Gran Pulpo, Dados Locos, Impact Sengoku, Doncella) |
| 怒り / 乱れ / 戦国 / 天女の修行道場 | Dojo de la Furia / del Caos / Sengoku / de la Doncella Celestial |
| 旅日記 1 | Partida 1 |
| 江戸より31里 | a 31 ri de Edo |
| ぷらずま (Plasma's catchphrase) | plasma |
| Regional dishes | Japanese name kept: Unaju, Dengaku, Kishimen, Tessa |
| 棒鼻 | bobana |
| なんば歩き | paso Nanba |
| ぶぶ漬け / お茶漬け | bubuzuke / ochazuke |
| お年玉 | aguinaldo |
| バレリーナドリル | Taladro Bailarina |
| 開国 | abrir el país |
| 藤川 / 御油 / 赤坂 | Fujikawa / Goyu / Akasaka |
| 由比の里 | aldea de Yui |
| 金谷の里 | aldea Kanaya |
| 忍びの刀 | Espada Shinobi |
| 三種の神器 | Tres Tesoros Sagrados: joya Yasakani, espada Kusanagi, espejo Yata |
| 薬売り | boticario |
| 若長 | joven líder |
| ばばさま | Abue (Yae to the elder) |
| 厳戒態勢 | alerta máxima |
| 両 | ryo |

Names of people and bosses are the same as in the English [glossary](../glossary.md).

## Technical

- The Spanish build uses the English RC12 dialogue stroke weight and antialiasing. `tools/platebrush.py` draws all 130 nameplates, with custom spacing for the narrow labels `Sra.`, `Bushi` and `Suzu`.
- Location and town signs now read horizontally. In `translation/locations.tsv`, `|` separates lines. The travel menu puts three towns above four to leave room for the current location and the screen borders.
- Sixteen letters and signs were added: `á é í ó ú ü ñ ¿ ¡` and the accented capitals. `tools/brushfont.py` makes them from the plain letters.
- The glyph table `ssssf.dat` (file 1630) had room for 84 new letters and now needs 94. The build moves it to the ROM padding after the Impact files.
- `python -X utf8 tools/settext.py FILE` wraps new text to the box, checks each page's room and writes the tables. It saves nothing if a page does not fit.
- `python -X utf8 tools/readscript.py 1 2` writes chapters as pages to read: `work/guion-capitulo-N.md`.

## Open problems

- **White flash.** On a real DS a white flash sometimes shows between dialogue lines. In the scene at the elder's house in Yui (`ss_demo_a3_n11.dat`) no flash showed in the part compared frame by frame in the emulator (about 500 frames in Spanish, 700 in Japanese). The cause is unknown, and so is whether the Japanese game does it too.
- **Portrait at the Yui gate** (`ss_demo_a3_n8.dat`). On a real DS the guard's portrait stayed on screen for Goemon's line. The command that changes the portrait is present and the same as in the Japanese file. The scene was not replayed.
- **Games for a second DS.** `mb/impact_sgn.srl` and `mb/quarth_sgn.srl` are separate programs sent by SEND MINIGAMES. They are still in Japanese, in both translations.
