# PC Basket 4.0 y 4.5: los formatos

Cómo están hechos por dentro la base de equipos y jugadores, los gráficos de los menús, los retratos y escudos del partido, el marcador, las equipaciones y las partidas guardadas. Vale para las dos ediciones salvo donde se indica; las diferencias entre ellas están en la página del mapa de ficheros.

Todos los números van en *little-endian* salvo que se diga otra cosa. Todas las posiciones son **posiciones en el fichero**.

## `BASKET96.DBC`: la base

### Las cadenas

Cada cadena es **un byte de longitud y el texto con XOR `0x61`**. Los nombres van en Latin-1; los textos largos (biografías, historia del club), en CP437. Como cada cadena lleva su longitud delante, **pueden crecer o encoger**: no hay índice ni posiciones fijas que repuntar. El tope es 255 bytes por cadena.

Los textos de varias líneas son **un `u16` con el número de líneas** y, detrás, una cadena por línea.

### La estructura general

| Posición | Tamaño | Qué es |
|---|---|---|
| `0x00` | `0x34` | El texto `PC BASKET v4.x Copyright (c)1996 Dinamic Multimedia` y un salto de línea |
| `0x34` | 2 | Un `u16` (`0x000F` en los dos CD) |
| `0x36` | variable | Los equipos, uno detrás de otro |
| final | 32 | 8 punteros `u32` al DGF. Se conservan tal cual |

**La clase de cada equipo no está escrita.** Van en orden: primero los de la ACB, luego los de Europa y por último «ESTRELLAS NBA». La clase cambia el registro (cuántos punteros gráficos lleva y si lleva estadísticas), así que se reconoce porque solo una de las lecturas sale coherente.

| Clase | Punteros gráficos | Estadísticas de equipo |
|---|---|---|
| ACB | 12 | sí |
| Europa | 9 | no |
| All-Star («ESTRELLAS NBA») | 2 | no |

### El registro de equipo

| Campo | Tipo |
|---|---|
| Nombre de los menús | cadena |
| Nombre largo | cadena |
| Punteros gráficos | 12, 9 o 2 × `u32` |
| Nombre oficial | cadena |
| Dirección | cadena |
| Pabellón | cadena |
| Aforo | `u16` |
| Presidente | cadena |
| Patrocinador | cadena |
| Presupuesto, en pesetas | `u32` |
| Historia | líneas |
| El nombre de los menús, repetido | cadena |
| Palmarés | 26 bytes (25 en 4.0); el reparto no está confirmado |
| Estadísticas del equipo | 15 × `u16`, solo en la ACB |
| Entrenador: nombre y nombre corto | 2 cadenas |
| Entrenador: foto (124×182) y cara (24×24) | 2 × `u32`, punteros al DGF |
| Entrenador: biografía | líneas |
| Número de jugadores | `u8` |
| Jugadores | uno detrás de otro |

Si cambias el nombre de los menús, cambia también la copia que va antes del palmarés. De fábrica cada equipo trae entre 9 y 21 jugadores.

### El registro de jugador

| Campo | Tipo |
|---|---|
| Nombre completo | cadena |
| Nombre corto | cadena |
| Nombre de listado, el de las listas y el partido | cadena |
| Foto de la ficha (124×182) y cara de la previa (24×24) | 2 × `u32`, punteros al DGF; **1 = no tiene** |
| Biografía | líneas |
| Dorsal | `u8` |
| Posición: 0 base, 1 escolta, 2 alero, 3 ala-pívot, 4 pívot | `u8` |
| Altura, en centímetros menos 100 | `u8` |
| Peso | `u8` |
| Lugar de nacimiento | cadena |
| Fecha de nacimiento, `dd-mm-aa` o `-` | cadena |
| Valor, en millones de pesetas | `u16` |
| Procedencia | cadena |
| Atributos | 21 bytes (20 en 4.0) |
| Equipo | cadena |
| Estadísticas de la temporada: 15 de liga regular y 15 de play-off | 30 × `u16` |
| Historial: por cada temporada, `u8` año (95 = 1995-96), cadena equipo y 30 × `u16` | repetido |
| Fin del jugador | `u8` = `0xF0` |

Como el historial termina en `0xF0`, **ningún año de temporada puede valer 240**.

