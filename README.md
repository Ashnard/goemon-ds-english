# Goemon DS en español

Traducción al español latinoamericano del juego de Nintendo DS *Ganbare Goemon: Tōkaidōchū Ōedo Tengurigaeshi no Maki* (A5EJ). La versión actual es la **release candidate 1 (RC1)**: la historia completa, los pueblos, las tiendas, los minijuegos, los menús, los gráficos con texto y los créditos están en español. Se conservan los honoríficos (-san, -dono, -han).

The English translation is on the [`master` branch](https://github.com/Ashnard/goemon-ds-english).

| Título | Libro ilustrado | Capítulo | Diálogo |
| :---: | :---: | :---: | :---: |
| ![Pantalla de título: Enredo Tengu en el Tokaido](docs/screenshots/es/title.png) | ![Libro: Una tarde tranquila y soleada, aquí en Hagure, un barrio del Gran Edo.](docs/screenshots/es/storybook.png) | ![Capítulo 1: Goemon ¿ha vuelto?](docs/screenshots/es/chapter.png) | ![Goemon: Tal vez sea obra de los mismos que perseguimos.](docs/screenshots/es/dialogue.png) |
| **Alfarería** | **Goemon Impact** | **Batalla** | **Victoria** |
| ![Torno de alfarero con el modelo, el tiempo y los botones FIN y OTRA](docs/screenshots/es/pottery.png) | ![Goemon Impact contra el maestro Nabe Dai-Chanko](docs/screenshots/es/impact-versus.png) | ![Impact golpea a Roca Tengu](docs/screenshots/es/impact-battle.png) | ![Victoria contra Dai-Chanko](docs/screenshots/es/impact-victory.png) |

## Jugar

1. Descarga el parche de la [página de la versión](https://github.com/Ashnard/goemon-ds-english/releases/tag/es-rc1).
2. Aplícalo con Delta Patcher, u otro programa compatible con xdelta3, a una copia limpia del juego con SHA-1 `a90e1c3491a3120567385245fdb7302c9866fcd4`.
3. Abre el resultado en un emulador o en tu DS y empieza una partida nueva.

El repositorio no contiene el juego.

## Problemas conocidos

- Se probó en un emulador, no en una DS real, y la mayoría de las escenas se revisó como texto, sin jugarlas.
- En una DS real, versiones anteriores en inglés mostraban a veces un destello blanco entre diálogos. No se conoce la causa.
- Algunos letreros del escenario y los dos minijuegos que se envían a otra DS siguen en japonés.

Las correcciones son bienvenidas.

## Para colaborar

Los documentos técnicos están en inglés:

- [Notas de la RC1](docs/es-rc1.md): archivos, pruebas y lo que falta por ver
- [Guía de estilo y glosario](docs/es.md)
- [Cómo llegar a cada escena](docs/qa.md)
- [Cómo compilar y editar los textos](https://github.com/Ashnard/goemon-ds-english#build): igual que en la versión inglesa, con las tablas de `translation/` de esta rama

`python -X utf8 tools/build.py` crea `build/Ganbare Goemon - Enredo Tengu en el Tokaido.nds`.

## Créditos

- **Juego original:** Konami, 2005. Esta es una traducción no oficial hecha por fans, sin relación con Konami.
- **Fuentes:** GrapeSoda, Microserif y Comicoro de [jeti](https://fontenddev.com/fonts/) (CC BY 4.0); 04B_03 de [Yuji Oshimoto](http://www.dsg4.com/04/extra/bitmap/about.html) (gratuita, solo para distribución no comercial); Impactful Bits y Nano Bits de [SpicyGame Studios](https://spicygame.itch.io/fonts) (CC0). Más detalles en [fonts/LICENSES.md](fonts/LICENSES.md).
- **Herramientas:** [ndspy](https://github.com/RoadrunnerWMC/ndspy), [Pillow](https://python-pillow.org/), [xdelta3](https://github.com/jmacd/xdelta), [DeSmuME](https://desmume.org/) y [translate-retro-game](https://github.com/mtlgames/translate-retro-game).

## Aviso sobre IA

Esta traducción, sus herramientas y su documentación se hicieron en gran parte con agentes de IA, bajo dirección humana. Puede haber errores.
