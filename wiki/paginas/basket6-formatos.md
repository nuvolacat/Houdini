# PC Basket 6.0 y 6.5: los formatos

Cómo están hechos por dentro `EQ022022.PKF`, los registros de equipo, entrenador y jugador, las medias, la lista de países y los PKF de fotos y escudos. Vale para las dos ediciones: el formato es el mismo.

Todos los números van en *little-endian*. Las posiciones dentro de un DBC son desde su primer byte.

## `EQ022022.PKF`: el contenedor

Es **el PKF de Dinamic de siempre**, el mismo de PCF 5.0 y 6.0: cabecera de 232 bytes y un índice con entradas `02` de 38 bytes (nombre cifrado, posición `u32` en `+26` y tamaño `u32` en `+30`), saltos `04` y fin `05`. Dentro hay **un DBC por equipo**, llamado `EQBAnnnn.DBC`; el número de cuatro cifras identifica al equipo y es el mismo de sus escudos.

| Números | Qué son |
|---|---|
| 0001 a 0021 | Los equipos con la ficha completa de la ACB en el 6.5 (0001 a 0018 en el 6.0) |
| Los siguientes, hasta 3001 | El resto de clubes, españoles y europeos, con la ficha corta |
| 9900 a 9965 | Selecciones y especiales: Selección USA, Selección Europea, ACB Stars, Libres, Juveniles |
| 9999 | Solo en el 6.5: un club europeo más |

Para cambiar un equipo: si el DBC nuevo **cabe en el sitio del viejo**, se escribe ahí; si no, **se añade al final del PKF** y se cambian la posición y el tamaño de su entrada. Sin cambios, el PKF sale idéntico byte a byte.

## El DBC de un equipo

**Todo va seguido, sin índice.** Las cadenas son **un `u16` de longitud y el texto en Latin-1 con XOR `0x61`**, así que pueden crecer o encoger; pero un DBC más largo ya no cabe en su sitio del PKF.

### Cabecera y datos del club

| Campo | Tipo |
|---|---|
| El texto `Copyright (c)1997 Dinamic Multimedia` | 36 bytes |
| Sin confirmar (cambian de un equipo a otro) | 6 bytes |
| Nombre corto | cadena |
| Pabellón | cadena |
| País, código de `PAISES.22` | `u8` |
| Aforo | `u16` |
| Sin confirmar | 2 bytes |
| Nombre largo | cadena |
| Apodo | cadena |
| Razón social | cadena |
| Dirección | cadena |
| Año de fundación | `u16` |

A partir de aquí hay **dos formatos de equipo**, y nada en el fichero dice cuál es: se sabe porque solo uno de los dos recorridos llega justo al último byte del DBC.

### Los equipos con ficha completa (la ACB)

| Campo | Tipo |
|---|---|
| Sin confirmar | 4 bytes |
| Presidente | cadena |
| Presupuesto, en millones | `u32` |
| Sin confirmar | `u32` |
| Patrocinador | cadena |
| Marca de ropa | cadena |
| Historia, palmarés, listas de anotadores y más datos, **no descritos** | hasta los entrenadores |
| Entrenadores | 1 o 2, justo antes del primer jugador |
| Jugadores | ficha completa |
| Fin | `0x00` |

Cada entrenador de la ACB:

| Campo | Tipo |
|---|---|
| Marca | `u8` = `0x02` |
| Número del entrenador, el de su foto `ENTnnnnn` | `u16` |
| Nombre corto | cadena |
| Nombre completo | cadena |
| Perfil, palmarés, historial (una línea por temporada), anecdotario y última temporada | 5 cadenas |

Como lo que va entre la marca de ropa y los entrenadores no está descrito, los entrenadores se localizan **desde el primer jugador hacia atrás**: cada uno termina justo donde empieza el siguiente.

### Los demás equipos (Europa, selecciones, libres)

| Campo | Tipo |
|---|---|
| Sin confirmar | 60 bytes |
| Marca | `u8` = `0x02` |
| Número del entrenador | `u16` |
| Nombre del entrenador | cadena |
| Jugadores | ficha corta |
| Fin | `0x00` |

### El registro de jugador

Cada jugador empieza por **`0x01`**; un `0x00` en su lugar cierra el equipo y es el último byte del DBC.

| Campo | Tipo |
|---|---|
| Marca | `u8` = `0x01` |
| Puntero, el de sus fotos `JUGnnnnn` | `u16` |
| Dorsal | `u8` |
| Nombre corto | cadena |
| Nombre largo | cadena |
| Orden en la plantilla | `u16` |
| Demarcación: 1 base, 2 escolta, 3 alero, 4 ala-pívot, 5 pívot | `u8` |
| Táctica | 8 bytes |
| País | `u8` |
| Piel | `u8` |
| Pelo, barba, un byte sin confirmar y **la demarcación menos 1** | 4 bytes |
| Día y mes de nacimiento | 2 × `u8` |
| Año de nacimiento | `u16` |
| Altura, en centímetros | `u8` |
| Peso, en kilos | `u8` |

En la **ficha completa** (los jugadores de los equipos de la ACB) siguen:

