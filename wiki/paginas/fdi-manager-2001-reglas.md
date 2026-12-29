# Reglas del ejecutable de PCF 2001

Además de las tablas de equipos, el `MANAGER.EXE` de PCF 2001 lleva escritas en su código muchas reglas de juego: el año en que empieza la partida, quién es comunitario, cuántos extracomunitarios caben en cada liga, las fechas del final de temporada, los dorsales permitidos o las plazas europeas de cada país. Esta página recoge las que están localizadas y comprobadas, con sus posiciones, sus bytes de fábrica y la forma segura de cambiarlas.

## Antes de nada: el ejecutable

Todo lo de esta página vale **solo para el `MANAGER.EXE` de 7.991.296 bytes**. El de PCF 2000 (5.115.904) es otro programa y no tiene estas rutinas en los mismos sitios.

Es un ejecutable plano: **posición en el fichero = dirección en memoria − `0x400000`**. Salvo que se diga otra cosa, las posiciones son del fichero.

| Sección | Posición | Tamaño en disco | Tamaño en memoria |
|---|---|---|---|
| `.text` | `0x1000` | `0x668000` | `0x6674C3` |
| `.rdata` | `0x669000` | `0xBA000` | `0xB93FA` |
| `.data` | `0x723000` | `0x79000` | `0xACEA4` |
| `.tls` | `0x79C000` | `0x1000` | `0xA20` |
| `.rsrc` | `0x79D000` | `0x2000` | `0x1730` |

Para saber si un ejecutable es este, mira dos firmas de código: en `0xC55D7`, `8B 15 70 0C BB 00` (la vuelta de la rutina de comunitarios), y en `0x4155DA`, `0F BF 36 83 F8 03` (el cálculo del día de la semana; si el año ya se ha cambiado, ahí hay un `E9` con un salto y un `90`). Si no coinciden, no apliques nada de lo que sigue.

### Los huecos

Varias reglas necesitan más código o más texto del que cabe en su sitio. Para eso se usa el **relleno a ceros del final de `.text` y de `.rdata`**: es parte del fichero, el sistema lo carga con el resto de la página y no lo usa nadie. Así el ejecutable **no cambia de tamaño**.

| Hueco | Desde | Hasta | Bytes |
|---|---|---|---|
| Comunitarios | `0x6684C3` | `0x6688C3` | 1.024 |
| Comunitarios por liga | `0x6688C3` | `0x668CC3` | 1.024 |
| Cupos de extracomunitarios, funciones | `0x668CC3` | `0x668FE0` | 797 |
| Día de la semana | `0x668FE0` | `0x669000` | 32 |
| Cupos de extracomunitarios, textos (en `.rdata`) | `0x722400` | `0x723000` | 3.072 |

El primero empieza justo donde acaba el código de `.text` (su tamaño en memoria). En un ejecutable de fábrica los cinco están a cero; si alguno no lo está, otra herramienta lo ha usado.

Después de escribir en un hueco conviene **ampliar el tamaño en memoria de la sección** hasta el último byte usado, sin pasar del tamaño en disco. El campo está en la cabecera de la sección, en +8. No es imprescindible, porque el sistema carga páginas enteras, pero así no se depende de cómo cargue cada sistema ese relleno.

La única regla de esta página que sí cambia el tamaño del ejecutable es la de añadir una liga, que crea una sección nueva. Se explica aparte, en «Ligas nuevas en PCF 2001».

## Año de comienzo

De fábrica, la primera temporada es la 2000-2001. El año no está en un solo sitio: aparece **1.727 veces** como constante dentro del código, entre `0x8962` y `0x50884E`.

| Ancho | Valor de fábrica | Sitios |
|---|---|---|
| 2 bytes | 2000 | 150 |
| 2 bytes | 2001 | 100 |
| 4 bytes | 2000 | 40 |
| 4 bytes | 2001 | 1.435 |
| 4 bytes | 1988 | 1 |
| 4 bytes | 1975 | 1 |

Para cambiar el año se suma **la misma diferencia** a los 1.727 sitios a la vez. Antes de escribir, comprueba que todos tienen ya la misma diferencia con su valor de fábrica. Si alguno no cuadra, el ejecutable lo ha tocado otra herramienta, y no hay que escribir nada. No sirve buscar los bytes de un año a bulto: muchas apariciones de `D0 07` o `D1 07` son parte de otras instrucciones y cambiarlas cuelga el juego. La lista de sitios es la del Editor de PCF 2001.