Las 15 estadísticas, en orden: tiros de 2 conseguidos e intentados, de 3 conseguidos e intentados, libres conseguidos e intentados, rebotes defensivos, rebotes ofensivos, asistencias, tapones, balones robados, balones perdidos, minutos, partidos y faltas personales.

**Los atributos** (posición dentro de los 21 bytes del 4.5):

| Byte | Qué es |
|---|---|
| 0 | Extranjero (distinto de cero = sí) |
| 1 | Piel |
| 2 | Pelo |
| 3 | Color del pelo |
| 5 | Barba |
| 6-9 | Las cuatro valoraciones, de 0 a 100 |
| 10 | Orden en la plantilla; 1 a 5 = quinteto titular |
| 11-18 | Parámetros sin confirmar |
| 4, 19, 20 | Sin confirmar |

### Reglas que conviene respetar

Las comprobó en el juego el editor de bodickerdev:

- **El nombre de listado**: 15 caracteres como máximo y solo letras que el juego sabe pintar (A-Z, a-z, vocales con tilde, ñ, ç, espacio y `" ' , - .`). Con otras, el juego se cuelga al enseñar la ficha con foto.
- **Las fichas del All-Star, mínimas**: biografía de una línea y lugar, fecha y procedencia `-`. Si no, el mánager desborda la memoria y la pantalla All Stars sale con basura.
- **La fecha de nacimiento**: `dd-mm-aa` o `-`.

## `BASKET96.DGF`: los gráficos de los menús

Imágenes de **16 colores en 4 planos de bits entrelazados por línea**, cada una con su cabecera de 58 bytes:

| Posición | Tamaño | Qué es |
|---|---|---|
| 0 | 2 | `00 10`: marca de imagen |
| 2 | 48 | La paleta de la imagen: 16 colores RGB |
| 50 | 1 | Sin confirmar (`01` en todas las del CD) |
| 51 | 1 | Ancho |
| 52 | 2 | Alto, **big-endian** |
| 54 | 2 | Número de planos, **big-endian** (4) |
| 58 | | Píxeles |

Cada línea son los cuatro planos seguidos, y cada plano ocupa `(ancho + 7) / 8` bytes, de izquierda a derecha y del bit alto al bajo. El plano *p* aporta el bit *p* del índice de color. **Los bits de relleno tras el ancho no siempre son cero** (en 41 imágenes del 4.5 no lo son): para que el fichero salga idéntico, se dejan como estaban.

La base apunta cada imagen por su posición, así que **una imagen se cambia sin mover nada, pero con el mismo ancho y alto**.

**Colores.** La foto de la ficha y los escudos de los menús usan los 16 colores de la paleta global del juego **menos el 1 y el 2**, que cambian según la pantalla. La cara de la previa lleva su propia paleta en la cabecera; una cara toda en negro es una cara que el juego no enseña.

### Qué es cada puntero de un equipo

Medido en los dos CD:

| Clase | Puntero | Qué es | Medida |
|---|---|---|---|
| ACB | 0 y 1 | Escudo grande y su máscara | variable, entre 59 y 136 de ancho |
| ACB | 2 y 3 | Escudo mediano y su máscara | variable, unos 23-47 × 34-63 |
| ACB | 4 y 5 | Escudo pequeño de las clasificaciones y su máscara, **2 píxeles mayor** (contorno de 1 píxel) | unos 12-23 × 17-27 |
| ACB | 6 | Una imagen grande de uso sin confirmar | 188×140 (algunas 180×140) |
| ACB | 7 | La camiseta de los menús | 71×36 |
| ACB | 8 a 11 | Cuatro figuras de jugador | 23×73 y 26×87, alternas |
| Europa | 0 y 1 | Escudo y su máscara | unos 31-44 × 30-55 |
| Europa | 2 y 3 | Escudo pequeño y su máscara | unos 16-25 × 17-28 |
| Europa | 4 | La camiseta | 71×36 |
| Europa | 5 a 8 | Cuatro figuras | 23×73 y 26×87 |
| All-Star | 0 | Escudo, sin máscara | 44×55 |
| All-Star | 1 | Sin confirmar | 71×36 |

En las máscaras, 15 = se ve y 0 = transparente. Los punteros de equipo pueden valer 0 (la primera imagen del fichero); en los de jugador, 1 significa «no tiene».

