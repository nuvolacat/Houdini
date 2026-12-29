# PC Basket 4.0 y 4.5: qué hay dentro

El mapa de la carpeta del juego. Las dos ediciones, de 1996, comparten formato: una sola base con todos los equipos y jugadores, un fichero de gráficos al que esa base apunta y unos pocos ficheros del partido. Lo que cambia entre una y otra son tamaños y posiciones, y están al final de esta página.

> Documentación hecha por la comunidad con fines de interoperabilidad y modding. Trabaja siempre sobre tu propia copia del juego. PC Basket es una marca de sus titulares; este proyecto no está afiliado a ellos.

**Créditos.** El soporte de PC Basket 4.5 parte del editor de PC Basket 4.5 de **bodickerdev** (licencia MIT), que describió sus formatos. Lo de esta página está comprobado contra los ficheros de los dos CD.

## Cómo distinguir las dos ediciones

**Por la cabecera de `BASKET96.DBC`**: los dos ficheros se llaman igual y empiezan por el texto `PC BASKET v4.0 Copyright (c)1996 Dinamic Multimedia` o `PC BASKET v4.5 …`. Es lo único fiable: el nombre de la carpeta no lo dice.

En `MANAGER.DAT` se distinguen por el tamaño y por el código que lee la tabla de equipaciones (ver más abajo).

## Los datos

| Fichero | Qué guarda |
|---|---|
| `BASKET96.DBC` | **El corazón.** Todos los equipos, sus entrenadores y sus jugadores, con biografías, historia del club, palmarés y estadísticas por temporada. Sin índice: todo seguido |
| `BASKET96.DGF` | Los gráficos de 16 colores de los menús: escudos y sus máscaras, la camiseta y las figuras de cada equipo, las fotos de la ficha y las caras de la pantalla previa al partido. La base los apunta por su posición |
| `CARAS.BIN` | Los retratos del marcador del partido (24×24, 8 bits) y, para los equipos que no son de la ACB, el escudo pequeño del marcador |
| `ESCUDOS.BIN` | Los escudos del partido (44×46, 8 bits) |
| `CAMPO800.BIN` | Una imagen PCX; sus últimos 768 bytes son **la paleta del partido**, la de `CARAS.BIN`, `ESCUDOS.BIN` y los sprites |
| `MANAGER.DAT` | Pese a la extensión, **es el ejecutable del mánager** (MZ con cabecera LE). Dentro están los nombres del marcador, las equipaciones del partido y la tabla de choques de color |
| `*.EMP` | Los sprites del partido. `TLIBRE.EMP`, `CORRER.EMP` y `PASEPEC2.EMP` sirven para ver una equipación de frente, de espaldas y de lado |
| `SAVE` … `SAVE4` | Las partidas guardadas (`LIGAS*.DAT`). Solo se leen |
| `BASKET4.DAT`, `GFX96.DAT` y los `*.RUI`, `*.RAW` | No se documentan aquí |

En la carpeta de PC Basket 4.5 hay además `EPI.DBC` y `EPI.DGF`, que no se documentan.

## Qué fichero tocar según lo que quieras cambiar

- **Plantillas, nombres, datos de un club o de un jugador** → `BASKET96.DBC`.
- **Fotos de la ficha, caras de la previa, escudos de los menús** → `BASKET96.DGF`, siempre con el mismo ancho y alto que la imagen que hay.
- **Retratos del marcador** → `CARAS.BIN`. **Escudos del partido** → `ESCUDOS.BIN` y, fuera de la ACB, también `CARAS.BIN`.
- **El nombre que sale en el marcador, los colores de la ropa y quién se pone la segunda equipación** → `MANAGER.DAT`, cambiando bytes en su sitio sin mover nada.

## Las cifras de fábrica

| | PC Basket 4.0 | PC Basket 4.5 |
|---|---|---|
| Equipos en `BASKET96.DBC` | **53 (20 de la ACB)**, 32 de Europa y «ESTRELLAS NBA» | **51 (18 de la ACB)**, 32 de Europa y «ESTRELLAS NBA» |
| Jugadores | 582 | 574 |
| Tamaño de `BASKET96.DBC` | 1.241.941 | 1.425.586 |
| Tamaño de `BASKET96.DGF` | 4.071.369 | 3.266.517 |
| Imágenes del DGF a las que apunta la base | 1.415 | 1.319 |
| `CARAS.BIN` | 276 imágenes | 252 imágenes |
| `ESCUDOS.BIN` | 56 escudos | 54 escudos |
| Tamaño de `MANAGER.DAT` | 374.403 | 380.859 |
| Nombres del marcador y equipaciones | 55 | 53 |

## Diferencias de formato entre 4.0 y 4.5

El formato es el mismo; cambian estos detalles:

| | 4.0 | 4.5 |
|---|---|---|
| Bytes de atributos por jugador | 20 | 21 |
| Bytes de palmarés por equipo | 25 | 26 |
| Retratos de la ACB al principio de `CARAS.BIN` | 240 (20 × 12) | 216 (18 × 12) |
| Nombres del marcador en `MANAGER.DAT` | `0x5A9C4` | `0x5C07C` |
| Tabla de equipaciones | `0x51C4C` | `0x53444` |
| Matriz de choques | `0x53BAC` | `0x552E4` |
| Objeto de datos del ejecutable | `0x37000` | `0x38800` |
| Puntero a la tabla de piel | `0x514B4` | `0x52CCC` |
| Código que lee las equipaciones | `0x25B95`: `8D B0 4C AC 01 00` | `0x26395`: `8D B0 44 AC 01 00` |

Todas son posiciones en el fichero. No está confirmado cuál de los 21 bytes de atributos del 4.5 es el que falta en el 4.0.

Los logros que se leen de las partidas guardadas solo están descritos para el 4.5.
