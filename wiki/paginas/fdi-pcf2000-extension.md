# PCF 2000 con la Extensión: el otro ejecutable

Con la Extensión instalada, PCF 2000 **no arranca el `manager.exe` de la carpeta principal**, sino `Extension\MANAGER.EXE`. Es otro ejecutable, compilado para la temporada 2000-01: tiene las mismas tablas que el de la raíz, pero en otras posiciones y con los equipos de esa temporada. Lo que se cambie en el de la raíz no llega al juego. Esta página recoge lo localizado en el de la Extensión y cómo se relaciona con los ficheros de datos.

> Los cambios de esta página modifican reglas de juego en el ejecutable de tu propia copia. No se distribuye ningún ejecutable modificado.

## Cómo se distingue cada ejecutable

**Por el tamaño y por el sello de fecha de la cabecera PE**, los dos a la vez. El sello son los cuatro bytes que siguen a la firma `PE\0\0` más cuatro (cabecera PE + 8); la posición de la cabecera está en `0x3C`.

| Fichero | Tamaño | Sello PE | Temporada |
|---|---|---|---|
| `manager.exe` (raíz) | 5.115.904 | `0x3846FAF9` | 1999-00 |
| `Extension\MANAGER.EXE` | 5.591.040 | `0x39BA3588` | 2000-01 |

El tamaño solo no basta: un ejecutable del mismo tamaño con otro sello es otra compilación y no tiene nada en las mismas posiciones. Los dos son ejecutables **planos**: la posición en el fichero es la dirección en memoria menos `0x400000`. En el de la Extensión, la sección de código va del `0x1000` al `0x496000` del fichero.

La carpeta `Extension` trae además su propia copia de las DLL (`gfxwin.dll`, `d2s2.dll`, `Utils.dll`, `DCSF.dll`, `DCSFX.dll`, `dcd3d.dll`); `gfxwin.dll`, `d2s2.dll` y `Utils.dll` no miden lo mismo que las de la raíz. El ejecutable de la Extensión va con las de su carpeta.

## Cómo se confirma cada tabla

Las posiciones de esta página no se han copiado del ejecutable de la raíz con un desplazamiento: cada tabla se ha localizado de nuevo, y se comprueba así:

1. **Por el código que la usa.** En la sección de código hay **una sola** instrucción `push` con su dirección (`68` + la dirección en memoria, 4 bytes), casi siempre seguida del `push` con el número de plazas, en el mismo orden de funciones que en el de la raíz. Si el `push` no está, o está dos veces, la tabla no se toca.
2. **Por el rótulo, en España.** Las tablas españolas van detrás de un texto fijo: Primera, detrás de la plantilla de calendario `%c:actliga\CREY_%03u.CPT`; Segunda, detrás de `LIGA1`; la 2ªB, detrás de `LIGA2`. La tabla empieza en el primer múltiplo de 4 después del cero que cierra el texto, saltando los punteros que haya entre medias. La regla es la misma en los dos ejecutables.
3. **Por el contenido.** Las plazas son equipos de su país, sin repetidos. En España casan con la 2000-01: el Sevilla, el Betis y el Atlético en Segunda; Osasuna, Villarreal y Las Palmas en Primera.

## Divisiones

Las mismas dieciocho divisiones y el mismo número de plazas que en el de la raíz:

| División | Extensión | Raíz | Plazas |
|---|---|---|---|
| Primera | `0x5340BC` | `0x4AC6A4` | 20 |
| Segunda | `0x53423C` | `0x4AC880` | 22 |
| 2ªB, grupos I a IV | `0x534290`, y cada 40 bytes | `0x4AC944`, y cada 40 bytes | 20 cada uno |
| Premier League | `0x532138` | `0x4AA344` | 20 |
| Division One · Two · Three | `0x531E94` · `0x532190` · `0x5321F0` | `0x4A9FC0` · `0x4AA41C` · `0x4AA4E4` | 24 cada una |
| Serie A · Serie B | `0x53284C` · `0x532A1C` | `0x4AACAC` · `0x4AAECC` | 18 · 20 |
| Serie C1, grupos A y B | `0x532A80` · `0x532AA4` | `0x4AAF88` · `0x4AAFAC` | 18 cada uno |
| Division 1 · 2 (Francia) | `0x535D9C` · `0x535DE8` | `0x4AE194` · `0x4AE234` | 18 · 20 |
| Bundesliga 1 · 2 | `0x535FE8` · `0x536018` | `0x4AE494` · `0x4AE518` | 18 · 18 |

**Cada división aparece más de una vez** en el ejecutable de la Extensión: la secuencia exacta de cada tabla sale dos veces (Primera, 2ªB, Serie A, Serie B, C1), tres (Segunda, Premier, Division One, Francia, Alemania) o cuatro (Division Two y Three). Por analogía con los otros ejecutables, las copias serían las copas que siguen a la liga; una por una está **sin confirmar**. Como en el resto de ejecutables, hay que buscar la secuencia original completa y sustituirla en todas partes; si no, la copa sigue con los clubes de antes.