**Las fotos de la ficha son pocas**: en el 4.5 solo 129 de los 574 jugadores tienen; en el 4.0, 189 de 582. A un jugador sin foto no se le puede poner, porque no hay imagen a la que apuntar. **La cara de la previa la tienen todos**, aunque muchas están en negro.

## `CARAS.BIN`: retratos del marcador

Sin cabecera: imágenes seguidas, cada una con **`u16` ancho, `u16` alto y los píxeles** (8 bits, un byte por píxel). Casi todas son de 24×24; en el 4.5 hay una de 23×24.

| Imágenes | Qué son |
|---|---|
| Desde 0 | Los retratos de la ACB: **equipo × 12 + puesto** del jugador en el DBC. Solo los 12 primeros de cada equipo tienen retrato |
| Desde 216 (240 en el 4.0) | El escudo pequeño del marcador de cada equipo que no es de la ACB: **216 + equipo − 18** (en el 4.0, 240 + equipo − 20) |

El retrato va ligado al **puesto** del jugador dentro de su equipo, no al jugador: si reordenas la plantilla, el retrato se queda en el puesto.

Usan **la paleta del partido**. En los retratos, el color 180 (negro) es el fondo y un retrato todo de ese color es «sin foto»; el 105 (blanco) es un hueco sin jugador. Los escudos del marcador tienen el fondo en el color 137, y las imágenes 249 a 251 del 4.5 son huecos de ese color.

Para que un retrato nuevo no cambie de color de un partido a otro, conviene usar solo los colores de piel, pelo y grises que ya usan los retratos de fábrica, **no los de las equipaciones**: esos índices cambian con cada partido.

## `ESCUDOS.BIN`: escudos del partido

Imágenes seguidas, cada una con **`u16` ancho, `u16` alto, `u32` tamaño y los píxeles**; el tamaño es siempre ancho × alto. Todas son de **44×46**. El escudo del equipo *n* del DBC es la imagen *n*. Usan la paleta del partido y **el color 0 es transparente**.

## `CAMPO800.BIN`: la paleta del partido

Es un PCX. Sus últimos 769 bytes son la marca `0x0C` y **768 bytes de paleta** (256 colores RGB). Es la paleta de `CARAS.BIN`, `ESCUDOS.BIN` y los sprites `*.EMP`.

## `MANAGER.DAT`: el marcador

Los nombres del marcador van seguidos, **12 caracteres cada uno, centrados con espacios y en mayúsculas**, desde `0x5C07C` en el 4.5 (`0x5A9C4` en el 4.0). El primero es ` BARCELONA  `. Los primeros siguen el orden del DBC; detrás de los clubes van tres combinados: `SEL. EUROPEA`, `EQUIPO USA` y `EQUIPO ACB`. Son 53 en el 4.5 y 55 en el 4.0. «ESTRELLAS NBA», el último equipo del DBC, no tiene nombre propio en el marcador: detrás del último club europeo vienen directamente los combinados.

Se cambian en su sitio: nunca más de 12 caracteres, rellenando con espacios.

## `MANAGER.DAT`: las equipaciones del partido

Los sprites del partido (`*.EMP`, 8 bits) pintan **la ropa con los índices 1 a 48 y la piel con los 49 a 55**. Al empezar el partido, el juego copia los 48 bytes de la equipación del equipo como tabla de traducción: el índice *k* + 1 del sprite sale con el color `equipación[k]` de la paleta del partido.

| Qué | 4.5 | 4.0 |
|---|---|---|
| Tabla de equipaciones, 48 bytes por registro | `0x53444` | `0x51C4C` |
| Registros de la equipación principal, en el orden del marcador | 0 a 52 | 0 a 54 |
| Registros de la alternativa: la del equipo *n* es la *n* + 53 (o + 55) | 53 a 105 | 55 a 109 |
| Matriz de choques, 64 × 64 bytes | `0x552E4` | `0x53BAC` |

**Choques.** El byte `local × 64 + visitante` de la matriz, si no es cero, hace que **el visitante salga con la alternativa**.

**La piel.** Los siete colores de los índices 49 a 55 están en una tabla a la que apunta el `u32` de `0x52CCC` (`0x514B4` en el 4.0), relativo al objeto de datos del ejecutable (`0x38800`; `0x37000` en el 4.0).

