# Ligas nuevas en PCF 2001

En PCF 2001 una liga no es una fila de datos: es **una clase del programa**, con su código, sus variables, su calendario y su sitio en el registro de competiciones. Para añadir una, hay que copiar una liga que ya existe, la plantilla, y enseñar al juego que hay una más. Esta página explica cómo, con la liga de prueba de Rusia como ejemplo, y qué le falta todavía.

Vale solo para el `MANAGER.EXE` de 7.991.296 bytes. A diferencia de las demás reglas del ejecutable, esta **añade una sección** y el fichero crece. Las direcciones de esta página son **direcciones en memoria**. En las secciones originales, la posición en el fichero es la dirección − `0x400000`; en la sección nueva no, y se dice cuál es.

## Por qué no basta con datos

- **El registro de competiciones es un `switch`.** En `0x5E9858`: `add eax, -1000` / `cmp eax, 0x1A` / `ja …` / `jmp [eax*4 + 0x5ECEE8]`. Solo conoce los ID **1000 a 1026**. Cada caso crea su objeto (`new`), llama a su constructor y le pone su vtable.
- **No hay una clase de liga con parámetros.** Cada liga tiene sus propios métodos, con su tabla de equipos, su nombre corto (`PORTUG1`…), sus ascensos y sus globales escritos dentro.
- **Cada liga son dos clases.** La **ligera** es la que se crea si el país no está activo, y solo se simula: su vtable tiene 132 entradas. La **completa** es la jugable, con calendario: su vtable tiene 149.
- **Muchas partes del programa preguntan por el ID de la liga.** Leen `[objeto+0xD8]` y comparan con ID fijos para saber, por ejemplo, si es una segunda división.
- **El contenedor de competiciones** (`Add(&id)` en `0x5E97C0`) crece solo: no tiene un tamaño fijo. Las partidas nuevas y las cargadas llenan su lista con llamadas seguidas, una por ID.

## La plantilla: Portugal

Se copia **Portugal entero**, sus ligas 1018 (1ª) y 1019 (2ª), porque los ascensos de la 1ª llevan escrito el ID de la 2ª. Lo que hay que copiar y corregir no se desensambla cada vez: está en un plan fijo, sacado del ejecutable de fábrica.

| Del plan | Cuántos |
|---|---|
| Funciones a copiar | 98 (60.107 bytes) |
| Correcciones de saltos, llamadas y direcciones dentro de ellas | 1.825 |
| Globales privadas de la liga | 827 |
| Inicializadores (calendario, nombre, fechas) | 10 |
| Inmediatos con el país o el ID | 20 |
| Tablas de equipos | 2, de 18 (`0xB37A64` y `0xB37A94`, con su nombre corto detrás) |
| Lecturas del ID de liga fuera de la plantilla | 44 |

| Vtable | Liga | Clase | Entradas |
|---|---|---|---|
| `0xA7FDBC` | 1018 | ligera | 132 |
| `0xA7FB68` | 1018 | completa | 149 |
| `0xA7F958` | 1019 | ligera | 132 |
| `0xA7F704` | 1019 | completa | 149 |

## Cómo se clona

1. Se añade al ejecutable una sección nueva, **`.hdnliga`**, de lectura, escritura y ejecución (`0xE0000060`), detrás de la última. Se actualizan el número de secciones y `SizeOfImage`.
2. Se copian en ella las 98 funciones, alineadas a 16 bytes.
3. En cada copia se corrigen los saltos y llamadas relativos que salen de la función. Si van a otra función copiada, apuntan a **la copia**; si no, al juego. También se corrigen las direcciones absolutas a otras funciones copiadas, a sus tablas de saltos y a las globales privadas.
4. Las globales privadas se copian por bloques, con 0x40 bytes de margen detrás porque de una global solo se sabe dónde empieza. Las de `.data` se copian con su contenido.
5. Se escriben las cuatro vtables nuevas: las de la plantilla, con sus métodos propios apuntando a las copias.
6. El caso del `switch` de la plantilla, el trozo que crea su liga, se copia como una función más, con el país y las vtables cambiados.
7. En las copias se cambian los inmediatos del país y de los ID, las dos tablas de equipos, los nombres cortos (hasta 7 letras o números, terminados en cero) y **el calendario compilado**. El calendario se rehace plaza por plaza con el mapa de Portugal, igual que al recolocar una división. Sin él, la liga nueva avanzaría de jornada con los partidos de la plantilla, entre clubes que no están en su tabla, y nadie puntuaría.

Comprobación: fuera de los sitios corregidos, cada función copiada tiene que ser **idéntica byte a byte** a la original. Cada salto relativo de la copia tiene que llegar al mismo destino que el original, o a su copia, y cada dirección absoluta tiene que apuntar dentro de la sección nueva.

Con la liga de Rusia puesta, el ejecutable pasa de 7.991.296 a **8.060.928 bytes**. La sección nueva está en `0xBD3000` en memoria y en `0x79F000` en el fichero, y ocupa `0x11000` bytes. Al final de la sección quedan 0x400 bytes libres para el código del registro.

## Cómo se registra

Todo el código nuevo va en ese hueco libre. Cada sitio del juego se comprueba byte a byte antes de escribir.