Una partida guardada con un año no se puede cargar con otro: hace falta **partida nueva**.

### El día de la semana

El calendario está pensado para 2000-2001: la liga en fin de semana y las copas entre semana. Con otro año, las mismas fechas caen en otros días. El juego calcula el día de la semana con dos rutinas gemelas:

- **A**, en `0x4155DA`. Es la que decide el calendario. Empieza con `movsx esi, word [esi]` / `cmp eax, 3` (`0F BF 36 83 F8 03`).
- **B**, en `0x41567A`, 160 bytes después. Calcula igual y solo cambia la tabla de salida. La usan unas 120 llamadas que deciden en qué día caen los desempates, los descensos y las promociones.

La corrección va en la **A**. Sus 6 bytes se sustituyen por un salto al hueco del día de la semana (`E9` + desplazamiento + `90`). En el hueco van 14 bytes: las dos instrucciones originales con un `add esi, k` en medio (`0F BF 36 83 C6 k 83 F8 03`) y un `E9` de vuelta a `0x4155E0`. Es decir: **la rutina calcula el día con el año + k**.

El valor de `k` se elige para que, durante 60 temporadas seguidas, cada fecha de agosto a junio caiga en el mismo día de la semana que en 2000-2001. Se prueba de −100 a 100, primero el positivo y el más pequeño. Algunos resultados:

| Año | k |
|---|---|
| 2001 | −1 |
| 2024 | +4 |
| 2025 | +3 |
| 2026 | +2 |
| 2027 | +1 |

Con el año de fábrica, `k` es 0: no hay salto, y el hueco se deja a cero.

**La rutina B se deja como viene.** Corregirla en su sitio es posible: sus 15 bytes del ajuste de mes se reescriben con un `add esi, k`, igual que en PCF 7. Pero no está validado en partida, y en PCF 6.0 Oro tocar estas rutinas dejaba las pantallas con los colores cambiados. Qué efecto tiene en los desempates y promociones dejarla sin corregir con otro año está **sin confirmar**.

## Fechas de la Copa de la Liga y fin de temporada

La Copa de la Liga (`CLIGA`, con sus partidas en `actliga\CLIGA…CPT`) se juega en **8 rondas de ida y vuelta con 16 fechas fijas**, del 15 de mayo al 23 de julio. Con ellas la temporada se alarga por encima de la Intertoto.

Cada fecha es una variable global que el programa rellena al arrancar con un inicializador propio de 24 bytes:

```
C6 05 [g]   día     mov byte [g], día
C6 05 [g+1] mes     mov byte [g+1], mes
66 C7 05 [g-2] año  mov word [g-2], año
C3                  ret
```

El primero está en `0x26A200` y los demás siguen **cada 0x30 bytes**. El día va en +6, el mes en +13 y el año (2 bytes) en +21. Para cambiar una fecha basta con el día y el mes. El año lo mueve el cambio de año de comienzo: estos inicializadores llevan 2001 y forman parte de los 1.727 sitios.

| Ronda | Fábrica (ida · vuelta) | Calendario que acaba el 15 de junio |
|---|---|---|
| 1 | 15/05 · 22/05 | 15/05 · 18/05 |
| 2 | 29/05 · 05/06 | 21/05 · 24/05 |
| 3 | 15/05 · 22/05 | 15/05 · 18/05 |
| 4 | 29/05 · 05/06 | 21/05 · 24/05 |
| 5 | 12/06 · 19/06 | 27/05 · 30/05 |
| 6 | 29/06 · 03/07 | 02/06 · 05/06 |
| 7 | 10/07 · 17/07 | 08/06 · 11/06 |
| 8 | 19/07 · 23/07 | 13/06 · 15/06 |

Las rondas 1 y 2 repiten las fechas de la 3 y la 4: de fábrica se juegan dos grupos en paralelo, y la segunda columna lo respeta.

**Ninguna fecha puede ir antes del 15 de mayo.** Un calendario que empezaba el 8 de mayo hacía que el juego se parase hacia la jornada 33 con «La aplicación no puede continuar». Empezando el 15 de mayo, como el de fábrica, la temporada sigue bien. El motivo exacto no está localizado.

## Calendarios compilados: Serie C1 y Primera argentina

