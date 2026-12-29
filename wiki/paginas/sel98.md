# Mundial '98 y Era Camacho: selecciones, jugadores y seleccionadores

Mundial '98 y su actualización Era Camacho comparten formato y ejecutable. La base son ficheros FDI, como los de PCF 7, pero con **otro contenedor** y **otros registros**: no vale el lector de PCF 7 ni el de PCF 2000. Esta página cuenta el contenedor, los cuatro tipos de registro, cómo funcionan la convocatoria, los dorsales y la bolsa, y dónde guarda el ejecutable las fechas del torneo.

> Documentación hecha por la comunidad con fines de interoperabilidad y modding. Trabaja siempre sobre tu propia copia del juego. El catálogo de Dinamic Multimedia es de sus titulares; este proyecto no está afiliado a ellos.

## Los ficheros

| Fichero | Mundial '98 | Era Camacho | Qué guarda |
|---|---|---|---|
| `DBDAT/EQ022022.FDI` | 69 fichas · 37.597 B | 33 fichas · 23.394 B | Selecciones y la bolsa |
| `DBDAT/JU022022.FDI` | 1.988 fichas · 1.778.846 B | 1.328 fichas · 1.450.668 B | Jugadores |
| `DBDAT/EN022022.FDI` | 32 fichas · 89.415 B | 32 fichas · 89.928 B | Seleccionadores |
| `DBDAT/SEDES98.FDI` | 56 fichas · 22.779 B | igual | Sedes y estadios |
| `MANAGSEL.EXE` | 1.216.512 B | el mismo | El mánager |

La Era Camacho cambia los datos, no la estructura: los mismos cuatro registros, el mismo contenedor y el mismo `MANAGSEL.EXE`.

## El contenedor

Empieza igual que el de PCF 7 y a partir del índice cambia: **las entradas del índice no tienen tamaño fijo**.

| Posición | Tipo | Campo |
|---|---|---|
| `0x00` | 8 B | `DMFIv1.0` |
| `0x08` | 8 B | Ceros |
| `0x10` | u32 | Número de registros, n |
| `0x14` | n entradas | El índice |
| | | Los registros, seguidos, en el orden del índice |

Cada entrada del índice:

| Tipo | Campo |
|---|---|
| u32 | Código del registro |
| u8 | Longitud del nombre |
| bytes | Nombre en latin-1: `0001.DBC` (4 cifras) en selecciones y sedes, `00001.DBC` (5 cifras) en jugadores y seleccionadores |
| u32 | Inicio del registro en el fichero |
| u32 | Longitud del registro |

Una entrada ocupa 13 bytes más el nombre. El juego encuentra cada registro por su inicio y su longitud, así que al reescribir basta con recalcular los dos: los registros pueden crecer o encoger.

**El índice va ordenado por código** en los cuatro ficheros, y en el de seleccionadores no es una casualidad: el mánager busca en él con una búsqueda binaria (ver más abajo). Si añades fichas, ponlas al final con códigos mayores que el último.

## El texto y la suma de longitudes

- **Cadena:** `u16` de longitud y los bytes con `XOR 0x61`, en latin-1.
- **Suma de longitudes:** jugador, selección y seleccionador empiezan con un `u16` que vale la suma de (longitud + 1) de ciertas cadenas del registro. Las que cuentan se dicen en cada registro. Se recalcula al escribir; cuadra en las 3.442 fichas del CD.

## El jugador: `JU022022.FDI`

