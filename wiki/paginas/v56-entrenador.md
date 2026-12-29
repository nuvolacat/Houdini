# El entrenador y la táctica del equipo

El entrenador va antes de la lista de jugadores, dentro del mismo bloque del club. Se distingue porque **empieza con un `02`**, mientras que las fichas de jugador empiezan con `01`.

## Puede haber más de uno

Lo primero, porque es lo que más lectores rompe: **un equipo puede tener varios entrenadores**, no uno.

No es teórico ni un caso raro. Son los técnicos que dirigieron al equipo esa temporada, y los trae **contados por edición**:

| Edición | Clubes con más de uno | El que más |
|---|---|---|
| **6.0 Oro** | **46** | 5 |
| 5.0 Oro | 25 | 4 |
| 6.0 | 15 | 3 |
| 5.0 | 12 | 3 |
| Premier | 5 | 2 |
| Calcio | 1 | 2 |
| **Apertura 97 y 98** | **ninguno** | 1 |

El récord es del **Levante**, con cinco en una temporada: Emilio Cruz, José Enrique Díaz, Roberto Álvarez, Txutxi Aranguren y Pepe Balaguer. Y el Zaragoza lleva cuatro —Víctor Fernández, Nieves, Espárrago y Luis Costa—, que es exactamente lo que pasó aquel año.

Fíjate en las dos ediciones argentinas: **no traen ni un solo club con dos**. Si pruebas tu lector solo con ellas, este caso no aparecerá nunca y creerás que lo tienes resuelto.

El formato lo permite sin límite: pueden alternarse entrenadores y jugadores en el bloque. Un lector que dé por hecho que hay uno solo y salte al siguiente `01` se saltará fichas.

## Los campos

| Campo | Notas |
|---|---|
| Marca de inicio | siempre `02` |
| Puntero | su identificador |
| Nombre corto y nombre largo | texto, con la longitud por delante |
| Perfil | texto |
| Sistemas habituales | texto |
| Palmarés | texto |
| Anécdotas | texto |
| Última temporada | texto |
| Trayectoria | texto, con un formato propio de campos separados |
| Marca | un `03` que anuncia lo siguiente |
| Trayectoria como jugador | texto |
| Declaraciones | texto |

Los textos que no tienen contenido llevan una `x`. Vacíos del todo no valen — como en todo este formato, el campo tiene que estar aunque no diga nada.

## Cómo leerlos sin perder ninguno

Aquí hay un error fácil de cometer y difícil de detectar. La tentación es parar de leer textos cuando aparece uno vacío, o poner un límite de longitud razonable. **Las dos cosas están mal.**

La regla que sigue el juego es:

- Se leen **los seis textos aunque estén vacíos**. Un texto vacío no significa que se hayan acabado.
- El separador **se consume siempre**, haya contenido o no.
- El único límite de longitud es **el final del bloque**. Hay textos de más de dos mil caracteres y son legítimos.

Un lector que corte en el primer vacío se dejará la mitad de los textos de unos cuarenta entrenadores por edición. Y lo malo es que no falla: simplemente devuelve menos de lo que hay, y parece que esos entrenadores no tienen datos.

**Los clubes extranjeros no llevan estos textos.** Solo su nombre. Es la misma regla que con los jugadores.

## El reparto del hueco entre los dos nombres

Un detalle práctico que sorprende: el nombre corto y el nombre largo del entrenador **comparten el espacio disponible**. Si uno se queda corto, el otro puede aprovecharlo.

Esto es útil cuando quieres poner un nombre completo largo: puedes acortar el corto para hacerle sitio. Y es la razón de que a veces un nombre que parece que cabría no quepa — depende de lo que esté ocupando el otro.

## La táctica del equipo: siete bytes

Aparte de la táctica dibujada —las posiciones en el campo, que se explican en el bloque de equipo—, hay siete bytes que definen **cómo juega el equipo**:

| Byte | Qué controla | Valores |
|---|---|---|
| 1 | Porcentaje de toque | |
| 2 | Porcentaje de contragolpe | |
| 3 | Ataque | `0` ofensivo · `1` especulativo · `2` mixto |
| 4 | Entradas | `0` a `2`, de más suave a más dura |
| 5 | Marcaje | `0` en zona · `1` al hombre |
| 6 | Despejes | `0` al jugador · `1` en largo |
| 7 | Presión | `0` a `2` |

Son siete valores de un byte, así que se pueden cambiar sin ningún riesgo de descuadrar el bloque.

## Las quince formaciones

El juego trae **quince formaciones estándar**, y la táctica dibujada de un equipo es una copia de una de ellas. Se puede sustituir por la de otro equipo copiando sus ciento setenta y seis bytes.

| Formación | |
|---|---|
| 3-3-3-1 | 4-4-2 |
| 3-3-4 | 4-5-1 |
| 3-4-3 | 4-5-1 DP |
| 3-5-2 | 5-2-3 |
| 4-2-4 | 5-3-2 |
| 4-3-3 | 5-4-1 |
| 4-3-3 FCB | 5-4-1 DP |
| Por defecto | |

Las que llevan sufijo son variantes: la `FCB` es un 4-3-3 con otro reparto, y las `DP` colocan un media punta.

Si los 176 bytes de un equipo no coinciden con ninguna de las quince, es que tiene **una formación propia** — perfectamente válida, solo que sin nombre.

Cada formación trae además **la demarcación que le corresponde a cada una de las once posiciones**, y por eso al cambiar de formación el juego sabe qué tipo de jugador quiere en cada sitio.

Si quieres comprobar que estás copiando bien, mira el portero: **es idéntico en las quince**, y sus ocho valores son `0, 66, 42, 66, 0, 88, 0, 88`. Si el tuyo sale distinto, has empezado a contar en el sitio equivocado.

> **Un detalle si sacas las formaciones de otra fuente.** La base de datos original de Dinamic guarda cada formación en **174 bytes**, no en 176: omite los dos primeros, que son la coordenada de la zona del portero y **siempre valen cero**. Si copias esos 174 tal cual dentro del fichero, te faltarán dos bytes y toda la táctica saldrá corrida.

## Qué exige el juego a cada titular

La táctica dibujada no es solo un dibujo: el ejecutable la usa para decidir si cada titular está en su sitio, y castiga al que no lo está. La regla está sacada del propio `manager.exe` y existe en **6.0, 6.0 Oro y 5.0 Oro**. El 5.0 original no trae la tabla y no aplica nada de esto.

Son **dos comprobaciones distintas**, con dos castigos distintos:

| Comprobación | Qué mira | Si falla |
|---|---|---|
| Demarcación | La **primera demarcación** de la ficha contra el sitio del hueco | **−15 de moral** al titular (el resultado queda entre 30 y 99) |
| Línea | El **puesto** (portero, defensa, medio, delantero) contra la profundidad del hueco | Juega con la **media a ¾** |

Las dos son independientes: un jugador puede encajar en su demarcación y estar en un hueco de otra línea, o al revés.

### La demarcación: un rectángulo por cada una

Cada una de las dieciocho demarcaciones tiene un **rectángulo del campo**, en las mismas unidades que la táctica dibujada (el largo de 0 a 320, el ancho de 0 a 176 con el centro en 88). El juego mira si el punto del hueco cae dentro del rectángulo de la demarcación del jugador. Qué punto mira depende de la demarcación: el de **atacando** (valores 7 y 8 de la táctica dibujada) para las de ataque y el de **defendiendo** (valores 5 y 6) para las demás. El punto se usa tal cual, sin promediar ni cambiar de escala. Los bordes izquierdo y superior cuentan como dentro; el derecho y el inferior, como fuera.