Las ligas extranjeras de 2001 **no sortean su calendario**: lo escribe el código con instrucciones `mov word [dirección], código` que llevan dentro el código de cada club. Si cambias los equipos de una de estas divisiones y no su calendario, los partidos siguen enfrentando a los clubes de antes: la división avanza de jornada, pero sus partidos son entre equipos que ya no están en su tabla.

El mapa del calendario dice, para cada plaza de la tabla de la división, **las posiciones del fichero donde está el código de ese club** dentro de esas instrucciones. Al recolocar la división, cada club nuevo se escribe en las posiciones de la plaza que ocupa. El orden de la tabla importa: decide los cruces de cada jornada.

Las veinte divisiones que ya estaban mapeadas, de Inglaterra, Italia (A y B), Francia, Alemania, Portugal, Escocia, Holanda y Bélgica, suman 9.124 posiciones. Se añaden tres:

| División | Tabla | Plazas | Posiciones |
|---|---|---|---|
| Serie C1, grupo A | `0x733340` | 18 | 258 |
| Serie C1, grupo B | `0x733364` | 18 | 258 |
| Primera argentina | `0x737794` | 20 | 254 |

Las 9.894 posiciones tienen hoy, en el ejecutable de fábrica, exactamente el código del club de su plaza. Cuántas posiciones tiene cada plaza varía, de 1 a 19.

**La Primera argentina no se sortea** (antes se creía que sí): lleva sus 19 jornadas en el código. Las dos Primera B argentinas **no están mapeadas** todavía. La liga española sí se sortea al empezar y no tiene calendario en el ejecutable.

## Dorsales hasta el 99

De fábrica el juego trabaja con dorsales del 1 al 50, en dos sitios:

- **Al incorporar un jugador**: si su dorsal ya está ocupado o pasa de 50, el juego le pone el primero libre. Es la comparación `cmp eax, 50` en `0xBECFC`, dentro de la rutina de `0xBEC80`.
- **La pantalla «Dorsales»**: la ventana se crea en `0x31FA0` y guarda sus 50 botones dentro de su propio objeto, de 0x184 bytes cada uno y a partir de +0x251C. El objeto mide 0xBA68 bytes.

Para llegar al 99, el objeto se agranda a 0xBA68 + 99 × 0x184 = **0x15074 bytes**. Los 99 botones nuevos van en la parte añadida, a partir de +0xBA68, y todos los sitios que usan los botones pasan a apuntar ahí, con sus topes de 50 → 99. El bloque viejo queda sin usar y el resto del objeto no se mueve. La rejilla ya es de 10 por fila: los 99 botones ocupan 10 filas.

| Posición | Qué es | Fábrica | Con 99 |
|---|---|---|---|
| `0x31FBC` | tamaño del objeto (`push`) | `68 68 BA 00 00` | `68 74 50 01 00` |
| `0x3205A` · `0x3205C` | constructor: cuántos botones y dónde | `6A 32` · `8D 86 1C 25 00 00` | `6A 63` · `8D 86 68 BA 00 00` |
| `0x32506` · `0x32508` | destructor | `6A 32` · `8D 8F 1C 25 00 00` | `6A 63` · `8D 8F 68 BA 00 00` |
| `0x5E075F` · `0x5E076C` | limpieza si falla el constructor | `6A 32` · `05 1C 25 00 00` | `6A 63` · `05 68 BA 00 00` |
| `0x32969` · `0x32A20` | maquetación de la rejilla | `8D AE 1C 25 00 00` · `83 F9 32` | `8D AE 68 BA 00 00` · `83 F9 63` |
| `0x32A4E` · `0x32A5B` · `0x32A65` | marcar los dorsales ocupados | `83 F8 32` · `8B 84 96 9C 25 00 00` · `8D 8C 96 1C 25 00 00` | `83 F8 63` · `8B 84 96 E8 BA 00 00` · `8D 8C 96 68 BA 00 00` |
| `0x32BA2` · `0x32C22` · `0x32C6B` | botón de un dorsal (índice = dorsal) | `8D 8C 8E 98 23 00 00` (y `8D 8C 96`, `8D 8C 8E`) | `… E4 B8 00 00` |
| `0x32CB9` · `0x32CCC` · `0x32CD3` | clic en un dorsal | `83 F8 32` · `8B 94 8E 9C 25 00 00` · `8D 8C 8E 1C 25 00 00` | `83 F8 63` · `8B 94 8E E8 BA 00 00` · `8D 8C 8E 68 BA 00 00` |
| `0xBECFC` | regla al incorporar un jugador | `83 F8 32` | `83 F8 63` |
| `0x66D9B0` · `0x66D9C0` | mapa de mensajes: último control del clic y del paso del ratón | `5D 01 00 00` | `8E 01 00 00` |