Comprobado en el juego: con Primera y Segunda cambiadas en `0x5340BC` y `0x53423C`, el Sevilla sale en Primera en el sitio del Rayo.

Argentina sigue sin localizar, igual que en el de la raíz.

## Copas y listas de equipos

Las posiciones son las de la primera plaza; cada plaza, dos bytes.

| Tabla | Extensión | Raíz | Plazas |
|---|---|---|---|
| Copa del Rey: finalistas del año anterior y clubes de 1ª y 2ª | `0x533DF8` | `0x4AC3C4` | 2 + 42 |
| Copa del Rey: clubes de 2ªB | `0x533EA4` | `0x4AC46C` | 68 · 67 |
| Copa de la Liga alemana | `0x4AE348` | `0x44C4B0` | 6 |
| Equipos europeos por país (lista fija) | `0x4ACFB4` | `0x44B3F4` | 120 |
| Equipos europeos, bloque de 16 (lista fija) | `0x4AD0A4` | `0x44B4E4` | 16 |
| Grandes del mundo (lista fija) | `0x4A3C00` | `0x443880` | 33 |

- **Copa del Rey.** Va detrás del rótulo `VMADRID_` (en `0x533DEC` en el de la Extensión), como en el de la raíz. Las dos primeras plazas son los finalistas del año anterior: en la Extensión, Espanyol y Atlético (la final del 2000); en la raíz, Barcelona y Mallorca. Las 42 siguientes son los clubes de Primera y Segunda. La segunda tabla tiene **68** plazas en la Extensión, que acaban justo donde empieza un rótulo `RONDA`; en la raíz son 67.
- **Copa de la Liga alemana.** Seis clubes alemanes entre los punteros de una tabla de funciones. Es la única tabla con esa forma en los dos ejecutables.
- **Las tres listas fijas** están byte a byte en los dos ejecutables, una vez en cada uno. Son las mismas que se arrastran de una edición a otra (ver [el ejecutable en 7, 2000 y 2001](fdi-manager.html)).

## Economía

Los mismos dos bloques que en el de la raíz, con los **mismos valores de fábrica**, una sola vez cada uno. Cada valor es un número de 4 bytes, en pesetas; la estructura es la de [el ejecutable en 7, 2000 y 2001](fdi-manager.html).

| Bloque | Extensión | Raíz |
|---|---|---|
| Merchandising (12 productos) | `0x49EE64` | `0x433CAC` |
| Precios de entradas y abonos (16 valores) | `0x49F974` | `0x43F050` |

De fábrica, en los dos: entradas de 2.500, 3.500, 5.000 y 8.000 como máximo y 1.000, 2.500, 3.500 y 5.000 como mínimo; abonos de 50.000, 70.000, 100.000 y 140.000 como máximo y 20.000, 35.000, 50.000 y 80.000 como mínimo (grada, tribuna, palco y VIP).

## Topes

| Tope | Posiciones (1 byte cada una) | De fábrica |
|---|---|---|
| Ofertas por semana | `0xEB73D`, `0xEBA30`, `0xEF404`, `0xEF425` | 4 |
| Jugadores cedidos a la vez | `0xEB77A` | 4 |

Como en la raíz, las ofertas son **dos comprobaciones y el número del aviso**, dos veces: en `0xEB73D` y `0xEF404` el número es el de una comparación `cmp eax, 4` (`83 F8 04`); en `0xEBA30` y `0xEF425`, el de un `push 4` (`6A 04`) que acompaña al texto «La directiva sólo te deja hacer %u ofertas.». El contador del objeto está aquí en `+0x1F0`, no en `+0x298`. Los cedidos son otra comparación `cmp eax, 4`.

Antes de escribir, comprueba los siete bytes que van delante de cada sitio. Si no son estos, no es el ejecutable de fábrica y no se toca ese tope:

| Sitio | Siete bytes anteriores |
|---|---|
| `0xEB73D` | `E8 B5 58 FA FF 83 F8` |
| `0xEBA30` | `8B 0D 18 42 94 00 6A` |
| `0xEF404` | `E8 EE 1B FA FF 83 F8` |
| `0xEF425` | `8B 0D 18 42 94 00 6A` |
| `0xEB77A` | `E8 68 28 FC FF 83 F8` |

### Lo que no está localizado

