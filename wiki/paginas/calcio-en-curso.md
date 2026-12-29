# PC Calcio 7, 2000 y Europei (en curso)

Las ediciones italianas de la familia FDI: PC Calcio 7 con su Plus, PC Calcio 2000 con su Plus y PC Calcio 2000 Europei. Por dentro son PCF 7, PCF 2000 y PCF Selección Española Europa 2000 en italiano y con el ejecutable compilado aparte, así que los ficheros de datos se leen igual, pero **ninguna posición del ejecutable español vale en el italiano**. Esta página recoge qué se ha localizado en cada uno.

> **En curso.** Este soporte está en una rama de desarrollo de Houdini y **todavía no se ha publicado**. Lo de aquí está comprobado contra los ficheros de los juegos, pero puede cambiar antes de publicarse. Todas las posiciones son **posiciones en el fichero**, salvo las que se indican como dirección de memoria.

Los esquemas de los ficheros FDI 700 y PKF de PC Calcio 7+ que compartió **Simone (1Simo1)**, de la comunidad PC Calcio 4 Ever, sirvieron para contrastar campo a campo el formato de PCF 7. Los créditos completos están en el fichero NOTICE.

## Cómo se reconoce cada edición

Por los nombres de la base de datos, que llevan el código de idioma **`036`** (italiano) donde las españolas llevan `022`, y van **en minúsculas**:

| Edición | Base (en `DBDAT`) | Lo que la distingue | Ejecutable que se edita |
|---|---|---|---|
| PC Calcio 7 + Plus | `eq99036.fdi`, `jug99036.fdi`, `ent99036.fdi` (y las de temporada `98`) | sin `eq00036.fdi` ni `est99036.fdi`; `CALCIO7.EXE` en la raíz | `MANAGCAL.EXE` |
| PC Calcio 2000 + Plus | `eq00036.fdi` y `eq99036.fdi`, con sus `jug`, `ent` y `est` | carpeta `Extension` con su propio `MANAGCAL.EXE` y `PCC2000.EXE` | `Extension/MANAGCAL.EXE` |
| PC Calcio 2000 Europei | `eq99036.fdi`, `jug99036.fdi`, `ent99036.fdi`, `est99036.fdi` | sin `eq00036.fdi`; el lanzador se llama `pcse2000.exe`, como el de Europa 2000 | `manager.exe` |

Las tres traen además `aviso036.036` en la raíz y el fichero de fechas de selecciones con la extensión del idioma, `FECHCONV.36` (en las españolas, `FECHCONV.22`).

### Los ejecutables

Ninguno se llama como en las ediciones españolas salvo el de Europei, y todos miden distinto:

| Ejecutable | Tamaño | Huella de cabecera | Enlazado | Estado |
|---|---|---|---|---|
| `MANAGCAL.EXE` de PC Calcio 7 | 4.635.648 | `38ce764108e5…` | — | se reconoce, sin mapear |
| `MANAGCAL.EXE` de PC Calcio 7 Plus | 4.808.704 | `93cad309d2fe…` | 27-8-1999 | mapeado |
| `managcal.exe` de PC Calcio 2000 (raíz) | 4.911.104 | `e9d0da3504e7…` | 2-12-1999 | se reconoce, sin mapear |
| `Extension/MANAGCAL.EXE` de PC Calcio 2000 Plus | 5.558.272 | `4fd0ebe0064e…` | 11-9-2000 | mapeado |
| `manager.exe` de PC Calcio 2000 Europei | 4.243.456 | `f3bb57f5f977…` | 24-5-2000 | mapeado |

Para comparar: PCF 7 mide 4.939.776, PCF 2000, 5.115.904 y Europa 2000, 4.403.200.

La **huella de cabecera** es el SHA-1 de los primeros 1.024 bytes del fichero (`0x000` a `0x3FF`): las cabeceras MZ y PE y la tabla de secciones. Cambia con cada compilación, porque lleva la fecha de enlazado y los tamaños de sección, y no la toca ningún parche de datos, así que reconoce igual un ejecutable de fábrica que uno ya modificado. Un SHA-1 del fichero entero no serviría para eso. El tamaño sigue siendo la primera pista; la huella confirma que es el programa que crees.