Los botones son los controles `0x12C` en adelante (`0x12B` + dorsal). El mapa de mensajes de la ventana, en `0x66D9A8`, tiene entradas de 16 bytes (código, primer control, último control, función). Solo pasaba el clic y el paso del ratón hasta el `0x15D`, el dorsal 50.

Todo son sustituciones del mismo tamaño: no hay código nuevo. Además se arregla un fallo de fábrica: la pantalla no comprueba que el dorsal sea ≤ 50 al pintarlo, y un dorsal del 51 al 99 escribía fuera de los 50 botones. El cambio vale para partidas empezadas.

## Comunitarios

Qué nacionalidades son comunitarias en todo el juego. Es una tabla de un byte por código de país, con un 1 en los comunitarios, y el código la rellena a mano al arrancar. La rutina está en `0xC552A`:

```
8B 0D 80 0C BB 00   mov ecx, [0xBB0C80]   (la tabla)
B0 01               mov al, 1
88 41 cc            mov [ecx+código], al  (uno por país)
…
```

El último país está en `0xC55CE`, que vuelve a cargar `ecx` y marca el 53. La lista acaba en `0xC55D7`. De fábrica marca 19 países: Alemania (2), Austria (5), Bélgica (12), Dinamarca (18), Escocia (19), España (22), Finlandia (23), Francia (24), Grecia (26), Holanda (27), Inglaterra (30), Irlanda (31), Irlanda del Norte (32), Italia (36), Luxemburgo (38), Noruega (44), País de Gales (45), Portugal (47) y Suecia (53).

Para cambiar la lista **entera**:

1. En el hueco de comunitarios se escribe la cabecera de la rutina (`8B 0D 80 0C BB 00 B0 01`), un `88 41 cc` por país (o `88 81` + 4 bytes si el código pasa de 127) y un `E9` de vuelta a `0xC55D7`.
2. Los 6 primeros bytes de `0xC552A` pasan a ser `E9` + salto al hueco + `90`.

En 1.024 bytes caben más de trescientos países. Hay una tercera forma que conviene reconocer: un salto en `0xC55CE`, al final de la lista, que **añade** países a los de fábrica en lugar de sustituirlos. Es la de un parche antiguo de la comunidad. Cualquier otra cosa en estas posiciones es de otra herramienta: no toques nada.

## Comunitarios por liga y cupo de extranjeros

Cada competición es una clase con su tabla de métodos (vtable). **El método 50, en +0xC8 de la vtable**, decide si un país cuenta como extracomunitario en esa competición. Recibe el país en la pila y devuelve 1 si cuenta. De fábrica, todas las clases apuntan a la misma función, `0x5DB690` en memoria, que consulta la lista general.

Para que en una liga cuenten como comunitarios algunos países más, por ejemplo los británicos en Inglaterra o los brasileños con doble nacionalidad en Portugal, se escribe para esa liga una función propia en el hueco de comunitarios por liga, alineada a 16 bytes, y se apunta a ella el método 50 de **todas las clases de la liga**:

```
8B 44 24 04         mov eax, [esp+4]
25 FF FF 00 00      and eax, 0xFFFF
3D pppppppp 0F 84 … cmp eax, país / je no_cuenta   (uno por país de la excepción)
50                  push eax
E8 …                call 0x4C5FB0       (consulta general, en memoria)
83 C4 04            add esp, 4
F6 D8 1B C0 40      neg al / sbb eax, eax / inc eax   (1 si no es comunitario)
C2 04 00            ret 4
no_cuenta:
33 C0 C2 04 00      xor eax, eax / ret 4
```

Una liga sin excepciones vuelve a apuntar a `0x5DB690`.

**El cupo de extranjeros** es una variante de la misma función. En la liga marcada cuentan para el cupo **todos los jugadores de fuera del país**, comunitarios o no, como en Argentina. La función compara primero con el país de la propia liga y luego con los de la excepción, y si no coincide ninguno devuelve 1 (`B8 01 00 00 00 C2 04 00`) sin consultar la lista general. Como va en el mismo método 50, no choca con las excepciones, y sin la casilla la función es la de siempre, byte a byte. El tope es el del cupo de extracomunitarios de la liga.

