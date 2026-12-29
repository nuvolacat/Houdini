# El formato del mod de Houdini

Un mod de Houdini es un **ZIP que se descomprime sobre la carpeta del juego**. No hay formato propio: dentro van los ficheros del juego que cambian, con la ruta que tienen en la instalación, más un `LEEME.txt` y, en las ediciones que lo llevan, un `pcfsite-mod.json` que dice para qué edición es. Aquí está qué lleva cada edición, con qué nombres, y cómo se escribe el ZIP.

## Las reglas del ZIP

- **Rutas relativas a la carpeta del juego**, con `/` como separador: `DBDAT/MINIESC/eq960004.bmp`, no `\` ni una ruta con unidad.
- **Nada que salga de la carpeta**: ningún nombre empieza por `/` ni por una unidad (`C:`), ningún tramo es `..` ni `.`, ninguno va vacío, ninguno lleva el carácter nulo y ninguno pasa de 255 caracteres. Un nombre que no cumple se descarta antes de escribirlo.
- **Sin entradas de carpeta**: solo ficheros; las carpetas salen de las rutas.
- **Cada ruta, una sola vez.** Si dos partes del mod piden el mismo fichero, gana la primera (5.0 y 6.0) o la última que se añade (el resto); en todas, las ediciones hechas a mano en el editor hexadecimal ganan sobre lo que genera Houdini.
- **Compresión DEFLATE**, la normal de ZIP.

Las mayúsculas del ZIP no tienen por qué coincidir con las del disco: el juego es de Windows y no las distingue. Al copiar el mod sobre una instalación, Houdini Desktop casa cada ruta sin distinguir mayúsculas y escribe sobre el fichero que ya hay.

## En la raíz del ZIP

| Fichero | Qué es |
|---|---|
| `LEEME.txt` | Instrucciones para quien descomprime el mod a mano. No es del juego: al aplicar el mod desde Houdini Desktop **no se copia**. |
| `pcfsite-mod.json` | La edición para la que se hizo el mod. Solo en las ediciones de la tabla de abajo. |

### `pcfsite-mod.json`

Es un objeto JSON con **un solo campo**, seguido de un salto de línea:

```
{"juego": "pcf2001"}
```

| Campo | Tipo | Qué es |
|---|---|---|
| `juego` | texto | La edición del juego sobre la que se hizo el mod. |

No hay ningún otro campo, ni número de versión del formato: el fichero se lee por la clave `juego` y nada más. Tampoco lleva datos de quien lo hizo ni nada que no sea la edición.

Los valores posibles:

| Edición | `juego` |
|---|---|
| PCF 4 | `pcf4` |
| PCF 5.0 · 5.0 Oro | `pcf5` · `pcf5oro` |
| PCF 6.0 · 6.0 Oro | `pcf6` · `pcf6oro` |
| PCF 7 | `pcf7plus` |
| PCF 2000 | `pcf2000` |
| PCF 2001 | `pcf2001` |

El de PCF 7 es `pcf7plus` porque **el valor es la edición del ejecutable** sobre el que se hizo el mod, y el ejecutable de 7 que edita Houdini es el de 7 Plus. Solo están las ediciones cuyo ejecutable se ha comprobado, por SHA-256, que es el que espera quien lee el fichero. PCF 2000 entra desde que Houdini escribe en el ejecutable de la Extensión (ver abajo).

**Para qué sirve.** Un programa que instala mods lo lee al importarlo y no deja instalar ni jugar el mod en otra edición. Sin el fichero, la edición solo se puede deducir por el tamaño de los ejecutables que trae el mod, y un mod sin ejecutable no la dice.

Las demás ediciones (3.0, PC Basket, PC Calcio, Premier, Apertura, las de la Selección) **no llevan** `pcfsite-mod.json`.

## Qué lleva cada edición

### PCF 5.0 y 6.0

| Ruta en el ZIP | Cuándo |
|---|---|
| `DBDAT/<fichero de equipos>.PKF` | **Siempre**, entero, con las ediciones hechas en su sitio. Salvo en 6.0 Oro, ver abajo. Los equipos añadidos no van aquí. |
| `DBDAT/<fichero de equipos sin extensión>/EQ96NNNN.DBC` (y `EQ97NNNN.DBC`) | Los equipos con cambios de estructura (plantilla, nombres largos) y los añadidos. |
| `DBDAT/eqpcplus.pkf` | 6.0 Oro: los mismos equipos cambiados en la temporada del modo Plus. |
| `DBDAT/NANOESC/`, `MINIESC/`, `RIDIESC/`, `BIGESC/` · `eq96NNNN.bmp` | Escudos subidos (ver [escudos](escudos.html)). |
| `DBDAT/MINIFOTO/j96NNNNN.bmp` · `DBDAT/BIGFOTO/EQ96NNNN.PKF` | Fotos de jugador; las de ficha, dentro del contenedor de su club. |
| `DBDAT/CAMISAS/eq96NNNN.bmp` | Camisetas. |
| `DBDAT/BANDERAS/` y `DBDAT/MINIBAND/` | Banderas, siempre las dos. |
| `DBDAT/BIGCAMP/eq96NNNN.bmp` · `DBDAT/estadio/eq96NNNN.bmp` · `DBDAT/estadio.pkf` | Fotos de estadio. |
| `DBDAT/MINIENTR.PKF` · `DBDAT/BIGENTR.PKF` | Fotos de entrenador: van dentro del contenedor, no sueltas. |
| `manager.exe` | El ejecutable, si se ha cambiado algo de él (divisiones, nombres de competición…). |
| `MUSICAS.PKF` · `DATSIM.PKF` · `SONIDOS/…` · `SFX/…` | Música, equipaciones del simulador, efectos y comentarios. |
| el contenedor de pantallas, con su carpeta | Las pantallas editadas (`DBDAT/BIGARBIT.PKF`, `DBDAT/FONDOS.PKF`, `RECURSOS.PKF`…). |

El 6.0 Oro trae **dos temporadas** en el mismo fichero de equipos, y ese fichero entero no se manda: en su lugar van como `.DBC` sueltos **todos** los equipos con cambios, cada temporada con su prefijo (`EQ96` la del 96/97, `EQ97` la del 97/98).

Antes de escribir cada `.DBC` se comprueba que tenga once jugadores o más, al menos un portero y que se vuelva a leer bien. Si falla algo, ese equipo se queda fuera del mod y se avisa.

### PCF 7

| Ruta en el ZIP | Cuándo |
|---|---|
| `DBDAT/EQ99022.FDI` · `DBDAT/JUG99022.FDI` · `DBDAT/ENT99022.FDI` | **Siempre**, reconstruidos con todos los registros. En el de jugadores solo entran los que están en la plantilla de algún equipo. |
| `DBDAT/textos.pkf` (con el nombre real que tenga en la instalación) | Si se han cambiado países o nombres. |
| `DBDAT/MINIESC/eq98NNNN.bmp` · `DBDAT/NANOESC/eq98NNNN.bmp` · `DBDAT/Bigesc.pkf` | Escudos; el grande, dentro de su contenedor. |
| `DBDAT/MINIFOTO/J98NNNNN.bmp` · `DBDAT/BIGFOTO/EQ98NNNN.PKF` | Fotos de jugador. |
| `DBDAT/CAMISAS/eq98NNNN.bmp` · `DBDAT/BANDERAS/ba96NNNN.bmp` · `DBDAT/MINIBAND/ba96NNNN.bmp` | Camisetas y banderas. |
| `DBDAT/BIGCAMP/eq98NNNN.bmp` · `DBDAT/estadio.pkf` | Estadios. |
| `MANAGER.EXE` y sus DLL | Si se ha cambiado algo del ejecutable. |
| `Simuldat/…` | Las texturas de equipación del simulador que se hayan tocado, enteras. |
| `MUSICAS.PKF` · `SONIDOS/…` · `SFX/…` · pantallas | Si se han tocado. |

### PCF 2000 y 2001

| Ruta en el ZIP | Cuándo |
|---|---|
| `DBDAT/eq00022.fdi` · `jug00022.fdi` · `ent00022.fdi` · `est00022.fdi` | **Siempre**: la temporada editable. |
| `DBDAT/eq99022.fdi` · `jug99022.fdi` · `ent99022.fdi` · `est99022.fdi` | Si se ha editado algo que viene de la base de la temporada 99: el original con esas entidades sustituidas. |
| `DBDAT/MINIESC/eq98NNNN.bmp` · `DBDAT/NANOESC/eq98NNNN.bmp` | Escudos. El prefijo es `eq98` en las dos ediciones. |
| `DBDAT/RIDIESC/eq98NNNN.bmp` | La camisetita de las clasificaciones. |
| `DBDAT/MINIENTR/e98NNNNN.bmp` | Fotos de entrenador. |
| `DBDAT/MINIFOTO/j98NNNNN.bmp` · `DBDAT/BIGFOTO/j98NNNNN.jpg` · `DBDAT/BIGFOTO/eq98NNNN.PAK` | Fotos de jugador. |
| `DBDAT/Banderas/BA96NNNN.bmp` · `DBDAT/Miniband/BA96NNNN.bmp` · `DBDAT/ANIBAND/baNNNN.gif` | Banderas y bandera animada. |
| `DBDAT/ESTADIOS/NNNN.jpg` | Foto de la pantalla del estadio. |
| el `.pak` de pantallas, con su ruta | Las pantallas editadas. |
| `manager.exe`, o `Extension/MANAGER.EXE` | El ejecutable, con **sus DLL** en la misma carpeta. |
| `SFX/…` | Música y comentarios. |

**El ejecutable va donde está el que arranca el juego.** En PCF 2000 con la Extensión instalada, el juego arranca `Extension/MANAGER.EXE` (5.591.040 bytes), no el `manager.exe` de la raíz (5.115.904 bytes), que es el del CD de 1999 y otro build. Houdini reconoce el de la Extensión por su tamaño y por la marca de tiempo de su cabecera PE; si no es ese, sigue con el de la raíz. El ZIP lleva el ejecutable en la misma ruta en que lo encontró.

**Y sus librerías con él**: el ejecutable parcheado y sus DLL tienen que ser del mismo build. Si se manda solo el ejecutable y la instalación trae otra versión de una DLL, Windows no encuentra una función que el ejecutable importa y el juego no arranca. Van solo las DLL que el ejecutable nombra y que están junto a él.

En la Selección Española Europa 2000 la temporada editable es la de la base, con los nombres `eq99022.fdi` y siguientes. Mundial '98 y Eurocopa '96 escriben sus propios ficheros de base, en su formato.

### PCF 4.0 y 4.5

| Ruta en el ZIP | Cuándo |
|---|---|
| `DBDAT/<DBC de cada equipo>` | **Todos los equipos**: el cambiado, reescrito; el resto, el original. |
| `DBDAT/MINIESC/EQnnnnnn.DFG` · `DBDAT/BIGESC/EQnnnnnn.DFG` | Escudos. |
| `ESCUDOS/EQnnnnnn.EMP` | Escudo del partido, en la **raíz** del juego, no en `DBDAT`. |
| `DBDAT/MINIFOTO/J95NNNNN.dfg` · `DBDAT/BIGFOTO/EQnnnnnn/J95NNNNN.dfg` | Fotos de jugador; las grandes, en una carpeta por equipo. |
| `DBDAT/CAMISAS/EQnnnnnn.DFG` · `DBDAT/BIGCAMP/ESnnnnnn.DFG` | Camisetas y estadios. |
| `PALETAS/EQUIPOS.DAT` | Camisetas del partido. |
| `GRAFICOS/FON_<nombre>.BLO` y `GRAFICOS/MAP_<nombre>.BIN` · `GRAFICOS/<nombre>.EMP` | Fondos y gráficos del simulador. |
| `PCMANAG.DAT` · los `.GRC` de la raíz · `SONIDOS/<nombre>.RAW` | Orden de divisiones, textos de interfaz y sonidos. |

### PCF 3.0

Solo los ficheros editados, con su ruta: los `.DBC` de las divisiones, los `.DGF` de gráficos de división, los `EQUIP/*.DGF` de caras y los `.EMP` del partido. Si no se ha editado nada, el ZIP lleva los `.DBC` de las divisiones tal como están, para que no salga vacío.

### PC Basket

**4.5.** Solo los ficheros que **difieren byte a byte** del original, en la raíz del juego (la carpeta de `BASKET45.EXE`). El `LEEME.txt` los enumera. Sin cambios, el ZIP lleva solo el `LEEME.txt`.

**6.0 y 6.5.** `DBDAT/EQ022022.PKF` si ha cambiado algún equipo, y los contenedores de fotos y escudos (`BIGFOTO.PKF`, `MINIESC.PKF`…) que tengan alguna imagen cambiada.

## Solo lo que cambia

La idea general es que el mod no lleve copia de lo que ya está en el juego. En la práctica hay tres casos:

| Qué | Cómo va |
|---|---|
| **Imágenes y ficheros sueltos** | Solo los que se han subido o cambiado. |
| **Contenedores** (`.PKF`, `.pak`, pantallas, música) | Solo los que tienen alguna entrada cambiada. Van enteros, porque el juego los lee así, pero reempaquetados: las entradas que no se tocan salen byte a byte como estaban. |
| **La base de datos** | Depende de la edición: en 5.0 y 6.0 el fichero de equipos entero; en 7, 2000 y 2001 los `.FDI` de la temporada, reconstruidos; en 4.x todos los `.DBC` de equipo. En 3.0 y PC Basket, solo los ficheros que cambian. |

La base va siempre en las ediciones en que el juego la lee de un solo fichero: no se puede mandar «medio fichero de equipos».

## Los mods grandes: zip64

Un mod con muchas fotos puede tener decenas de miles de entradas. El formato ZIP clásico guarda el número de entradas en 16 bits y los tamaños y las posiciones en 32, así que tiene un techo; por encima hacen falta las **extensiones zip64**.

Houdini escribe el ZIP con el módulo `zipfile` de la biblioteca estándar de Python, que tiene zip64 **activado por omisión** (`allowZip64=True`), y ninguna de sus llamadas lo desactiva. Con eso, el ZIP sale en zip64 **automáticamente, y solo cuando hace falta**:

| Cuándo | Qué se escribe |
|---|---|
| Más de **65.535 entradas** | El registro final zip64 y su localizador, con el número real de entradas; el registro final clásico lleva `0xFFFF`. |
| El directorio central empieza más allá de **2.147.483.647 bytes** (2³¹ − 1), o mide más que eso | Ídem, con la posición y el tamaño reales; el clásico lleva `0xFFFFFFFF`. |
| Una entrada cuyo tamaño, más un 5 % de margen, pasa de 2³¹ − 1 bytes | La cabecera de esa entrada con su campo extra zip64. |
| Una entrada que empieza más allá de 2³¹ − 1 bytes | Su posición, en el campo extra zip64 del directorio central. |

Fíjate en que el umbral de tamaño es **2³¹ − 1**, no 4 GiB: el módulo de Python pasa a zip64 en la mitad del límite real de 32 bits. Un mod pequeño, con menos de 65.535 entradas y menos de 2 GiB, sale como un ZIP clásico, sin ninguna extensión.

Quien lea un mod tiene que entender zip64: un lector que solo conozca el registro final clásico no verá las entradas que pasen de la 65.535.