Los cinco tienen la misma disposición que los españoles: `.text`, `.rdata` y `.data` con la posición en el fichero igual a la dirección menos `0x400000`; `.tls` y `.rsrc` no siguen esa regla, pero ahí no hay nada que editar.

**PC Calcio 2000 lleva dos ejecutables.** Con el CD del Plus instalado, el juego arranca el de `Extension`, que es otro programa, de la misma forma que la Extensión de PCF 2000. Ese es el que se edita; las DLL que necesita están a su lado, en la misma carpeta.

## La base de datos: el mismo formato

Los ficheros de datos no cambian de formato. Todo lo de [el contenedor FDI](fdi-contenedor.html), [el jugador](fdi-jugador.html) y [el equipo](fdi-equipo.html) vale tal cual:

- la firma `DMFIv1.0`, el índice de 13 bytes y los registros pegados;
- la **versión 700** en todos los registros de PC Calcio 7 y **800** en todos los de PC Calcio 2000;
- la firma del equipo, `Copyright (c)1998 Dinamic Multimedia` en PC Calcio 7 y `Copyright (c)2000 Dinamic Multimedia` en PC Calcio 2000;
- los mismos códigos de equipo, con Italia en el bloque del 201 en adelante.

Lo que cambia es el contenido, en italiano, y el número de registros:

| | Equipos | Jugadores | Entrenadores | Estadios |
|---|---|---|---|---|
| PC Calcio 7, temporada 98 | 876 | 18.558 | 912 | — |
| PC Calcio 7, temporada 99 | 925 | 19.700 | 909 | — |
| PC Calcio 2000, temporada 99 | 935 | 20.606 | 1.005 | 935 |
| PC Calcio 2000, temporada 00 | 1.051 | 22.568 | 1.052 | 1.046 |

Como en las españolas, PC Calcio 2000 reparte los equipos entre la base (`99`) y la extensión (`00`).

Los contenedores de imágenes y pantallas son los de cada familia: `.PKF` en PC Calcio 7 y `.pak` en PC Calcio 2000 y Europei, como cuentan [las imágenes y pantallas](fdi-imagenes.html).

**La base de Europei es la de Europa 2000 con otro nombre.** `eq99036.fdi`, `jug99036.fdi` y `ent99036.fdi` son idénticos byte a byte a `eq99022.fdi`, `jug99022.fdi` y `ent99022.fdi` de Europa 2000 (52 selecciones, 18.128 jugadores, 51 entrenadores). Solo el de estadios difiere: 69 registros y un byte menos.

### El país propio

En las españolas, el país «de casa» es España (código 22). En las tres italianas es **Italia, código 36**: es la liga propia y, en Europei, la selección que lleva el jugador. Cualquier comprobación que en las españolas exija que España esté presente —por ejemplo, que juegue el torneo— aquí la exige para Italia.

## PC Calcio 7 Plus

### Las divisiones

Las 18 divisiones son **las mismas listas que en PCF 7**, con los mismos equipos en el mismo orden, entre `0x1F834` y `0x1FFF0` bytes antes. Algunas listas aparecen dos o tres veces (copias para la copa); la buena es la que el código carga con su `push tabla; push plazas`, igual que en PCF 7. Comprobado lista a lista.