| Liga | País | Vtables de sus clases (en memoria) |
|---|---|---|
| España | 22 | `0xA7C670` `0xA7C92C` `0xA7CBE0` `0xA7CEF8` `0xA7C468` `0xA7D210` |
| Italia | 36 | `0xA79DAC` `0xA7A000` `0xA7A39C` `0xA7A69C` `0xA7AA00` `0xA7D484` |
| Portugal | 47 | `0xA7F704` `0xA7FB68` `0xA845E4` `0xA84838` |
| Francia | 24 | `0xA8115C` `0xA815C0` `0xA83D2C` `0xA83F80` |
| Inglaterra | 30 | `0xA7739C` `0xA77610` `0xA77E48` `0xA78174` `0xA78504` `0xA77194` `0xA7D894` `0xA7D68C` |
| Alemania | 2 | `0xA7FFCC` `0xA80430` `0xA80894` `0xA80CF8` `0xA84188` `0xA843DC` `0xA8732C` |
| Bélgica | 12 | `0xA7DCA4` `0xA7E108` `0xA852FC` `0xA85550` |
| Holanda | 27 | `0xA7E56C` `0xA7E9D0` `0xA84EA0` `0xA850F4` |
| Escocia | 19 | `0xA7EE34` `0xA7F29C` `0xA84A40` `0xA84C98` |
| Argentina | 3 | `0xA7DA9C` `0xA82264` `0xA82684` |

Argentina no entra en las excepciones por liga: solo en los cupos de la sección siguiente. Antes de escribir, comprueba que todas las clases de una liga apuntan a la misma función. Si no, es un parche de otra herramienta.

## Cupos de extracomunitarios por liga

En las mismas vtables, **a partir del método 35 (+0x8C) hay cuatro punteros seguidos**:

| Método | Qué devuelve |
|---|---|
| 35 (+0x8C) | el tope de extracomunitarios en plantilla |
| 36 (+0x90) | el texto del aviso al fichar |
| 37 (+0x94) | el tope de alineados |
| 38 (+0x98) | el texto del aviso al alinear |

Los topes son funciones de 6 bytes, `B8 N N N N C3` (`mov eax, N` / `ret`). Una división sin norma devuelve 0 con `33 C0 C3` y no se toca. **«Sin límite» es 65535.** Los de fábrica:

| Liga | En plantilla | Alineados |
|---|---|---|
| España | 5 | 3 (dos de sus clases no tienen norma) |
| Italia | 6 | 3 (una clase sin norma) |
| Portugal | 6, y 5 en la clase de su 2ª (`0xA7F704`) | 4 |
| Francia | 6 | 3 |
| Inglaterra | sin límite | 3 |
| Alemania | sin límite | 6 |
| Bélgica, Holanda, Escocia | sin límite | sin límite |
| Argentina | 4 | 4 |

Para cambiar el cupo de una liga, se escriben en el hueco de funciones las funciones `mov eax, N` / `ret` necesarias, una por valor distinto y alineadas a 8 bytes. En el hueco de textos van los avisos nuevos, en Latin-1, terminados en cero y alineados a 4: «No se permite contratar más de N jugadores extracomunitarios.» y «No se permite alinear a más de N jugadores extracomunitarios.», en singular si N es 1. Las funciones de aviso son también `mov eax, dirección del texto` / `ret`. Después se apuntan los cuatro métodos de **todas las clases con norma** de la liga. Con «sin límite» se deja el aviso de fábrica.

En Argentina, y en las ligas con el cupo de extranjeros, el aviso dice «extranjeros» en lugar de «extracomunitarios». Antes de escribir se vuelven a poner los punteros de fábrica en todas las ligas: una liga que no se cambia, o que se cambia a su valor de fábrica, queda como el original.

Qué jugadores cuentan como extracomunitarios lo deciden las dos reglas anteriores.

## Salarios y cláusulas

Un `double` de 8 bytes en `.rdata`, en `0x66D638`, que vale **1,5** de fábrica. El programa lo usa para calcular salarios y cláusulas de rescisión, y lo lee desde **siete sitios**: cuatro multiplicaciones y tres comparaciones. El cambio no se limita a una pantalla. El Editor de PCF 2001 ofrece de 1,5 a 4,0 de medio en medio, y fuera de esos valores no se ha probado.

