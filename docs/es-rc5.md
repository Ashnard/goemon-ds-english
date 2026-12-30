# Español latinoamericano · RC5

La RC5 incluye la traducción completa de la RC4 y suaviza las letras de las opciones de sonido y los menús de minijuegos.

- El título de las opciones de sonido, los ajustes resaltados y los botones de madera aprovechan los tonos intermedios de las paletas originales.
- Los menús Jugar y Enviar tienen instrucciones, controles y rótulos verticales con bordes más suaves. También se retocaron los letreros de los juegos y las instrucciones de la prueba de sonido.

| Opciones de sonido | Minijuegos |
| --- | --- |
| ![Opciones de sonido](https://raw.githubusercontent.com/Ashnard/goemon-ds-english/es-rc5/docs/screenshots/es/sound-options.png) | ![Minijuegos](https://raw.githubusercontent.com/Ashnard/goemon-ds-english/es-rc5/docs/screenshots/es/minigames.png) |

## Instalación

Descarga **goemon-ds-spanish-rc5.zip** y extrae el parche y las instrucciones. Aplica el archivo `.xdelta` con Delta Patcher u otra herramienta compatible con xdelta3 a tu propia copia japonesa limpia (A5EJ), incluso si ya usabas la RC4. Empieza una partida nueva y evita cargar estados de otra versión del juego.

*The [English RC15 patch](https://github.com/Ashnard/goemon-ds-english/releases/tag/rc15) is available separately.*

| Archivo | Suma de verificación |
| --- | --- |
| Juego original, SHA-1 | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| Parche en español, SHA-1 | `75eb06945d8eecc51e992f9fb7b807c086a26b52` |
| Juego con el parche, SHA-1 | `8ef3a74cb12c362c698ed8f127faba5761733ca2` |
| ZIP, SHA-256 | `8b64fd84c28718a8e1198873dedf48c09ea4f43c717c0ca1a5d9f38ea70f7053` |

## Pruebas y problemas conocidos

En DeSmuME revisamos las opciones de sonido y los menús Jugar y Enviar, incluido el letrero de Quarth. La prueba de sonido, Impact y Space Manbow estaban bloqueados en la partida nueva, así que revisamos sus gráficos directamente en la ROM. Se conservaron las 118 paletas originales. Al aplicar el parche a una copia limpia, el resultado coincidió byte por byte con la versión probada.

La RC5 aún no se ha probado en una DS real. En versiones anteriores se observaron destellos blancos entre diálogos y un retrato incorrecto en Yui. Algunos letreros del escenario y los dos minijuegos que se envían a otra DS siguen en japonés.