| División | PC Calcio 7 Plus | PCF 7 | Plazas |
|---|---|---|---|
| Primera | `0x47F068` | `0x49F058` | 20 |
| Segunda | `0x47F1B4` | `0x49F190` | 22 |
| 2ªB, grupos I a IV | `0x47F288`, y cada 40 bytes | `0x49F254`, y cada 40 bytes | 20 cada uno |
| Premier League | `0x47E150` | `0x49D994` | 20 |
| First · Second · Third Division | `0x47DE30` · `0x47E230` · `0x47E388` | `0x49D6A0` · `0x49DA6C` · `0x49DBC4` | 24 cada una |
| Serie A · Serie B | `0x47EA58` · `0x47EBB4` | `0x49E294` · `0x49E3E8` | 18 · 20 |
| Serie C1, gironi A y B | `0x47EC5C` · `0x47EC80` | `0x49E490` · `0x49E4B4` | 18 cada uno |
| Bundesliga 1 · 2 | `0x4803E8` · `0x48046C` | `0x4A0370` · `0x4A03F4` | 18 · 18 |
| Ligue 1 · 2 | `0x480178` · `0x480218` | `0x4A0108` · `0x4A01A8` | 18 · 20 |

Los cinco países jugables son los de PCF 7. Las reglas para cambiar plazas son las de siempre, las de [el ejecutable en 7, 2000 y 2001](fdi-manager.html). Las copas y los trofeos de este ejecutable **no están mapeados**.

### El año de la temporada

El mismo mecanismo de cuatro pasos que en PCF 7, descrito en [su página](fdi-manager.html), con estas posiciones:

| Pieza | PC Calcio 7 Plus | PCF 7 |
|---|---|---|
| Variable de la fecha (dirección de memoria) | `0x8A863C` | `0x8C8B5C` |
| Bytes a buscar: dirección y 1999 | `3C 86 8A 00 CF 07`, 13 veces | `5C 8B 8C 00 CF 07`, 13 veces |
| Año de los tres escritores | `0xB074` · `0xB159` · `0x2D3099` | `0xB0F4` · `0xB1DC` · `0x2EB4C9` |
| Recargas de la partida guardada (`89 0D` + dirección), a anular | `0xAA32` · `0xAE40` | `0xAAB2` · `0xAEC0` |
| Día y mes de partida nueva (`B0 01`) | `0xB141` · `0x2D3090` | `0xB1C1` · `0x2EB4C0` |
| Rango de años de nacimiento | `0xC713A` | `0xC8E6A` |

Las 175 referencias a la variable de la fecha cuadran una a una con las de PCF 7. Aplicado el cambio, los bytes que cambian son los mismos que en PCF 7, en su sitio.

### Los ajustes portados: 3 de 16

De los dieciséis ajustes de reglas que Houdini ofrece para PCF 7, **en PC Calcio 7 Plus solo se reconocen tres**. Los otros trece buscan su código en posiciones de PCF 7, no lo encuentran y no se ofrecen: el ejecutable se queda como está.

| Ajuste | PC Calcio 7 Plus | PCF 7 | De fábrica |
|---|---|---|---|
| Año de comienzo | 1.141 constantes | 1.160 constantes | 1999 |
| Límite de plantilla | `0x4B789` | `0x4BEC9` | 30 |
| Cambios por partido | `0x1A78EC` y cuatro sitios más | `0x1B6F8C` y cuatro sitios más | 3 |

**El año de comienzo** no es solo la fecha de arriba: el código usa el año en muchos más sitios, como 1999 (`CF 07`) y como 2000 (`D0 07`). En PC Calcio 7 Plus son **101 de 1999 y 1.040 de 2000**, de `0x2D08` a `0x2D3099`. PCF 7 tiene 120 de 1999 y los mismos 1.040 de 2000: faltan 19, los de 18 rutinas de arranque que escriben 1999 en variables que este programa no tiene y la que va detrás de una de ellas. Las posiciones se emparejaron con las de PCF 7 por el código que las rodea. Las dos rutinas que calculan el día de la semana, de 15 bytes, son idénticas a las de PCF 7: en PC Calcio 7 Plus están en `0x2D31AA` y `0x2D324A`, y en PCF 7, en `0x2EB5DA` y `0x2EB67A`.

**El límite de plantilla** es el byte de una comparación (`83 F8 1E`, `cmp eax, 30`) justo detrás de la llamada que cuenta la plantilla, en `0x4B782`. Es la misma función de fichar que en PCF 7, 0x740 bytes antes; el único otro cambio es que el salto de «plantilla completa» que la sigue es 16 bytes más corto (`0F 83 DC 03 00 00` en vez de `0F 83 EC 03 00 00`).