## Plazas europeas por país

Al arrancar, una rutina, en `0x6003A0` en memoria (`0x2003A0` en el fichero), rellena tres tablas «país → plazas», una por copa. Repite el mismo bloque para cada país: `mov eax, N` (las plazas), `mov word [esp+10h], país` y dos llamadas que guardan el par. **España, Inglaterra, Italia, Francia y Alemania no están**: sus plazas salen del código de su liga.

Para cambiar las plazas de un país, se sustituye solo el primer byte del inmediato de `mov eax, N` (`B8 N 00 00 00`). La tabla da la posición de ese byte y su valor de fábrica.

| País (código) | Copa de Europa | UEFA | Intertoto |
|---|---|---|---|
| Grecia (26) | 2 · `0x2003A7` | 7 · `0x200A2B` | 6 · `0x20107B` |
| Austria (5) | 2 · `0x2003F5` | 2 · `0x200A6D` | 2 · `0x2010C8` |
| Rusia (50) | 2 · `0x200425` | 2 · `0x200A9D` | 2 · `0x2010ED` |
| Croacia (17) | 2 · `0x20043F` | 2 · `0x200AB7` | 2 · `0x20111D` |
| Dinamarca (18) | 3 · `0x200464` | 2 · `0x200ADC` | 2 · `0x201137` |
| Suecia (53) | 1 · `0x200494` | 2 · `0x200B01` | 2 · `0x20115C` |
| Noruega (44) | 2 · `0x2004B5` | 2 · `0x200B26` | 2 · `0x20118C` |
| Rep. Checa (48) | 2 · `0x2004D3` | 2 · `0x200B4B` | 2 · `0x2011A6` |
| Suiza (54) | 1 · `0x200503` | 3 · `0x200B7B` | 3 · `0x2011CB` |
| Polonia (46) | 1 · `0x20051D` | 3 · `0x200B95` | 3 · `0x2011FB` |
| Escocia (19) | 1 · `0x200542` | 2 · `0x200BBA` | 2 · `0x201215` |
| Rumanía (49) | 1 · `0x200572` | 2 · `0x200BEA` | 2 · `0x20123A` |
| Bélgica (12) | 6 · `0x20058C` | 7 · `0x200C04` | 8 · `0x201268` |
| Ucrania (56) | 1 · `0x2005BA` | 3 · `0x200C27` | 3 · `0x201282` |
| Chipre (15) | 1 · `0x2005DF` | 2 · `0x200C57` | 2 · `0x2012A7` |
| Israel (35) | 1 · `0x2005F9` | 2 · `0x200C71` | 2 · `0x2012D7` |
| Hungría (29) | 2 · `0x20061E` | 3 · `0x200C96` | 3 · `0x2012F1` |
| Georgia (62) | 1 · `0x20064E` | 2 · `0x200CC6` | 2 · `0x201316` |
| Eslovaquia (20) | 1 · `0x200668` | 3 · `0x200CE0` | 3 · `0x201346` |
| Letonia (112) | 1 · `0x20068D` | 1 · `0x200D05` | 1 · `0x201360` |
| Holanda (27) | 6 · `0x2006BB` | 10 · `0x200D33` | 7 · `0x20138E` |
| Portugal (47) | 5 · `0x2006D5` | 8 · `0x200A48` | 8 · `0x2010AE` |
| Turquía (55) | 2 · `0x2006FA` | 2 · `0x200D4D` | 2 · `0x2013B3` |
| Eslovenia (21) | 1 · `0x20072A` | 2 · `0x200D72` | 2 · `0x2013CD` |
| Finlandia (23) | 1 · `0x200744` | 1 · `0x200DA2` | 1 · `0x2013F2` |
| Bielorrusia (7) | 1 · `0x200769` | 2 · `0x200DBC` | 2 · `0x201422` |
| Islandia (33) | 1 · `0x200799` | 2 · `0x200DE1` | 2 · `0x20143C` |
| Bulgaria (11) | 1 · `0x2007B3` | 2 · `0x200E11` | 2 · `0x201461` |
| Macedonia (39) | 1 · `0x2007D8` | 2 · `0x200E2B` | 2 · `0x201491` |
| Lituania (37) | 1 · `0x200808` | 2 · `0x200E50` | 2 · `0x2014AB` |
| Moldavia (42) | 1 · `0x200822` | 2 · `0x200E80` | 2 · `0x2014D0` |
| Irlanda del Norte (32) | 1 · `0x200847` | 2 · `0x200E9A` | — |
| Yugoslavia (58) | 2 · `0x200877` | 3 · `0x200EBF` | — |
| Estonia (90) | 1 · `0x200891` | 3 · `0x200EEF` | — |
| Malta (40) | 1 · `0x2008B6` | 2 · `0x200F09` | — |
| Irlanda (31) | 2 · `0x2008E6` | 3 · `0x200F2E` | — |
| Armenia (114) | 1 · `0x200900` | 2 · `0x200F5E` | — |
| Luxemburgo (38) | 1 · `0x200925` | 2 · `0x200F78` | — |
| Islas Feroe (34) | 1 · `0x200955` | 2 · `0x200F9D` | — |
| Azerbaiyán (6) | 1 · `0x20096F` | 2 · `0x200FCD` | — |
| Liechtenstein (77) | 0 · no se cambia | 1 · `0x200FE7` | — |
| Bosnia (9) | 1 · `0x2009C1` | 2 · `0x20100C` | — |
| Andorra (75) | 0 · no se cambia | 1 · `0x20103C` | — |
| Albania (1) | 1 · `0x2009FD` | 2 · `0x20105D` | — |

