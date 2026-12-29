# PCF Selección Española: qué hay dentro

Dinamic Multimedia sacó cuatro juegos de la Selección Española: **Eurocopa '96** (MS-DOS), **Mundial '98**, su actualización **Era Camacho** y **Europa 2000**. Se parecen por fuera y no comparten formato por dentro: cada uno toma la base de datos de una generación distinta del catálogo y la adapta a selecciones. Esta página dice cómo reconocer cada uno, qué ficheros importan y en qué página está el detalle.

> Documentación hecha por la comunidad con fines de interoperabilidad y modding. Trabaja siempre sobre tu propia copia del juego. El catálogo de Dinamic Multimedia es de sus titulares; este proyecto no está afiliado a ellos.

## Los cuatro de un vistazo

| | Eurocopa '96 | Mundial '98 | Era Camacho | Europa 2000 |
|---|---|---|---|---|
| Sistema | MS-DOS | Windows | Windows | Windows |
| Familia de la base | PCF 4.0, con registro propio | FDI con índice de longitud variable | igual que Mundial '98 | FDI de PCF 2000 (versión 800) |
| Base | un `.DBC` por selección | 3 FDI (+ sedes) | 3 FDI (+ sedes) | 4 FDI, temporada `99` |
| Programa del mánager | `MANAGER.DAT` | `MANAGSEL.EXE` | `MANAGSEL.EXE` (el mismo) | `manager.exe` |
| Selecciones | 16 | 68 + la bolsa | 32 + la bolsa | 51 + una reserva |
| Jugadores | 352 en las selecciones + 447 en la bolsa | 1.988 | 1.328 | 18.128 |
| Seleccionadores | 1 dentro de cada `.DBC` | 32 | 32 | 51 |
| Dorsal | lo pinta el juego; no hay pantalla para cambiarlo | el de la ficha, 1-50 | el de la ficha, 1-50 | de fábrica, el puesto en la alineación |
| Página | [Eurocopa '96](sel96.html) | [Mundial '98 y Era Camacho](sel98.html) | [Mundial '98 y Era Camacho](sel98.html) | [Europa 2000](sel2000.html) |

## Cómo se reconoce cada uno

Por un fichero clave de la base, unos ficheros que tienen que estar al lado y alguno que **no** tiene que estar (para no confundirlo con otro juego que use los mismos nombres). Con la base de fábrica, el SHA-1 del fichero clave dice la edición exacta.

| Juego | Fichero clave | Tienen que estar | No puede estar |
|---|---|---|---|
| Eurocopa '96 | `DBDAT/EQ958900.DBC` | `DBDAT/EQ959999.DBC`, `MANAGER.DAT` | `PCMANAG.DAT` |
| Mundial '98 | `DBDAT/EQ022022.FDI` | `DBDAT/JU022022.FDI`, `MANAGSEL.EXE` | `DBDAT/EQ022022.PKF` |
| Era Camacho | `DBDAT/EQ022022.FDI` | `DBDAT/JU022022.FDI`, `MANAGSEL.EXE` | `DBDAT/EQ022022.PKF` |
| Europa 2000 | `DBDAT/EQ99022.FDI` | `DBDAT/EST99022.FDI` (y el lanzador `pcse2000.exe`) | — |

Mundial '98 y la Era Camacho tienen **los mismos nombres de fichero y el mismo formato**: solo los separa el contenido. La Era Camacho es un parche de datos que se aplica sobre Mundial '98 y cambia la carpeta `DBDAT` (jugadores, selecciones, seleccionadores y sus fotos); `MANAGSEL.EXE` sigue siendo el mismo, byte a byte. En la práctica se distinguen por el número de fichas de `EQ022022.FDI`: 69 en Mundial '98, 33 en la Era Camacho.

Europa 2000 se parece mucho a PCF 2000 —mismos nombres de FDI, mismo contenedor—, y lo que la delata es el lanzador **`pcse2000.exe`** en la carpeta del juego. Su `manager.exe` es otro programa: ninguna posición del ejecutable de PCF 2000 vale para él.

Las mayúsculas de los nombres cambian de una copia a otra (`Ju022022.fdi` en Mundial '98, `ju022022.fdi` en la Era Camacho). Búscalos sin distinguir mayúsculas.

## Mapa de ficheros

### Eurocopa '96

| Fichero | Qué es |
|---|---|
| `DBDAT/EQ958900.DBC` … `EQ958915.DBC` | Las 16 selecciones, una por fichero, con su seleccionador y sus 22 jugadores dentro. `8900` = España |
| `DBDAT/EQ959999.DBC` | La **bolsa**: los 447 jugadores de la liga 95/96 entre los que se elige la convocatoria de España |
| `DBDAT/EQ958900.SEG` … `EQ958915.SEG` | El **seguimiento** del torneo real: partidos, minutos, goles y tarjetas de cada jugador |
| `DBDAT/BIGFOTO`, `MINIFOTO`, `MICROFOT` | Fotos de jugador, `J95NNNNN.DFG` con el id del jugador |
| `MANAGER.DAT` | El mánager (programa DOS) |
| `DBASE.DAT` | La base de datos de consulta; también lee los `.SEG` |

### Mundial '98 y Era Camacho

| Fichero | Qué es |
|---|---|
| `DBDAT/EQ022022.FDI` | Selecciones: federación, historial mundialista, estilo de juego, seleccionador y convocatoria |
| `DBDAT/JU022022.FDI` | Jugadores |
| `DBDAT/EN022022.FDI` | Seleccionadores |
| `DBDAT/SEDES98.FDI` | Sedes y estadios (56 fichas) |
| `DBDAT/*.PKF` | Gráficos: banderas, fotos, camisetas, textos |
| `MANAGSEL.EXE` | El mánager. Lleva escritas las fechas del torneo |
| `DBASESEL.EXE` | La base de datos de consulta |

### Europa 2000

| Fichero | Qué es |
|---|---|
| `DBDAT/eq99022.fdi` | Las 52 fichas de selección (51 y una reserva) |
| `DBDAT/jug99022.fdi` | 18.128 jugadores: las convocatorias y la bolsa de convocables |
| `DBDAT/ent99022.fdi` | 51 seleccionadores |
| `DBDAT/est99022.fdi` | 69 estadios |
| `DBDAT/banderas.pak`, `miniband.pak`, `aniband.pak` | Banderas: grande, pequeña y animada |
| `DBDAT/textos.pak` | Textos del juego, entre ellos el nombre de cada país |
| `manager.exe` | El mánager: fechas, grupos de clasificación, anfitriones y la regla del dorsal |

A diferencia de PCF 2000, Europa 2000 **solo tiene la base de temporada `99`**: no hay juego de ficheros `00` ni extensión que fusionar.

## Lo que cada uno no tiene en datos

Una parte del torneo no está en la base, sino en el programa:

- **Las fechas.** En Mundial '98 y Europa 2000 cada fecha del calendario va escrita en el código del mánager. Moverlas es cambiar inmediatos de su mismo tamaño; se mueven siempre 28 años para que cada partido caiga en el mismo día de la semana.
- **Quién juega.** En Europa 2000 la clasificación (anfitriones y nueve grupos de tamaño fijo) son tablas de `manager.exe`.
- **El nombre del torneo.** «MUNDIAL '98» es un gráfico; en Europa 2000 «EUROPA 2000» y «Liguilla» son cadenas del ejecutable.

En Eurocopa '96 no se ha localizado nada de esto en `MANAGER.DAT`: sus páginas solo cubren la base.

## La bolsa de convocables

Los cuatro tienen una reserva de jugadores españoles de la que sale la convocatoria de España, y cada uno la guarda a su manera:

| Juego | Dónde | Tamaño en el CD |
|---|---|---|
| Eurocopa '96 | fichero propio `EQ959999.DBC`, con registro reducido | 447 |
| Mundial '98 | ficha de equipo `9900` «Jugadores Españoles» | 636 |
| Era Camacho | ficha de equipo `9900` «Jugadores Españoles» | 623 |
| Europa 2000 | no hay lista: son los jugadores de nacionalidad española (`22`) que no están en ninguna convocatoria | 3.295 (de 3.318 españoles) |

Europa 2000 trae además una segunda ficha «España» con el código `9950` y la convocatoria vacía. No es una selección ni la bolsa: déjala como viene.
