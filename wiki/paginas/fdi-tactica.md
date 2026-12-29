# La táctica en 7, 2000 y 2001

Cada equipo lleva una pizarra de 1.760 bytes con la posición de sus once jugadores en 40 situaciones distintas, y siete bytes de estilo de juego. Es la misma idea que en 5.0 y 6.0, con diez veces más detalle.

## La pizarra: 1.760 bytes

Son **11 jugadores × 40 zonas × 2 coordenadas**, cada coordenada de dos bytes. Sin cabecera, sin separadores:

```
posición del jugador j en la zona z = (j × 40 + z) × 4
    +0  x  (2 bytes)
    +2  y  (2 bytes)
```

con `j` de 0 a 10 y `z` de 0 a 39.

En 5.0 y 6.0 la misma estructura tenía 4 zonas por jugador (176 bytes). Aquí cada jugador sabe dónde colocarse **según dónde esté el balón y según quién lo tenga**.

### Los jugadores

El jugador `0` es el **portero**, y los once van en el mismo orden que los once primeros puestos de la plantilla (el byte de posición de cada ficha). Por eso cambiar quién es titular no exige tocar la pizarra: el que ocupa el puesto se coloca donde diga su fila.

Una comprobación fácil: el jugador `0` no sale de su área en ninguna de las zonas, en ninguno de los equipos de la base.

### Las coordenadas

- **`x` es el avance**: `0` es tu portería y el máximo es la portería rival. El portero ronda el 40.
- **`y` es la banda**: valores bajos a la **izquierda**, altos a la **derecha**.

El terreno mide, en estas unidades, unos **420 × 252** en PCF 7 y 2000, y **480 × 288** en 2001. La proporción es la misma —la de un campo real—; lo que cambia es la escala. Si dibujas la pizarra, usa la escala de cada edición o los jugadores te saldrán encogidos o fuera del campo.

### Las cuarenta zonas

Cada zona es una **situación del balón** combinada con **quién lo tiene**:

```
z = situación × 2 + estado        estado: 0 = con balón · 1 = sin balón
```

O sea, las zonas pares son tu equipo atacando y las impares, defendiendo. La diferencia se ve en los datos: con el balón, el equipo está de media 86 unidades más adelantado, en todas las tácticas de la base.

Las **20 situaciones** dividen el campo en **cuatro carriles** de izquierda a derecha, y cada carril en **pasos de avance**: cuatro en los carriles exteriores y seis en los dos centrales.

| Carril | Pasos | Situaciones |
|---|---|---|
| 0 (izquierda) | 4 | 0 a 3 |
| 1 (centro izquierda) | 6 | 4 a 9 |
| 2 (centro derecha) | 6 | 10 a 15 |
| 3 (derecha) | 4 | 16 a 19 |

Un ejemplo: el balón en el carril 1, en su primer paso, con tu equipo atacando, es la situación 4 y la zona `4 × 2 + 0 = 8`.

La división por carriles se confirma con la simetría del propio campo: los dos carriles exteriores dan cifras casi idénticas entre sí, y los dos interiores también. Una lectura en filas y columnas, que es lo primero que se le ocurre a cualquiera, no encaja en ninguno de los equipos.

### Mover a un jugador

Para dibujar la pizarra, la media de las cuarenta zonas de un jugador **no sirve**: dos jugadores que se cruzan de banda acaban con la misma media y salen uno encima del otro aunque en el partido nunca coincidan. Es mejor pintar una situación concreta —por ejemplo, el balón en el centro del campo— o los dos puntos que calcula el propio juego (ver más abajo). Para moverlo sin deformar su comportamiento:

1. Calcula su media en las zonas que quieras tocar: las cuarenta, solo las veinte de ataque o solo las veinte de defensa.
2. Suma la misma diferencia a cada una de esas zonas.

Así conserva cómo se desplaza con el balón y solo cambia su sitio de referencia. Recuerda que son números de dos bytes sin signo: no bajes de 0.

### Compartir pizarras

La pizarra es **intercambiable entre equipos**: copiar los 1.760 bytes de un club a otro le da exactamente la misma táctica. En PCF 7, 797 de los 876 equipos de la temporada 98 llevan la misma pizarra de fábrica.

## El estilo de juego: 7 bytes

Detrás de la pizarra, idénticos a los de 5.0 y 6.0:

| Byte | Campo | Valores |
|---|---|---|
| 0 | Toque | porcentaje, de 0 a 100 |
| 1 | Contragolpe | porcentaje, de 0 a 100 |
| 2 | Ataque | 0 a 2 |
| 3 | Entradas | 0 a 2 |
| 4 | Marcaje | 0 a 1 |
| 5 | Despejes | 0 a 1 |
| 6 | Presión | 0 a 2 |

El valor neutro, el que llevan muchos equipos, es `50 50 1 0 0 0 0`.

Son bytes, así que admiten hasta 255, pero el toque y el contragolpe son porcentajes: por encima de 100 no tienen sentido.

## Cómo lee el juego la pizarra: dos puntos por jugador

Al cargar la táctica, el ejecutable **no usa las cuarenta zonas para decidir quién está bien colocado**. Reduce cada jugador a dos puntos:

- **Con balón**: la media de sus veinte zonas pares, restando antes `14` a la `x` y `12` a la `y`.
- **Sin balón**: la media de sus veinte zonas impares, restando antes `8` a la `x` y `9` a la `y`.

Antes de promediar recorta cada coordenada al campo (`x` de 0 a 398, `y` de 0 a 228). En 2000 y 2001 además la pasa a su escala: en 2000, `x × 454 / 398` e `y × 275 / 228`, en enteros; en 2001, con dos factores en coma flotante del ejecutable, que dan un campo de unos 396 × 240.

### La línea de cada hueco

Con esos dos puntos el juego decide la **línea** de cada hueco, que es el color de su fila en la pantalla de Táctica (amarillo portero, verde defensa, azul medio, rojo delantero):

1. El hueco 1 es siempre el portero.
2. Si la `x` sin balón es menor que 128, defensa.
3. Si no, y la `x` con balón llega a 290, delantero.
4. Si no, medio.

### El triángulo rojo

Cada una de las dieciocho demarcaciones tiene un **rectángulo del campo**. El jugador encaja si el punto de su hueco cae dentro del rectángulo de **su primera demarcación**: el punto con balón para las de ataque (delantero centro, extremos y medias puntas) y el punto sin balón para las demás. Si no encaja, el juego le pinta el **triángulo rojo** en la pantalla de Táctica y le baja la moral (de 99 a 94 en esa pantalla). El puesto general (portero, defensa, medio, delantero) no interviene.

La tabla son 18 filas de **20 bytes**: cinco enteros de cuatro bytes —`x` inicial, `y` inicial, `x` final, `y` final y un `1` si se mira el punto con balón—, en el orden de los códigos de demarcación del 1 al 18.

| Ejecutable | Tamaño | Tabla de rectángulos | Rutina que comprueba | Rutina de la línea |
|---|---|---|---|---|
| PCF 7 | 4.939.776 | `0x43C8B0` | `0x0CA440` | `0x0BFB80` |
| PCF 2000 | 5.115.904 | `0x433B28` | `0x09AF00` | `0x091310` |
| PCF 2001 | 7.991.296 | `0x72E420` | `0x0AFBF0` | `0x0A29A0` |

Las posiciones son del fichero. Las tablas de 2000 y 2001 son iguales entre sí y distintas de la de 7, porque van en la escala de cada una. Otra diferencia: en PCF 7 el borde derecho e inferior del rectángulo cuentan como fuera; en 2000 y 2001, como dentro.

Las dos primeras filas, para comprobar que estás en el sitio:

| Demarcación | PCF 7 | 2000 y 2001 |
|---|---|---|
| Portero | `0, 87, 29, 174, 0` | `0, 91, 30, 183, 0` |
| Lateral derecho | `0, 174, 145, 261, 0` | `0, 183, 151, 275, 0` |

Comprobado dentro de PCF 7 con el Barcelona de fábrica y reordenado: la regla acierta en los 22 titulares probados y en los 11 colores de fila. 5.0 Oro y 6.0 tienen una regla de la misma familia, con otros castigos: está en [el entrenador y la táctica](v56-entrenador.html).

### Quién entra en el once

En 2000 y 2001, el once lo forman los once primeros puestos de la plantilla, pero **solo cuentan los jugadores con ficha en el club** (la marca `0` de la lista de jugadores del equipo; ver [el registro de equipo](fdi-equipo.html)). Si uno de los once primeros no tiene ficha, el juego no lo alinea y **los de detrás suben un hueco**: cada uno acaba en el sitio de la pizarra del anterior. Es una forma muy común de llenar un equipo de triángulos sin haber tocado la táctica.

## Las tácticas predefinidas

PCF 7 trae diez en `DBDAT\TACTICS\PREDEF.001` a `.010`, de 1.848 bytes cada una. Son estas formaciones: 3-4-3, 3-5-2, 4-3-3, 4-4-2, 5-3-2, 5-4-1, 4-2-4, 5-2-3, 4-5-1 y 3-3-3-1. Cada una son once bloques de **168 bytes**, uno por jugador:

| Posición | Tamaño | Qué es |
|---|---|---|
| +0 | 4 × 2 bytes | los dos puntos que usa el juego: `x` e `y` con balón, `x` e `y` sin balón |
| +8 | 20 × 8 bytes | las veinte situaciones: `x`, `y` con balón y `x`, `y` sin balón, **ya con el desplazamiento restado** |

Para pasar una a la pizarra del equipo, cada situación da dos zonas —la par con balón y la impar sin balón— y hay que **sumar el desplazamiento** que resta el juego al cargar (`+14`, `+12` con balón; `+8`, `+9` sin balón). Así, al cargarla, el juego obtiene exactamente los mismos puntos que con su botón. En su 4-4-2 los delanteros son los huecos 8 y 9, no los dos últimos.

La pizarra que comparten casi todos los equipos de fábrica de PCF 7 **es su 5-3-2**, byte a byte: 797 de los 876 equipos de la temporada 98 y 813 de los 898 de la 99.

2000 y 2001 traen sus propios `predef.001` a `.010`, también de 1.848 bytes e iguales entre las dos ediciones, pero los cuatro primeros valores de cada bloque **no son** esas medias: su significado está sin confirmar.