| Campo | Tipo |
|---|---|
| Procedencia | `u8` |
| Ciudad, club de procedencia y nacionalidad | 3 cadenas |
| Textos de la ficha | 7 cadenas |
| Número de temporadas *n* | `u16` |
| Temporadas: (*n* + 1) × 2 registros de 62 bytes (`u16` año y 30 × `u16`) | |

Y las dos fichas terminan igual: **las 11 medias**, un byte cada una, de 0 a 99.

**La demarcación va dos veces**: en su campo y, menos 1, en el cuarto de los 4 bytes de aspecto. Si la cambias, cambia las dos.

Un mismo puntero de foto puede salir en más de un jugador: en el 6.5 hay 240 repetidos.

### Las medias

| Byte | Media |
|---|---|
| 0 | Velocidad |
| 1 | Resistencia |
| 2 | Agresividad |
| 3 | Salto |
| 4 | La que el editor de referencia llama «oculta»; su efecto no está confirmado |
| 5 | Defensa |
| 6 | Tiro de 2 |
| 7 | Tiro de 3 |
| 8 | Tiros libres |
| 9 | Rebotes |
| 10 | Asistencias |

## `PAISES.22`: los países

Empieza por `DMLT`, un `u32` y un `u32` con el número de entradas. Desde la posición 12, una primera cadena que no es un país (en el fichero se leen los caracteres `9999`) y después **pares de nombre y código**: cadena con el mismo formato que en el DBC y `u32`. Un mismo código puede salir con dos nombres (`USA` y `ESTADOS UNIDOS`). España es el código 22.

## Los PKF de fotos y escudos

Son PKF del mismo formato, pero **cada miembro es un BMP de Windows completo** (cabecera `BM`, 8 bits, con su paleta de 256 colores), no los BMP sin paleta de PCF 5.0 y 6.0. **La paleta es la misma en todos los ficheros y en las dos ediciones**: los 20 colores fijos de Windows (10 al principio y 10 al final) y los del juego en medio. Las máscaras `_ALPHA` llevan una paleta de grises en la que el índice es el nivel.

| Fichero | Miembros | Medida | Fondo |
|---|---|---|---|
| `BIGFOTO.PKF` | `JUGnnnnn.BMP` y `ENTnnnnn.BMP` | 124×182 | |
| `MEDFOTO.PKF` | `JUGnnnnn.BMP` y `ENTnnnnn.BMP` | 60×88, con un marco blanco de 2 píxeles | |
| `MINIFOTO.PKF` | `JUGnnnnn.BMP` y `ENTnnnnn.BMP` | 36×40 | |
| `NANOFOTO.PKF` | `JUGnnnnn.BMP` y `ENTnnnnn.BMP` | 24×26, con marco | |
| `3DESC.PKF` | `EQBAnnnn.BMP` y `EQBAnnnn_ALPHA.BMP` | 120×120 | blanco |
| `MINIESC.PKF` | `EQBAnnnn.BMP` y `EQBAnnnn_ALPHA.BMP` | 54×70 (uno de 45×43) | negro |
| `NANOESC.PKF` | `EQBAnnnn.BMP` | 30×30; 36×36 en algunos | blanco; negro en los de 36×36 |
| `RIDIESC.PKF` | `EQBAnnnn.BMP` | 18×18; 16×20 en algunos | blanco; negro en los de 16×20 |

**Tres numeraciones distintas:**

- `JUGnnnnn` (cinco cifras) es **el puntero del jugador** en su DBC.
- `ENTnnnnn` es **el número del entrenador**. Es otra numeración: `ENT00148` y `JUG00148` no son la misma persona.
- `EQBAnnnn` es **el número del equipo**, el de su `EQBAnnnn.DBC`.

**Sin foto.** Los jugadores sin foto salen con `FOTO_GENERAL.BMP`, que está en los cuatro PKF de fotos.

**Las máscaras.** En `_ALPHA`, 255 se ve y 0 no, con el contorno difuminado: de ahí sale la sombra del escudo. No todos los escudos de `3DESC` y `MINIESC` tienen máscara.

**Rarezas de fábrica**, en las dos ediciones: dos fotos de `MINIFOTO.PKF` (`JUG00119` y `JUG00121`) son BMP de 24 bits, no de 8; y `NANOESC.PKF` lleva dentro un miembro que no es imagen, `LISTA.BAT`.

### Cambiar o añadir una imagen

- Un miembro cambiado **que mide lo mismo en bytes** va en su sitio.
- Si mide otra cosa, **va al final del fichero** y se cambian la posición y el tamaño de su entrada.
- **Uno nuevo** (un jugador que no tenía foto) se añade con **una sección de índice nueva al final**: el `05` de fin pasa a ser un salto `04` a la nueva sección, que lleva las entradas nuevas, su propio `05` y detrás las imágenes. Cada entrada nueva lleva el `u32` final a 1, como las de fábrica.

Conviene conservar la cabecera, la paleta y el relleno de filas del BMP que se sustituye, y cambiar solo los píxeles: así la paleta sigue siendo la del juego.