| Código | Demarcación | Largo | Ancho | Punto |
|---|---|---|---|---|
| 1 | Portero | 0 – 20 | 60 – 120 | defendiendo |
| 2 | Lateral derecho | 0 – 100 | 120 – 180 | defendiendo |
| 3 | Lateral izquierdo | 0 – 100 | 0 – 60 | defendiendo |
| 4 | Líbero | 0 – 60 | 40 – 140 | defendiendo |
| 5 | Central izquierdo | 0 – 80 | 40 – 100 | defendiendo |
| 6 | Central derecho | 0 – 80 | 80 – 140 | defendiendo |
| 7 | Centrocampista derecha | 80 – 200 | 120 – 180 | defendiendo |
| 8 | Interior derecho | 80 – 200 | 80 – 140 | defendiendo |
| 9 | Delantero centro | 220 – 300 | 40 – 140 | atacando |
| 10 | Medio centro organizador | 100 – 200 | 40 – 140 | defendiendo |
| 11 | Centrocampista izquierda | 80 – 200 | 0 – 60 | defendiendo |
| 12 | Extremo derecho | 180 – 300 | 120 – 180 | atacando |
| 13 | Media punta por el centro | 180 – 260 | 40 – 140 | atacando |
| 14 | Extremo izquierdo | 180 – 300 | 0 – 60 | atacando |
| 15 | Medio centro defensivo | 40 – 100 | 40 – 140 | defendiendo |
| 16 | Media punta derecha | 180 – 260 | 80 – 180 | atacando |
| 17 | Media punta izquierda | 180 – 260 | 0 – 80 | atacando |
| 18 | Interior izquierdo | 80 – 200 | 40 – 100 | defendiendo |

En el ejecutable es una tabla de 18 filas de **20 bytes**: cinco enteros de cuatro bytes por fila —largo inicial, ancho inicial, largo final, ancho final y un `1` si se mira el punto de atacando—. Es **idéntica en las tres ediciones**, solo cambia dónde está:

| Ejecutable | Tamaño | La tabla empieza en |
|---|---|---|
| 5.0 Edición de Oro | 2.461.184 | `0x225010` |
| 6.0 | 2.617.344 | `0x2414D8` |
| 6.0 Edición de Oro | 2.662.400 | `0x249FE8` |

En 6.0 Oro la rutina que resta la moral empieza en `0x0AFCB0` del fichero.

Una consecuencia que sorprende: como la primera demarcación decide, **un lateral derecho dibujado en la banda izquierda pierde moral** aunque esté en un hueco de defensa. Y las tácticas de fábrica tampoco son perfectas: en 6.0 Oro, de los 2.607 titulares de los equipos con el once completo, **1.719 encajan** en su rectángulo (el 66 %).

### El fallo de 5.0 Oro

En 5.0 Oro la comparación del largo usa por error el **borde de la otra coordenada**: comprueba que el largo esté entre el ancho inicial y el largo final, en vez de entre el largo inicial y el largo final. Está en `0x1B4913` del fichero.

El efecto es que **tres demarcaciones no encajan nunca**, pongas al jugador donde lo pongas: **portero, lateral derecho y central derecho**, que son las que tienen el ancho inicial por encima del largo final. En el juego pierden siempre los 15 puntos de moral; comprobado dentro del juego. No es tu táctica: es el programa.

### La línea: la media a ¾

La otra comprobación mira el **puesto** del jugador y la profundidad del hueco, con estos límites (rutina en `0x0B11E0` de 6.0 Oro, límites en `0x0B13A8`):

| Puesto | El hueco tiene que tener |
|---|---|
| Defensa | el largo de defendiendo **hasta 106** |
| Medio | el largo de defendiendo **entre 90 y 181** |
| Delantero | el largo de atacando **desde 212** |
| Portero | ser el **hueco 1** |

Si no se cumple, el juego le cuenta la media a tres cuartos. El caso extremo es el portero fuera del hueco 1, o un jugador de campo en él: juega con **la mitad** de su media. En 6.0 Oro, de los mismos 2.607 titulares de fábrica, 2.123 están en un hueco de su línea (el 81 %).

Si al leer estas cifras te sale un 15 % en vez de un 66 %, has cambiado el punto de atacando por el de defendiendo.