| Tipo | Campo | Notas |
|---|---|---|
| u16 | Suma de longitudes | De apodo, nombre, lugar de nacimiento, club e internacionalidades |
| u32 | Código | El mismo del índice |
| u32 | Equipo | Código de su selección; `9900` = la bolsa |
| st | Apodo | |
| st | Nombre | Completo |
| u16 | Nacionalidad | Código de país |
| u16 | País natal | |
| u8 | Día | |
| u8 | Mes | |
| u16 | Año | Completo, no año − 1900 |
| st | Lugar de nacimiento | |
| st | Club | |
| st | Internacionalidades | Texto: «55», «0», «-» |
| u8 | **Dorsal** | El que usa el juego (ver más abajo) |
| u8 | **Alineación** | 1-11 once titular, 12 en adelante banquillo |
| u8 | Altura | cm |
| u8 | Peso | kg |
| u8 | Piel | 1-3 |
| u8 | Pelo | 1-6 |
| u8 | Puesto | 0 portero, 1 defensa, 2 medio, 3 delantero |
| 6 × u8 | Demarcaciones | 1-18; 0 = vacía |
| 10 × u8 | Medias | En el orden de la tabla siguiente |
| 4 × st | Textos | Características, palmarés, internacional, anecdotario. «x» = vacío |
| u16 | Filas de trayectoria, n | |
| n × 5 st | Trayectoria | Temporada, club, división, partidos, goles |

Las diez medias van **en otro orden que en PCF 7**: primero las técnicas y después las físicas.

| Byte | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Media | Regate | Remate | Pase | Tiro | Entradas | Portero | Velocidad | Resistencia | Agresividad | Calidad |

El orden se ha identificado cruzando con la base de PCF 7, que trae los mismos valores para los mismos jugadores.

Las demarcaciones usan la misma tabla de dieciocho que PCF 6 y PCF 7 (1 portero, 2 lateral derecho, 3 lateral izquierdo, 4 líbero… 18 interior izquierdo).

## La selección: `EQ022022.FDI`