**Los cambios por partido** son el mismo código que en PCF 7, 0xF6A0 bytes antes:

| Sitio | PC Calcio 7 Plus | PCF 7 | De fábrica |
|---|---|---|---|
| Valor por defecto (`B9 03 00 00 00`, el byte es el 3) | `0x1A78EC` | `0x1B6F8C` | 3 |
| Carga de los cambios del equipo A | `0x1A7423` | `0x1B6AC3` | `8B 02 89 43 20` |
| Carga de los cambios del equipo B | `0x1A744B` | `0x1B6AEB` | `8B 08 89 4B 28` |
| Hueco para la rutina A | `0x1A7E51` | `0x1B74F1` | ocho `90` |
| Hueco para la rutina B | `0x1A6307` | `0x1B59A7` | ocho `90` |

Para un número distinto de 3 se cambia el valor por defecto, se escribe en cada hueco una rutina que guarda ese número en el campo de su equipo (+`0x20` y +`0x28` de la ficha del partido), seguida de `ret`, y cada carga se cambia por una llamada a su hueco. Para volver a 3 se restauran los bytes de la tabla y el ejecutable queda idéntico al de fábrica.

### Textos en dos idiomas

Los textos del ejecutable van en claro, en latin-1, como en PCF 7. En PC Calcio 7 Plus conviven los italianos con restos de los castellanos: el mismo ejecutable trae, por ejemplo, «No se permite contratar más de 4 jugadores extracomunitarios.» y «Non si possono ingaggiare più di 3 giocatori extracomunitari». Si buscas un texto para cambiarlo, busca las dos versiones.

## PC Calcio 2000 Plus

Todo lo de esta sección es del `Extension/MANAGCAL.EXE` de 5.558.272 bytes. El `managcal.exe` de la raíz (4.911.104) no está mapeado.

### Las divisiones

Las mismas tablas que PCF 2000, más las dos Regionalligas, como en 2001. Se han localizado por el código que las carga (el mismo `push tabla; push plazas` que en PCF 2000) y por los rótulos que el ejecutable pone al lado: `CREY` detrás de Primera, `BUNDES1`, `BUNDES2`, `BUNDES3A` y `BUNDES3B` detrás de las alemanas.

| División | Posición | Plazas |
|---|---|---|
| Primera | `0x52CBD0` | 20 |
| Segunda | `0x52CD5C` | 22 |
| 2ªB, grupos I a IV | `0x52CDB0`, y cada 40 bytes | 20 cada uno |
| Premier League | `0x52ABB8` | 20 |
| Division One · Two · Three | `0x52A908` · `0x52AC10` · `0x52AC70` | 24 cada una |
| Serie A · Serie B | `0x52B2D4` · `0x52B4AC` | 18 · 20 |
| Serie C1, gironi A y B | `0x52B510` · `0x52B534` | 18 cada uno |
| Division 1 · 2 (Francia) | `0x52E954` · `0x52E9A0` | 18 · 20 |
| Bundesliga 1 · 2 | `0x52EBAC` · `0x52EBDC` | 18 · 18 |
| Regionalliga Nord · Süd | `0x52EC0C` · `0x52EEC4` | 19 · 18 |

**No son las listas de PCF 2000**: ninguna coincide con la suya. Son las de la temporada 2000-01 que trae el Plus; las extranjeras van ordenadas por código, no por la clasificación del año anterior. Ningún equipo está en dos de ellas.

Una trampa: en `0x52B24C` está, byte a byte, la Serie B de PCF 2000. Es la del año anterior y el juego no la usa como liga; la buena es la de `0x52B4AC`.

Los países jugables son los seis de PCF 2000. Como allí, Argentina es jugable pero sus tablas no están localizadas: no cambies su número de equipos.

### Copas y listas fijas