Son 44 países en la Copa de Europa, 44 en la UEFA y 31 en la Intertoto. Se pueden poner **de 0 a 4 plazas**. Liechtenstein y Andorra llevan en la Copa de Europa un `xor eax, eax` de 2 bytes en lugar del `mov`: ahí no cabe otro valor.

Los valores de 5 a 10 de Grecia, Bélgica, Holanda y Portugal **no son un número de plazas**: parecen una regla propia del juego para esos países, y qué hace exactamente está **sin confirmar**. Si los cambias, ese país pasa a tener las plazas que pongas, como los demás.

## Premios de las copas europeas

Los premios en dinero de la Copa de Europa y de la UEFA van en el código como `push` de un `float` de 4 bytes (`68` + valor), en pesetas. Están en la liguilla, los cuartos, las semifinales y la final de la Copa de Europa, y en las semifinales y la final de la UEFA. Para multiplicarlos, se escribe en cada sitio el valor de fábrica por el factor, redondeado a la unidad. Todos los sitios de una copa deben quedar con el mismo factor.

| Copa | Posición del valor (millones de pesetas de fábrica) |
|---|---|
| Copa de Europa | `0x21B9B0` (530) `0x21BA57` (424) `0x21BD77` (106) `0x21BDD9` (106) `0x21BEA5` (79) `0x21BED8` (106) `0x21BEE8` (53) `0x21BF15` (79) `0x21BF27` (106) `0x21BF37` (53) `0x21C184` (79) `0x21C1B7` (106) `0x21C1C7` (53) `0x21C1F0` (79) `0x21C202` (106) `0x21C212` (53) `0x21C3F0` (1.060) `0x21C400` (848) `0x21C42F` (1.060) `0x21C43F` (848) |
| UEFA | `0x2285EA` (400) `0x22862C` (325) |

Qué ronda paga cada uno de estos sitios no está desglosado.

## gfxwin.dll: cierres al liberar imágenes

`gfxwin.dll` es la librería gráfica del juego, una DLL de Windows que va junto al `MANAGER.EXE`. La copia comprobada mide 1.097.797 bytes. Tiene un fallo que cierra el juego de golpe: al liberar imágenes lee un puntero del objeto y llama a uno de sus métodos **aunque el puntero no sea válido**. El código está en la posición `0x67592` de la DLL:

```
8B 4E 38   mov ecx, [esi+38h]
50         push eax
8B 11      mov edx, [ecx]
FF 52 60   call [edx+60h]
```

La corrección sustituye esos 9 bytes por `E9` + salto + cuatro `90`, que llevan a un hueco libre al final de su `.text`, en `0xBC100`. Ahí se repiten las mismas instrucciones, pero solo si el puntero es una dirección, ≥ `0x10000`, y se vuelve a `0x6759B` (22 bytes en total):