| Dónde | Qué hacía | Qué hace ahora |
|---|---|---|
| `0x5E9858`, registro de competiciones | `switch` de los ID 1000-1026 | Antes del `switch`, si el ID es uno de los nuevos, llama una vez a los 10 inicializadores copiados y salta a la copia de su caso. |
| Listas de creación (partida nueva y cargada), entre `0x5E7D00` y `0x5E8800` | `Add` de la 1025 | La llamada que añade la 1025 añade también las ligas nuevas. |
| `0x4C3DB4`, ¿país activable? | `add eax, -2` / `cmp eax, 0x2D`: solo los países 2 a 47 | El país nuevo también lo es. |
| 44 lecturas del ID (`mov e?x, [reg+0xD8]`) y 3 lecturas especiales (`0x95BD85`, `0x96787B`, `0x7FB82D`) | Leen el ID y lo comparan con los fijos | Si leen un ID nuevo, lo traducen al de su plantilla: el juego trata Rusia 1 como trata Portugal 1. Los flags no cambian. |
| `0x4A77CB`, cadena «país de la liga → qué división es» | Bélgica era la última | El país nuevo sigue la rama de Portugal. |
| `0xA71898`, selector de país de la pantalla de inicio | 10 países: 22, 36, 30, 2, 24, 3, 47, 19, 27, 12 | Una tabla de 11 en la sección nueva, con el país nuevo al final. Se cambian sus 8 usos y las 4 cuentas `cmp …, 0x0A`. |
| 16 mapas de mensajes con la lista desplegable de países (inicio, Clasificación, Buscar equipo, Las competiciones…) | La entrada `1, 0x1194, 0x119E` solo llegaba al décimo país | El último control pasa a `0x119F`. |
| `0x4D122D`, bandera del selector | Un `switch` por país | El país nuevo enseña la bandera de su plantilla. |
| Método 50 (+0xC8) de las vtables nuevas, ¿es extracomunitario? | Copiado de Portugal | Los jugadores del propio país no cuentan como extracomunitarios. Si no, un equipo ruso no podría alinear a más de cuatro rusos. |

Los ID nuevos tienen que ir **entre 1027 y 2999**.

### Plazas europeas del país nuevo

El país nuevo ya tenía plazas en Europa como país sin liga, así que hay dos arreglos más:

- **`0x61948D`, 60 bytes.** En el reparto de fin de temporada, el juego pide un **segundo** club de Copa de Europa a seis países sin liga, con `push país` / `call 0x6017B0`, y lo añade a la lista de clasificados. Uno de esos países es Rusia. Con liga propia, sus plazas salen de su clasificación y ese club sobraba o salía repetido. El bloque se salta entero con un salto corto; los otros cinco países siguen igual.
- **`0x6017D0`.** Las casillas fijas de los países sin liga se llenan con un club al azar del país (`0x601880`), y la rutina de `0x6017D0` solo descarta los que ella misma ya eligió. Los clasificados por la liga nueva van por otro camino, así que el azar podía elegir a uno de ellos. Ahora, si el club es del país nuevo y ya está clasificado, cuenta como elegido y el juego pasa a otro. El país del club está en +0xA4 de su objeto. Los demás países siguen exactamente igual.

## La liga de prueba: Rusia

| | Rusia 1 | Rusia 2 |
|---|---|---|
| Plantilla | 1018 (Portugal 1ª) | 1019 (Portugal 2ª) |
| ID nuevo | 1027 | 1028 |
| Nombre corto | `RUSIA1` | `RUSIA2` |
| Equipos | 18 | 18 |

El país es el **50**. Los clubes son los rusos de la base de datos, de mejor a peor: los 18 primeros van a la 1ª y los siguientes a la 2ª. La base de fábrica tiene solo nueve, con los códigos 751 a 759. Lo que falta hasta 36 se completa con **clubes de países sin liga jugable**, nunca de una liga jugable, por este orden: doce de Polonia (1051-1062), doce de la República Checa (1451-1462) y tres de Hungría (1701-1703). Un club no se repite.

Una partida guardada sin la liga nueva **no se puede cargar** con ella: hace falta partida nueva.

## Limitaciones conocidas

- **Plazas europeas inexactas.** Además de las que gana con su liga, Rusia conserva las plazas fijas que el juego le reserva como país sin liga (2 en cada copa, en la tabla de plazas europeas). En las pruebas salieron 5 o 6 clubes en vez de 4, sobre todo en la UEFA. Lo que sí está arreglado es que ningún club ruso salga repetido.
- **La plaza de campeón de copa la decide la Copa de Portugal.** Rusia no tiene copa propia, y esa parte del juego es una copia de la de Portugal. Si el campeón portugués ya está clasificado, la plaza pasa al siguiente ruso de la tabla.
- **Bandera y gráficos**: los de Portugal. La bandera propia irá en un bitmap aparte; no está hecha.
- **El coeficiente por campeón** (`0x498430`, pares de ID y puntos en la pila) no conoce los ID nuevos.
- Las demás comprobaciones del juego por código de país **no están inventariadas**. Puede haber sitios que traten al país 50 como un país sin liga.

## Créditos

La idea de añadir ligas a PCF 2001 parte del mod «Ligas del Mundo» de **queque**. El método de esta página, copiar una plantilla según un plan y registrarla con desvíos pequeños, es propio y no usa nada del mod.
