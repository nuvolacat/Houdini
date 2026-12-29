# 6.0 Oro: el modo Plus, temporada 98/99

La edición Oro de 6.0 trae, además de las dos temporadas de su base principal, un **modo Plus**: la Liga Manager y la ProManager con los equipos de la temporada 98/99. Tiene su propia base de equipos, `DBDAT\eqpcplus.pkf`, y, según el análisis del CD, su propio ejecutable, `manager2.exe`. Esta página separa lo comprobado en los ficheros de lo que aún es solo análisis.

## Lo comprobado en los ficheros

### El `manager.exe` lo anuncia

El `manager.exe` de 6.0 Oro (2.662.400 bytes) describe el modo en sus textos de inicio: permite seguir jugando la Liga Manager o la ProManager con los equipos y jugadores de la temporada 98/99 de Primera y Segunda División. Los textos están en claro, en latin-1, hacia `0x275F7D` y `0x276169`, junto a las rutas de sus iconos (`recursos\iconos\inicio\plusmanageron.bmp`, `pluspromanageron.bmp` y `ventana_plus.bmp`).

En ese ejecutable no aparecen como texto ni `eqpcplus` ni `manager2`, así que cómo se arranca el modo Plus no se ve desde aquí.

### `eqpcplus.pkf`: una base de equipos aparte

| Dato | Valor |
|---|---|
| Tamaño | 2.694.247 bytes |
| Formato | [contenedor PKF](v56-contenedor-pkf.html) normal |
| Entradas | 469, todas **DBC de equipo** |
| Nombres | `EQ97NNNN.DBC`, de `EQ970001.DBC` a `EQ979955.DBC` |

Cada entrada es un [DBC](v56-dbc.html) completo, con el mismo nombre que tendría el DBC suelto del equipo: el prefijo `EQ97` y el puntero de equipo con cuatro cifras. **No usa un prefijo propio**: es el mismo `EQ97` de la temporada 97/98 del fichero de equipos principal.

Comparado con `EQ022022.PKF` (7.116.036 bytes, 965 entradas: 481 `EQ96` y 484 `EQ97`):

| | Entradas |
|---|---|
| Nombres `EQ97` en los dos | 393 |
| Solo en `eqpcplus.pkf` | 76 |
| `EQ97` solo en el principal | 91 |

**Los datos son otros.** El mismo nombre no es el mismo equipo de la misma temporada: `EQ970001.DBC` (el Barcelona) mide 119.627 bytes y trae 23 jugadores en `eqpcplus.pkf`, y 146.857 bytes con 28 jugadores en el fichero principal.

La consecuencia práctica: **un mod que solo cambie el fichero de equipos principal deja el modo Plus con las plantillas de fábrica.**

## Lo que es solo análisis

Esto sale del estudio del CD de 6.0 Oro y no se ha podido comprobar contra el ejecutable, porque `manager2.exe` no está en la copia del juego con la que se ha hecho esta página:

- Que el modo Plus lo ejecuta **`manager2.exe`**, un ejecutable distinto del `manager.exe`.
- Que ese ejecutable lee los equipos de `eqpcplus.pkf`.
- El tamaño de `manager2.exe`. El código de Houdini lo da como 2.545.152 bytes, sin comprobar en el fichero.

Quedan **fuera de esta página**, porque no se han podido confirmar: el año base de la temporada en `manager2.exe`, la posición y la forma de sus tablas de divisiones, sus sitios de extracomunitarios y si el resto de la base (jugadores sueltos, imágenes, textos) se comparte con el modo normal.

## En Houdini

Hoy Houdini solo hace una cosa con el modo Plus: al generar el mod, **copia a `eqpcplus.pkf` los equipos editados que ya tienen entrada allí**. A cada uno le pone el mismo bloque que va en su DBC suelto, con el nombre que ya usa el índice (`EQ97` y el puntero). Los equipos sin tocar quedan byte a byte como estaban.

- Un equipo editado que **no** tiene entrada en `eqpcplus.pkf` no se añade.
- Houdini **no lee ni escribe `manager2.exe`**: en el modo Plus no cambian las divisiones, las copas ni las reglas.

El soporte del modo Plus está **pendiente**.