Antes de escribir, comprueba que es el ejecutable que esperas: el código que lee la tabla (`lea esi, [eax+0x1AC44]` en el 4.5) está en `0x26395` con los bytes `8D B0 44 AC 01 00` (en el 4.0, `0x25B95` y `8D B0 4C AC 01 00`).

### Las zonas de la ropa

Qué pinta cada uno de los 48 bytes:

| Bytes | Zona |
|---|---|
| 0-4 | Camiseta, mitad 1 (5 tonos, de claro a oscuro) |
| 15-19 | Camiseta, mitad 2 (5 tonos) |
| 5-9 y 36-40 | Número y dibujos del pecho 1 (5 tonos, dos veces) |
| 10-14 y 41-45 | Número y dibujos del pecho 2 (5 tonos, dos veces) |
| 20 | Cuello |
| 21 | Sisas y bajo de la camiseta |
| 46-47 | Costados de la camiseta |
| 22-26 | Pantalón (5 tonos) |
| 27 | Franja del pantalón |
| 28 | Bajo del pantalón |
| 29-35 | Calcetines y zapatillas: no se tocan |

**Usa solo los colores que ya usa la tabla de fábrica.** Hay índices de la paleta del partido que dependen del pabellón; los que ya salen en las equipaciones originales son seguros.

### Los sprites `*.EMP`

Bloques seguidos de **`u16` ancho, `u16` alto, `u32` tamaño y los píxeles** (8 bits). Para ver una equipación sirven el primer fotograma de `TLIBRE.EMP` (de frente) y de `CORRER.EMP` (de espaldas), y el séptimo de `PASEPEC2.EMP` (de lado).

### La camiseta y las figuras de los menús

No salen de la tabla del partido: son las imágenes 7 a 11 (ACB) o 4 a 8 (Europa) del DGF, en 16 colores. Si cambias la equipación del partido, esas imágenes no cambian solas.

## Las partidas guardadas: logros

Esto **solo se lee**. Las partidas que el juego graba al pulsar «Guardar» son `SAVE*/LIGAS*.DAT`, y de ellas se pueden sacar 13 logros del modo mánager; los que necesitan ver el partido en directo (triples y tapones en un partido) no están en la partida. Estructura descrita por el editor de bodickerdev para el **4.5**; aquí no se ha comprobado con partidas guardadas reales, y en el 4.0 no está descrita.

| Posición | Tamaño | Qué es |
|---|---|---|
| `0x0000` | 4 | Año de la temporada, `u32` |
| `0x0020` | 612 | Calendario: 34 jornadas × 9 partidos, pares de equipos 0-17 |
| `0x0280` | 4 | Títulos de la temporada anterior: +1 campeón, +3 subcampeón. `03 01 0C 00` = aún ninguno |
| `0x051C` | 50 × `0x52C` | Un bloque por equipo, en el orden del DBC |
| `0x11452` | 122 | Cuadro de play-off: 4 cuartos (2 equipos y 3 partidos), 2 semifinales y la final (2 equipos y 5 partidos). Cada partido, 2 × `u16`; `FFFF` = sin jugar |
| `0x119E2` | 612 | Resultados de la liga regular: 34 × 9 × 2 bytes; 0-0 = sin jugar |
| final | 4 | Copa de Europa: campeón, subcampeón, un byte sin confirmar y la marca `0x28` |

Dentro de cada bloque de equipo:

| Posición | Qué es |
|---|---|
| `+0x0C` | Nombre del mánager; `Ordenador` = equipo de la CPU |
| `+0x38` | 12 jugadores de `0x68` bytes; `0xFF` cierra la lista |

Y dentro de cada jugador: `+0` su índice en el equipo original, `+1` el equipo original y desde `+0x20` sus estadísticas de liga regular en `u16`, empezando por los robos. Las que cuentan para los logros son la 1 (tiros libres anotados), la 2 (de 2), la 3 (de 3), la 7 (rebotes) y la 8 (tapones); los puntos son la 1 + 2 × la 2 + 3 × la 3.

Un jugador cuyo equipo original no es el del bloque es un fichaje; si su equipo original es el 50, viene de «ESTRELLAS NBA».