```
8B 4E 38            mov ecx, [esi+38h]
81 F9 00 00 01 00   cmp ecx, 10000h
72 06               jb vuelta
50 8B 11 FF 52 60   push eax / mov edx,[ecx] / call [edx+60h]
E9 …                vuelta: jmp 0x6759B
```

Se aplica solo si la DLL tiene en `0x67592` los 9 bytes de fábrica y el hueco está a cero, o si ya tiene la corrección. Quitarla devuelve los 9 bytes y deja el hueco a cero. El `MANAGER.EXE` no se toca.

## Ligas nuevas

Se puede añadir una liga entera, copiando otra del juego, aunque es una prueba con limitaciones. Es la única regla de 2001 que añade una sección al ejecutable. Cómo se hace y qué le falta está en «Ligas nuevas en PCF 2001».

## Derechos de televisión de 2ª B (en curso, sin publicar)

> **En curso, sin publicar.** Está en una rama de desarrollo, no en la versión publicada.

Con un equipo de poca categoría, el juego original genera **ofertas de televisión con cifras absurdas**, de miles de millones, que luego entran en la caja. El constructor de ofertas de televisión, en `0x492710` en memoria (`0x92710` en el fichero), recibe la categoría del equipo como argumento y la tiene en `ebx`. En `0x92724`, `cmp ebx, 7` / `jae` manda las categorías 7, 8 y 9, casi toda la 2ª B, a un tramo aparte en `0x928F2`. El campo +0 de la oferta es el importe «por todos los derechos»:

| Categoría | Importe +0 (millones) |
|---|---|
| 0 | 5.000 |
| 1 | 3.625 |
| 2 | 2.500 |
| 3 | 1.625 |
| 4 | 1.000 |
| 5 | 625 |
| 6 | 500 |
| 7, 8, 9 | **no se escribe** |

**El tramo de las categorías 7 a 9 no escribe nunca el campo +0.** La oferta acaba de reservarse en memoria, y el importe se queda con lo que hubiera allí. El resto del tramo sí lo rellena: +4, +0x14 y +0x18 a cero, el byte +0x1C a cero, y +8 y +0x10 según un número al azar de 0 a 5 (en `edi`):

| Azar | +8 | +0x10 |
|---|---|---|
| 0 o 1 | 130 − 10 × categoría | 5 |
| 2 o 3 | 130 − 10 × categoría | 0 |
| 4 o 5 | 0 | 0 |

Justo después, en `0x92939`, el juego copia +8 en +0xC.

**El arreglo** sustituye los 71 bytes de `0x928F2` por otros 71 que hacen lo mismo de forma más corta y además ponen el importe: **350, 250 y 150 millones** para las categorías 7, 8 y 9 (1.050 − 100 × categoría). También ponen a cero los tres bytes +0x1D a +0x1F, que el juego escribe enseguida de todos modos. Los campos +4 a +0x1C quedan como antes y sobran bytes, que se rellenan con `90`. Se aplica solo si están los 71 bytes de fábrica. Si ya están los nuevos, no se hace nada, y con cualquier otra cosa no se toca nada.

PCF 2000 no tiene el fallo: en su constructor (`0x86880` en el fichero) las categorías 7 y siguientes lo ponen todo a cero, también el importe.

## El orden importa

Varias reglas pueden ir en el mismo ejecutable, y no se pisan: cada una tiene sus posiciones y su hueco. Solo hay una dependencia: **la liga nueva se aplica la última**. Copia funciones y vtables de su liga plantilla, y así se lleva lo que hayan cambiado las demás reglas. No hereda las excepciones de comunitarios por liga de la plantilla: su método 50 vuelve a la consulta general.

Cada regla lee primero lo que hay. Puede ser lo de fábrica, la propia regla ya puesta o algo desconocido, y **en este último caso no se escribe nada**.

## Créditos

El cambio de año con la corrección del día de la semana, la corrección de `gfxwin.dll`, los comunitarios, las excepciones por liga, los cupos de extracomunitarios y el multiplicador de salarios vienen del **Editor de PCF 2001**, creado por Pablinho y continuado por Stojakovic. Las posiciones y los bytes coinciden con los suyos.

La idea de los dorsales hasta el 99, las fechas de la Copa de la Liga, el cupo de extranjeros, las plazas y los premios europeos y la liga nueva parte del mod «Ligas del Mundo» de **queque**. Las posiciones y el código descritos aquí son propios: no reproducen los del mod.
