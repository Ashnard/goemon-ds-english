# Español latinoamericano · RC3

La RC3 incluye la traducción completa de la RC2 y mejora la letra de la pantalla de título, el menú principal y las tarjetas de los ocho capítulos.

- El logotipo y el subtítulo tienen bordes más suaves. Los cuatro letreros del menú aprovechan los tonos de la madera para suavizar los contornos.
- Los números y títulos de los capítulos usan tonos intermedios de rojo, morado y verde. Los créditos pequeños aprovechan los grises del fondo.

*The [English RC13 patch](https://github.com/Ashnard/goemon-ds-english/releases/tag/rc13) is available separately.*

## Instalación

Descarga **goemon-ds-spanish-rc3.zip** y extrae el parche y las instrucciones. Aplica el archivo `.xdelta` con Delta Patcher u otra herramienta compatible con xdelta3 a tu propia copia japonesa limpia (A5EJ), incluso si ya usabas la RC2. Empieza una partida nueva y evita cargar estados de otra versión del juego.

| Archivo | Suma de verificación |
| --- | --- |
| Juego original, SHA-1 | `a90e1c3491a3120567385245fdb7302c9866fcd4` |
| Parche en español, SHA-1 | `0e33b153571bfa5750cbcd3fb60a319285c53c31` |
| Juego con el parche, SHA-1 | `689e201e40f2f257c0318dd14ea9f4ed592279ec` |
| ZIP, SHA-256 | `33c02dee3081207f41093d67c226c426d7e0c266d4737317c24fe87f150c59b4` |

## Pruebas y problemas conocidos

En DeSmuME comprobamos las cuatro opciones del menú y la tarjeta del primer capítulo. También revisamos las imágenes de las ocho tarjetas fuera del emulador. Se conservaron las 118 paletas originales. Al aplicar el parche a una copia limpia, el resultado coincidió byte por byte con la versión probada.

La RC3 aún no se ha probado en una DS real. En versiones anteriores se observaron destellos blancos entre diálogos y un retrato incorrecto en Yui. Algunos letreros del escenario y los dos minijuegos que se envían a otra DS siguen en japonés.
