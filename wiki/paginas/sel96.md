# Eurocopa '96: selecciones, bolsa y seguimiento

El juego de MS-DOS de la Selección. Su base es de la familia de PCF 4.0, pero con un registro propio: **un fichero por selección**, con el seleccionador y los jugadores dentro, una **bolsa** de españoles aparte y un fichero de **seguimiento** con lo que pasó de verdad en el torneo.

> Documentación hecha por la comunidad con fines de interoperabilidad y modding. Trabaja siempre sobre tu propia copia del juego. El catálogo de Dinamic Multimedia es de sus titulares; este proyecto no está afiliado a ellos.

## Los ficheros

| Fichero | Qué es |
|---|---|
| `DBDAT/EQ958900.DBC` … `EQ958915.DBC` | Las 16 selecciones de la Euro 96, una por fichero |
| `DBDAT/EQ959999.DBC` | La bolsa: 447 jugadores de 22 clubes de la liga 95/96 |
| `DBDAT/EQ958900.SEG` … `EQ958915.SEG` | El seguimiento del torneo real, uno por selección |
| `BIGFOTO`, `MINIFOTO`, `MICROFOT/J95NNNNN.DFG` | Fotos de jugador; `NNNNN` es el id del jugador |
| `BIGESC`, `MINIESC`, `BIGFLAG`, `MINIFLAG`, `BIGCAMIS`, `EQFOTO/EQ9589NN.DFG`, `MINIENTR/ENTR89NN.DFG` | Gráficos de cada selección |

El orden de los dieciséis: 00 España, 01 Inglaterra, 02 Suiza, 03 Escocia, 04 Bulgaria, 05 Rumanía, 06 Francia, 07 Alemania, 08 Rep. Checa, 09 Rusia, 10 Italia, 11 Dinamarca, 12 Portugal, 13 Turquía, 14 Croacia y 15 Holanda. El mánager pide a España como equipo `0x22C4` = 8900.

El fichero de Dinamarca escribe su propio nombre «Dinarmarca». Es así de fábrica.

## El texto