| Lista | Posición | Plazas |
|---|---|---|
| Copa del Rey — finalistas y clubes de 1ª y 2ª | `0x52C900` | 2 + 42 |
| Copa del Rey — 2ªB | `0x52C9AC` | 68 |
| Copa de la Liga alemana | `0x4A7190` | 6 |
| Equipos europeos por país (lista fija) | `0x4A5E00` | 120 |
| Equipos europeos, bloque de 16 (lista fija) | `0x4A5EF0` | 16 |
| Grandes del mundo (lista fija) | `0x49CAB8` | 33 |

La Copa del Rey se encuentra igual que en PCF 2000: con el rótulo `VMADRID_` delante y `CREY` detrás. Aquí la de 2ªB tiene **68 plazas** que acaban justo donde empieza el rótulo `RONDA`; en PCF 2000 eran 67 y un cero. La Copa de la Liga alemana se localizó por su forma: seis códigos alemanes entre punteros de la tabla de métodos.

Las tres listas fijas son **idénticas byte a byte a las de PCF 2000**, en otro sitio. Son las listas que, como explica [la página del ejecutable](fdi-manager.html), se arrastran de una edición a otra sin decidir quién juega.

### Topes

| Tope | Dónde | De fábrica |
|---|---|---|
| Ofertas por semana | `0xEA3FD`, `0xEA6F0`, `0xEE074`, `0xEE134` (1 byte cada una) | 4 |
| Jugadores cedidos a la vez | `0xEA43A` (1 byte) | 4 |
| Extracomunitarios para fichar | función en `0x18B8A0` | 6 |
| Extracomunitarios para alinear | función en `0x18B8B0` | 3 |

Las ofertas, como en PCF 2000: dos comprobaciones y el número del aviso.

**Los extracomunitarios van en dos funciones**, no en una: una para fichar y otra para alinear, cada una al lado de su aviso («Non si possono ingaggiare più di 6 giocatori extracomunitari.» y «Non si possono inserire nella formazione più di 3 giocatori extracomunitari.»). Las dos son `mov eax, N; ret` (`B8 N 00 00 00 C3`) con diez bytes de relleno detrás, y se cambian con el mismo método de la copia propia que en PCF 7 y 2000. Si subes el de fichar, sube también el de alinear.

Una diferencia al localizar las tablas del cupo: en PCF 7 y 2000, la función vecina devuelve el texto del aviso directamente (`mov eax, texto; ret`). En PC Calcio 2000 Plus devuelve **una variable** (`mov eax, [variable]; ret`), y el puntero al texto lo copia en esa variable una rutina del arranque. Para saber qué aviso es, hay que seguir esa copia.

### Economía

Los dos bloques de PCF 2000 están aquí **con los mismos valores de fábrica**, comprobados byte a byte:

| Bloque | PC Calcio 2000 Plus | PCF 2000 |
|---|---|---|
| Precios | `0x49882C` | `0x43F050` |
| Merchandising | `0x497CF4` | `0x433CAC` |

La estructura es la de PCF 2000, en [la página del ejecutable](fdi-manager.html). La primera entrada de precios vale 2.500. El arreglo del ojeador de PCF 2000 **no se aplica** a este ejecutable: no está comprobado en él.

### Continentes y rótulos

**Los continentes** están en `0x496698`, que se localiza con la misma búsqueda de PCF 2000 (`02 4B 05 0C 12 13 16 18 1B 1E`, una sola vez en el fichero) y con los mismos bloques.

**Los rótulos de competición** van en italiano, en claro y en latin-1. Casi todos están en mayúsculas y en minúsculas: `SERIE A` y `Serie A`, `SERIE B` y `Serie B`, `COPPA ITALIA` y `Coppa Italia`, `SUPERCOPPA ITALIANA`, `COPPA DEI CAMPIONI`, `SUPERCOPPA EUROPEA`, `COPPA INTERCONTINENTALE`… La Copa del Rey es `COPPA DEL RE` / `Coppa del Re`. `Serie C1` y `Coppa UEFA` solo aparecen en minúsculas. Se cambian como en PCF 2000, sin pasarse del hueco.

