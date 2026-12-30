# Español latinoamericano · RC4

La RC4 incluye la traducción completa de la RC3 y mejora la selección de partida y el menú de pausa.

- Los tres rótulos de PARTIDA ahora caben dentro de sus marcos rojos. JUEGO NUEVO, BORRAR, COPIAR y los botones de confirmación tienen bordes más suaves.
- Las letras de los cinco botones de pausa aprovechan los tonos de cada paleta original. También se suavizaron los trazos de la lista de controles y los rótulos de START y SELECT.

| Selección de partida | Menú de pausa |
| --- | --- |
| ![Selección de partida](https://raw.githubusercontent.com/Ashnard/goemon-ds-english/es-rc4/docs/screenshots/es/file-select.png) | ![Menú de pausa](https://raw.githubusercontent.com/Ashnard/goemon-ds-english/es-rc4/docs/screenshots/es/controls.png) |

## Instalación

Descarga **goemon-ds-spanish-rc4.zip** y extrae el parche y las instrucciones. Aplica el archivo `.xdelta` con Delta Patcher u otra herramienta compatible con xdelta3 a tu propia copia japonesa limpia (A5EJ), incluso si ya usabas la RC3. Empieza una partida nueva y evita cargar estados de otra versión del juego.

*The [English RC14 patch](https://github.com/Ashnard/goemon-ds-english/releases/tag/rc14) is available separately.*

| Archivo | Suma de verificación |
| --- | --- |
| Juego original, SHA-1 | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| Parche en español, SHA-1 | `d4393364a5995f9d4a2616ac951bf1d88dc221e4` |
| Juego con el parche, SHA-1 | `6eb0b0de6acfdf8d91353732c9114ad9dd38a168` |
| ZIP, SHA-256 | `86ab899375f3569879e99cd26e10c134d7612b693f2a233494ef60a8873e1c85` |

## Pruebas y problemas conocidos

En DeSmuME revisamos las tres ranuras vacías, la confirmación de partida nueva, los botones de pausa y la lista de controles. Se conservaron las 118 paletas originales. Al aplicar el parche a una copia limpia, el resultado coincidió byte por byte con la versión probada.

La RC4 aún no se ha probado en una DS real. En versiones anteriores se observaron destellos blancos entre diálogos y un retrato incorrecto en Yui. Algunos letreros del escenario y los dos minijuegos que se envían a otra DS siguen en japonés.