- **Extracomunitarios.** Las reglas son otras que en la raíz: no se puede fichar ninguno en 2ªB ni en la Serie C1, y hay cupos de 3, 4, 5 y 6. Además, los avisos van por variables globales y no por una función que devuelve el texto, así que la función del cupo no se puede reconocer con seguridad por el método de la raíz. Las funciones `0x2249C0` y `0x16DA70` de la raíz **no valen aquí**.
- **El arreglo del ojeador.** En la raíz es una sustitución de `E3 26` por `00 00` en posiciones pares, contada en 13 sitios. En el de la Extensión esos bytes salen en 11 sitios y no se sabe cuál corresponde a cuál. No se aplica.

## Nombres de las competiciones

Van en claro, en latin-1, terminados en cero, y se cambian en su hueco como en el resto de ejecutables. No coinciden del todo con los de la raíz:

| Nombre | Extensión | Raíz |
|---|---|---|
| `Primera División`, `Segunda División`, `Copa del Rey`, `SUPERCOPA DE ESPAÑA`, `Copa de la UEFA`, `Copa Intercontinental` | sí | sí |
| Siglas `Primera` y `Segunda` | sí | no |
| `SUPERCOPA DE EUROPA`, `Recopa` | no | sí |

## Fechas fijas

Se localizan por su forma, igual que en la raíz: `B1 mes`, `B8 año` (4 bytes) y una instrucción que guarda un día fijo (`C6 05` con dirección, o `C6 44 24`, seguida del día). En el de la Extensión salen **siete**, todas de la temporada 2000-01:

| Fecha | Mes en | Día en |
|---|---|---|
| 14-08-2000 | `0x15CB02` | `0x15CB0C` |
| 13-08-2000 | `0x167CE2` | `0x167CEC` |
| 11-02-2001 | `0x1718B2` | `0x1718BC` |
| 09-01-2001 | `0x1821D3` | `0x1821DD` |
| 09-01-2001 | `0x184113` | `0x18411D` |
| 03-09-2000 | `0x1AAE45` | `0x1AAE4F` |
| 12-09-2000 | `0x1E9072` | `0x1E907C` |

El año empieza dos bytes después del mes. Qué es cada fecha está **sin confirmar**, como en la raíz.

## Continentes

La misma tabla que en la raíz, localizada por la misma firma (`02 4B 05 0C 12 13 16 18 1B 1E`). En el de la Extensión empieza en `0x49D810`; en el de la raíz, en `0x4326C0`.

## Los ficheros de datos: base y extensión

PCF 2000 reparte la base en dos juegos de ficheros en `DBDAT`: los de la temporada 99 (la base) y los de la 00 (la Extensión). Comparten códigos de equipo.

| Datos | Base (`…99022.fdi`) | Extensión (`…00022.fdi`) |
|---|---|---|
| Equipos (`eq`) | 2.012.942 bytes · 985 equipos | 2.143.005 bytes · 1.051 equipos |
| Jugadores (`jug`) | 11.271.121 | 9.776.598 |
| Entrenadores (`ent`) | 890.146 | 641.856 |
| Estadios (`est`) | 41.031 | 43.390 |

De los equipos, 960 están en los dos ficheros, 91 solo en `eq00` y 25 solo en `eq99` (20 de ellos españoles, sobre todo filiales de 2ªB). Si un código está en los dos, manda el de `eq00`.

**El ejecutable de la Extensión no usa de fábrica ningún equipo que solo esté en `eq99`**: todas las plazas de sus divisiones y copas son equipos de `eq00`. El de la raíz sí usa 20.

El juego con la Extensión lee los equipos de `eq00`. Un equipo que solo está en `eq99` y se mete en una división o una copa del ejecutable sale en el juego como **una fila en blanco** en esa división. Visto en el juego; si el juego lee también algo de `eq99` está **sin confirmar**.

## En Houdini

Desde la versión 1.26.1228.1925, Houdini reconoce el ejecutable de la Extensión por tamaño y sello, lee y escribe `Extension\MANAGER.EXE` y lo mete en el mod dentro de `Extension/`, con sus DLL. El de la raíz ya no va en el mod. Lo que no está localizado en el de la Extensión (ojeador y extracomunitarios) no se ofrece para él.

**En curso, sin publicar:**

- **Equipos de la base en una competición.** Un equipo que solo está en `eq99` y el mod mete en una división o una copa se escribe también en `eq00`, con sus jugadores, entrenadores y estadio que vengan de `eq99`. En `eq99` sigue estando. Los equipos de `eq99` que no juegan nada se quedan solo ahí, como de fábrica.
- **Aviso por ejecutable equivocado.** Si la copia del juego con la que se trabaja no trae `Extension\MANAGER.EXE` tal como viene en su CD (falta o está modificado), los cambios se escriben en el `manager.exe` de la raíz, que el juego no arranca. Se avisará al generar el mod de que las divisiones, las copas y el resto de cambios del ejecutable no llegarán al juego. Las plantillas, los equipos y las imágenes sí llegan.