## PC Calcio 2000 Europei

El mismo juego que PCF Selección Española Europa 2000, compilado aparte: un `manager.exe` de 4.243.456 bytes (MD5 `697fc4c6…`) en lugar del de 4.403.200. Las tres cosas que Houdini cambia en Europa 2000 están localizadas aquí.

### Los grupos

Las mismas tres tablas que en Europa 2000, con los mismos valores. Cada una está **una sola vez** en el fichero:

| Tabla | Europei | Europa 2000 | Qué es |
|---|---|---|---|
| A | `0x38CAD8` | `0x3AFDA0` | 51 códigos de 4 bytes y un cero: los 2 anfitriones y las 49 selecciones de la clasificación en orden |
| B | `0x3FCA68` | `0x423D7C` | los 9 grupos de clasificación, en códigos de 2 bytes, cada grupo cerrado con un 0 (58 valores) |
| Fase final real | `0x3FCADC` | `0x423DF0` | 16 códigos de 2 bytes, 4 grupos de 4 |

El molde no se cambia: 2 anfitriones y 9 grupos de 5, 6, 5, 6, 5, 5, 6, 5 y 6. Cada valor es el código del país. **Italia (36) tiene que estar**; en Europa 2000 es España (22) la que no puede faltar.

### Los dorsales fijos

De fábrica, el juego pregunta a la competición de las selecciones, por su método `+0x9C`, si tiene dorsales fijos, y la respuesta es que no: el dorsal de la ficha se sustituye por el puesto de la alineación. Son dos clases, con sus tablas de métodos en las direcciones `0x7863BC` y `0x7865A8`; su entrada `+0x9C` está en `0x386458` y `0x386644` del fichero.

| | Europei | Europa 2000 |
|---|---|---|
| Valor de fábrica: función `xor al, al; ret` (`32 C0 C3`) | `0x573920` | `0x6A6060` |
| Valor para respetar el dorsal: función `mov al, 1; ret` (`B0 01 C3`) | `0x5708C0` | `0x6A13B0` |

Son 8 bytes de datos: se cambian las dos entradas de 4 bytes y no se toca ninguna instrucción.

### Las fechas del torneo

Como en Europa 2000, no hay calendario en ningún fichero: cada fecha va escrita en el código, y para jugar el torneo en otro año se mueven **todas a la vez 28 años**, que es lo que tarda en repetirse el calendario. Los sitios se volvieron a sacar en este ejecutable con las mismas reglas que en el de Europa 2000:

| Año | Tamaño | Europei | Europa 2000 |
|---|---|---|---|
| 1998 | 4 bytes | 1 | 1 |
| 1999 | 2 bytes | 81 | 105 |
| 1999 | 4 bytes | 21 | 21 |
| 2000 | 2 bytes | 73 | 73 |
| 2000 | 4 bytes | 986 | 986 |
| 2001 | 2 bytes | — | 1 |
| **Total** | | **1.162** | **1.187** |

A Europei le faltan la comparación con 2001 y 24 escrituras de 1999. La función de fecha del juego, la que recibe día, mes y año, está en la dirección `0x50E730` (en Europa 2000, `0x50E7E0`), y el «año actual» es la variable de dos bytes de la dirección `0x8281D4`. Por ejemplo, en `0x64E80` está la comparación de ese año con 2000.

Antes de mover nada, Houdini comprueba que **cada uno** de los 1.162 sitios tiene el año esperado; si uno no cuadra, el ejecutable no es el del CD y no se toca.

## Lo que falta

- El `MANAGCAL.EXE` de PC Calcio 7 sin el Plus y el `managcal.exe` de la raíz de PC Calcio 2000: se reconocen, pero no tienen nada mapeado.
- En PC Calcio 7 Plus, las copas, los trofeos, los topes y trece de los dieciséis ajustes.
- En PC Calcio 2000 Plus, las tablas de Argentina, como en PCF 2000.
- Que el juego acepte en partida todos los cambios de esta página está **sin confirmar** mientras el soporte siga en curso.