- **Cadena:** `u8` de longitud y los bytes con `XOR 0x61`, en **latin-1 directo** (`0x90 ^ 0x61 = 0xF1` = «ñ»). No hay tabla de acentos como en PCF 4.0.
- **Texto largo** (biografías y comentarios): `u8 n` y después **n + 1** cadenas. Son líneas de unos 72 caracteres cortadas en un espacio; la barra `\` marca el salto de párrafo.

## La selección: `EQ9589NN.DBC`

Todo va seguido, sin índice. Las posiciones fijas son solo las de la cabecera; a partir de `0x2A` cada campo empieza donde acaba el anterior.

| Posición | Tipo | Campo |
|---|---|---|
| `0x00` | 37 B | «Copyright (c)1996 Dinamic Multimedia» y un `0x00` |
| `0x25` | u8 | Tipo: `0x2A` España, `0x2D` las otras quince |
| `0x26` | u16 | Versión: **402**. Con otro valor el juego dice «Version del fichero de datos incorrecta» |
| `0x28` | u16 | Idioma: **0**. Con otro, «Idioma del fichero de datos incorrecta» |
| `0x2A` | 3 × st | Nombre, nombre largo, capital |
| | u16 | Población, en millones |
| | u32 | Superficie, en km² |
| | 3 × st | Federación, presidente, dirección |
| | u16 | Año de fundación de la federación |
| | st | Desconocido: «-» en las 16. El juego lo lee y no lo enseña |
| | u32 | Desconocido: 0 en las 16. Igual |
| | 4 × u32 | Clubes, jugadores federados, entrenadores, árbitros |
| | 42 × 3 st | Historial: participó («SI» / «NO »), fase previa (grupo y puesto, o « Anfitrión»), resultado. 15 Mundiales (1930-1994), 9 Eurocopas (1960-1992) y 18 Juegos Olímpicos (1908-1992), en ese orden |
| | st | Nombre en mayúsculas. El juego copia como mucho 23 caracteres |
| | 176 B | Táctica: 11 jugadores × 8 `u16`, en la rejilla de 16 × 9 de PCF 4.0 |
| | registros | Seleccionador y jugadores, cada uno detrás de una etiqueta |

### Las etiquetas de registro

Detrás de la táctica viene una serie de registros, cada uno precedido de una etiqueta `u16`:

| Etiqueta | En bytes | Qué viene detrás |
|---|---|---|
| `0x0200` | `00 02` | Un seleccionador |
| `0x0100` | `00 01` | Un jugador |
| `0x0000` | `00 00` | Fin del fichero |

El juego lee primero los seleccionadores mientras la etiqueta sea `0x0200` y luego los jugadores hasta encontrar `0x0000`. Tres consecuencias:

- El `00` que parece «fin de registro» es en realidad el byte bajo de la etiqueta siguiente.
- El lector de jugadores lee siempre al menos uno: una selección sin jugadores no se puede escribir.
- Si hubiera varios seleccionadores, el juego se quedaría con el último. Las 16 traen exactamente uno.

### El seleccionador (tras `0x0200`)

| Tipo | Campo |
|---|---|
| u16 | Id (0 en los dieciséis) |
| st | Nombre corto |
| st | Nombre largo |
| líneas | Biografía |

### El jugador (tras `0x0100`)

| Tipo | Campo | Notas |
|---|---|---|
| u16 | Id | **Global**: el de un convocado de España es el mismo que tiene en la bolsa, y da nombre a su foto (`J95NNNNN.DFG`) |
| u8 | Dorsal | El juego solo lo pinta (`%d`); no le pone rango |
| st | Nombre corto | |
| st | Nombre largo | |
| u8 | Alineación | 1-11 titulares, 12-16 banquillo, 17 en adelante fuera del partido. El juego busca a los jugadores por este número |
| 6 × u8 | Demarcaciones | 1-18; 0 = vacía. Misma tabla de dieciocho que el resto del catálogo |
| u8 | Piel | 0 blanca, 1 negra, 2 mulata |
| u8 | Pelo | 0 rubio, 1 calvo, 2 negro, 3 canoso, 4 pelirrojo, 5 castaño |
| u8 | Puesto | 0 portero, 1 defensa, 2 medio, 3 delantero |
| st | Lugar de nacimiento | |
| 3 × u8 | Día, mes, año − 1900 | |
| st | Procedencia | El club, como texto |
| st | Internacionalidades | **Texto**, no número |
| u8 | Altura | cm |
| u8 | Peso | kg |
| líneas | Comentario | |
| 4 × u8 | Medias | Velocidad, resistencia, agresividad, calidad |
| 4 × u8 | Habilidades | 0 o 1: técnica, remate, pase, tiro |

La media que enseña la pantalla de la bolsa es la suma de las cuatro medias entre cuatro.

En las 16 selecciones la alineación es una permutación de 1 a 22. En España coincide con el dorsal; en otras no.

Rarezas de los datos de fábrica, que conviene conservar si lo que quieres es una copia fiel: cuando no tenían la altura y el peso, pusieron el mes de nacimiento en los dos campos; Bulgaria repite el dorsal 21 y Dinamarca usa el 55.

## La bolsa: `EQ959999.DBC`

La lista de la que el modo Eurocopa del mánager deja elegir la convocatoria de España. El registro es **reducido**: sin biografía ni datos personales.

| Posición | Tipo | Campo |
|---|---|---|
| `0x00` | 37 B | La misma firma de 1996 y un `0x00` |
| `0x25` | u8 | `0x2A` |
| `0x26` | u16 | `40` |
| `0x28` | u16 | `0` |
| `0x2A` | registros | Detrás de la etiqueta `0x0100`; fin con `0x0000` |

El juego se salta esos 42 bytes de cabecera sin mirarlos. Cada registro de la bolsa:

| Tipo | Campo |
|---|---|
| st | Nombre corto |
| st | Nombre largo |
| u16 | Id (el mismo de la ficha y de la foto) |
| u16 | Club |
| u8 | Puesto |
| u8 | Piel |
| u8 | Pelo |
| 6 × u8 | Demarcaciones |
| 4 × u8 | Medias |
| 4 × u8 | Habilidades |

**Cómo distinguir la bolsa de una selección:** en la bolsa no hay cadenas de cabecera, así que en `0x2A` va directamente la etiqueta: `0x2A` = `00` y `0x2B` = `01`.

**El club** es el código de equipo de PCF 4.0. El mánager lo traduce con su propia tabla (en memoria, en `0x45C234`: `u16` código, `u16` 0 y un puntero al nombre; termina en `9999`). En el CD hay 22 clubes: 1 a 15, 17 a 21, 29 y 38. Un código que no esté en esa tabla sale como «-».

Los 22 convocados de España de fábrica están **también** en la bolsa, con el mismo id. Si se quitan de ella, el juego no deja volver a elegirlos.

### Cómo usa la bolsa el juego

La pantalla de la bolsa tiene **22 huecos**, rotulados del 1 al 22. Al elegir a un jugador, el juego **sobrescribe el n-ésimo jugador ya cargado de `EQ958900.DBC`** con los datos de la bolsa y le pone dorsal = alineación = número de hueco. No deja elegir dos veces el mismo id («El jugador ya está seleccionado»).

De ahí salen dos reglas:

- **España tiene que tener 22 jugadores** en su fichero: son los huecos sobre los que se escribe la elección.
- En ese modo el dorsal no se elige: es el orden de selección.

## El seguimiento: `EQ9589NN.SEG`

Lo lee `DBASE.DAT`, la base de datos de consulta, junto a cada `.DBC`. Es un bloque por jugador **en el orden del `.DBC`**: registros de 6 bytes, uno por partido, y un `0xFF` al final del bloque.

| Byte | Campo |
|---|---|
| 0 | Convocado (0 o 1) |
| 1 | Minutos (90; 120 con prórroga) |
| 2 | Goles |
| 3 | Titular (los suplentes que entran llevan 0) |
| 4 | Amarillas |
| 5 | Rojas |

Un bloque vacío —solo el `0xFF`— quiere decir que el jugador no jugó el torneo.

El número de registros es el de partidos de su selección: 3 las eliminadas en la fase de grupos, 4 cuartos, 5 semifinales y 6 las dos finalistas. `DBASE.DAT` guarda los registros en un hueco de 48 bytes del jugador, así que **el máximo son 8 partidos**.

**El `.SEG` va por posición.** Si reordenas, quitas o añades jugadores en el `.DBC`, hay que rehacer el `.SEG` en el mismo orden; si no, cada estadística acaba en otro jugador. Un jugador nuevo lleva un bloque vacío.

## Límites

| Qué | Límite | Por qué |
|---|---|---|
| Jugadores por selección | 22 | La pantalla de convocatoria tiene 22 huecos. El lector admite otro número, pero el mánager trabaja con 22 |
| Titulares | 11 | Alineación 1-11 |
| Banquillo | 5 | Alineación 12-16; el mánager compara con `0x0C` y `0x11` |
| Alineación | 1..N sin huecos ni repetidos | El juego busca por ese número |
| Dorsal | un byte | Sin rango propio. En el CD van de 1 a 22 salvo el 55; lo prudente es 1-99 sin repetir |
| Partidos en el `.SEG` | 8 por jugador | Hueco de 48 bytes |
| Seleccionadores | 1 | Con más, el juego usa el último |
| Cadena | 255 bytes | Longitud en un `u8` |

Los jugadores que entran desde la bolsa no tienen foto, igual que en el juego original.

## Cuántos registros trae

| Fichero | Tamaño | Jugadores |
|---|---|---|
| `EQ958900.DBC` (España) | 104.760 | 22 |
| `EQ958901-15.DBC` | entre 29.846 y 84.733 | 22 cada una |
| `EQ959999.DBC` (bolsa) | 25.301 | 447 |

Si tu lector no saca 352 jugadores en las dieciséis selecciones y 447 en la bolsa, se ha saltado algo. La prueba que lo cierra: lee los 17 `.DBC` y los 16 `.SEG`, vuelve a escribirlos sin cambiar nada y compara. Tienen que salir idénticos byte a byte.