| Tipo | Campo | Notas |
|---|---|---|
| u16 | Suma de longitudes | De nombre, capital, federación, presidente, dirección y los nombres de los mundiales |
| u32 | Seleccionador | Código en `EN022022.FDI`; 0 = sin seleccionador |
| u16 | Convocados, n | |
| n × u32 | **Convocatoria** | Códigos de jugador, en orden |
| u16 | País | Igual al código de la ficha en todas |
| st | Nombre | Uno solo: no hay nombre corto y largo |
| 7 B | Estilo de juego | Por analogía con PCF 7: toque, contragolpe, ataque, entradas, marcaje, despejes, presión. Sin confirmar en el juego |
| 2 B | Desconocido | |
| 174 B | Desconocido | 87 × `u16`, idéntico en todas las selecciones no jugables. Probablemente la táctica por defecto; sin confirmar |
| u32 | Habitantes | |
| u32 | Superficie | km² |
| st | Capital | |
| st | Federación | |
| u16 | Año de fundación | |
| u16 | Año de afiliación a la FIFA | |
| st | Presidente | |
| st | Dirección | |
| 4 × u32 | Clubes, jugadores federados, entrenadores, árbitros | |
| u16 | Mundiales jugados, n | |
| n × (st, u8) | Mundial | Nombre («Italia '34») y resultado |
| 6 × u16 | Historial en mundiales | Jugados, ganados, empatados, perdidos, goles a favor, goles en contra |
| 7 × u16 | Subcampeonatos | Mundial, Eurocopa, Copa América, Copa de África, Copa de Asia, Copa de la CONCACAF, Copa Confederaciones |
| 7 × u16 | Títulos | En el mismo orden |

El resultado de cada mundial: 1 primera fase, 2 octavos o segunda fase, 3 cuartos, 4 cuarto puesto, 5 tercer puesto, 6 subcampeón, 7 campeón.

### Qué selecciones trae cada uno

| | Mundial '98 | Era Camacho |
|---|---|---|
| Las del Mundial, con seleccionador | 32, con 22 convocados | 32: 31 con 22 y una con 23 |
| Europeas sin seleccionador | 36, con 18 convocados | ninguna |
| La bolsa `9900` | 636 jugadores | 623 jugadores |
| Total de fichas | 69 | 33 |

España es la ficha `22`.

Las 36 europeas de Mundial '98 son las que juegan la **Clasificación para la Eurocopa 2000**, el otro modo del mánager. Dinamic no les puso seleccionador (`0`) y sus dorsales vienen sin cuidar: 35 jugadores con dorsal 0 y números repetidos en las 36.

### La pertenencia está duplicada

Cada jugador está en **dos sitios**: en la convocatoria de su selección y en su campo `equipo`. En el CD las dos cosas cuadran en todas las fichas, y todo jugador está en alguna lista: en una convocatoria o en la bolsa. Si mueves a un jugador, cambia los dos.

## La bolsa `9900` «Jugadores Españoles»

Es una ficha de selección más, con el código `9900`, y su convocatoria es la reserva de españoles convocables que no están en la lista de España: 636 en Mundial '98, 623 en la Era Camacho, todos de nacionalidad `22` y con `equipo` = `9900`.

No es una selección: no se juega con ella. Para que la base siga como la dejó Dinamic:

- quien entra en una convocatoria sale de la bolsa;
- un español que se queda sin convocatoria vuelve a la bolsa.

La bolsa admite otro tamaño: con 639 el juego se ha jugado sin problemas.

## Los dorsales: 1-50

A diferencia de Eurocopa '96 y de Europa 2000 de fábrica, aquí **el juego usa el dorsal de la ficha**. Tiene su propia pantalla, «Selección de dorsales», con números del 1 al 50.

| Regla | Valor |
|---|---|
| Rango | 1-50 |
| Repetidos | No, dentro de la misma selección |
| En el CD | 1-22 en las 32 del Mundial (una con un repetido); hasta 40, con ceros y repetidos, en las 36 europeas; 1-26 en la Era Camacho |

Para cambiar el dorsal de un jugador a uno que ya lleva un compañero, intercámbialos.

**Convocados:** el juego se ha jugado con 25 convocados en España; los que pasan del 22 salen en la alineación con su dorsal y juegan el partido. No hay un tope comprobado.

## El seleccionador: `EN022022.FDI`

| Tipo | Campo | Notas |
|---|---|---|
| u16 | Suma de longitudes | De nombre y apellidos |
| u32 | Código | |
| u16 | Equipo | La selección que entrena |
| st | Nombre | De pila |
| st | Apellidos | Es lo que enseña el mánager |
| u8 | Día | |
| u8 | Mes | |
| u16 | Año − 1900 | **Aquí sí** va restado, al revés que en el jugador |
| 3 × st | Textos | Comentario (sistema de juego), palmarés, perfil. «-» = vacío |
| u16 | Filas de trayectoria, n | |
| n × 4 st | Trayectoria | Temporada, equipo, división, puesto |

Los 32 de Mundial '98 tienen códigos del 1 al 37, con huecos. En la Era Camacho el de España es el `77`.

### Cómo lo lee el juego

- **El mánager** carga todas las fichas de `EN022022.FDI` en una tabla {código, equipo, apellidos} y, para enseñar al seleccionador de una selección, hace una **búsqueda binaria por código** con el `u32` de la ficha de la selección. Si no lo encuentra, cadena vacía. Por eso el índice tiene que seguir ordenado por código.
- El nombre sale en tres sitios, siempre alrededor de un partido: el menú antes del partido, bajo el nombre del rival («CPU <apellidos>»); las opciones de configuración del partido, junto a cada selección; y la presentación de las alineaciones.
- **La base de datos** (`DBASESEL.EXE`) solo enseña las 32 del Mundial: la rejilla de selecciones y el listado de seleccionadores recorren una tabla fija de 32 códigos. Las 36 europeas no salen ahí, con ficha o sin ella, y por eso no necesitan foto.
- El «Partido de preparación» solo deja elegir entre las 32 del Mundial.

### Las 36 sin seleccionador

Se les puede dar uno, y el juego lo enseña en la Clasificación para la Eurocopa 2000, en los partidos de España. Hay que:

1. crear una ficha nueva en `EN022022.FDI`, **al final del índice y con el código siguiente al mayor** (38, 39…), para no romper la búsqueda binaria;
2. poner su código en el `u32` de seleccionador de la selección;
3. poner en su `equipo` el código de esa selección.

Comprobado con una ficha nueva para Chipre: el menú del Chipre-España dice «CPU» y los apellidos; con la base de fábrica, solo «CPU». No hace falta foto. No se ha comprobado si el nombre sale en algún otro sitio.

## La sede: `SEDES98.FDI`

Sin suma de longitudes:

| Tipo | Campo |
|---|---|
| st | Ciudad |
| st | Estadio |
| 4 B | Desconocido (siempre 0) |
| u8 | Latitud, en grados |
| u16 | País |
| u16 | Año (solo en las sedes francesas) |
| u32 | Capacidad |
| st | Descripción |
| st | Desconocido («¿?» o vacía) |

## El nombre de la fase

«MUNDIAL '98» en las cabeceras es un **gráfico**, no un texto. El texto que sale en el menú del mánager es el de la fase de grupos, «Primera Fase», una cadena terminada en cero en `0x120294` de `MANAGSEL.EXE`, en un hueco de 16 bytes: caben 15 caracteres. Se cambia en su sitio, rellenando con ceros.

## Las fechas y las edades

> Los cambios de esta sección modifican valores del ejecutable de tu propia copia. No se distribuye ningún ejecutable modificado.

El calendario no está en ningún fichero de datos: **va escrito en el código de `MANAGSEL.EXE`**. Son 16 valores. Las posiciones de esta tabla son posiciones en el fichero y solo valen para el ejecutable del CD (1.216.512 bytes, MD5 `53e5a4e5948f9b901e59f4c7c61b7bd3`); comprueba cada valor antes de tocarlo. Es el mismo en Mundial '98 y en la Era Camacho.

| Qué es | Tamaño | Año | Posiciones |
|---|---|---|---|
| Fechas {`u16` año, `u8` día, `u8` mes} escritas con inmediato | 2 B | 1997 | `0x6821`, `0x690B`, `0x6A719` |
| | 2 B | 1998 | `0x43805`, `0x43835` |
| | 2 B | 1999 | `0x40125`, `0x40155` |
| Años cargados en un registro y escritos después en una fecha (partidos del torneo y de la clasificación para la Eurocopa 2000) | 4 B | 1998 | `0x3DAD6`, `0x42E19`, `0x436A3`, `0x43751`, `0x437B3` |
| | 4 B | 1999 | `0x3DB94` |
| Año de referencia de la edad (`mov eax, 1997` y se le resta el año de nacimiento) | 4 B | 1997 | `0x2D2D1` |
| Límite del año de nacimiento válido al leer la base (`cmp cx, 2000`) | 2 B | 2000 | `0x2BE5A` |
| Límite del año de dos cifras en pantalla (`cmp ax, 2000`) | 2 B | 2000 | `0x5DB26` |

Lo que no está en la lista no es una fecha: el valor 1996 (`0x7CC`) aparece en el ejecutable como tamaño de una estructura, y los 2000-2005 que quedan son milisegundos, identificadores y el reloj. No los toques.

### Mover el torneo

Para jugar el Mundial en otro año se suman **siempre 28 años** a los 16 valores. El calendario gregoriano se repite cada 28 años entre 1901 y 2099: cada partido cae en el mismo día de la semana y los bisiestos coinciden. Con 28 años, el torneo pasa a 2026 y la pantalla dice «13 / 6 / 2026», con junio y julio de 2026 en el calendario.

Para que la edad de cada jugador no cambie, **suma los mismos 28 años al año de nacimiento** de cada ficha de `JU022022.FDI` (el `u16` de año completo). Por eso los dos límites también se mueven, y no es un detalle: fuera de 1900-2000 el juego se inventa la edad del jugador, y con los nacimientos 28 años después los más jóvenes nacen en 2008. El límite tiene que pasar a 2028.

### Las edades

El mánager calcula la edad como 1997 menos el año de nacimiento, así que la edad «del torneo» es la de la temporada 1997-98. No la enseña en ninguna pantalla; la ficha de la base de datos sí, pero la calcula con el reloj del PC, no con la fecha del juego.

Hay fichas con año de nacimiento 1900: 30 en Mundial '98, 17 en la Era Camacho.

## La prueba de tu lector

Lee los cuatro FDI de cada juego y vuelve a escribirlos sin cambiar nada: tienen que salir idénticos byte a byte. Y comprueba los totales: 69 / 1.988 / 32 / 56 en Mundial '98 y 33 / 1.328 / 32 / 56 en la Era Camacho.
