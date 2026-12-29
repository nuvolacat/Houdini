# Reglas del MANAGER.EXE de PCF 7

Además de las tablas de divisiones y copas, el `MANAGER.EXE` de PCF 7 lleva escritas en su código muchas reglas de juego: el año de comienzo, quién es comunitario, los cupos de extracomunitarios, la economía, el mercado de la máquina, la progresión y la retirada de los jugadores, el calendario… Esta página recoge las que Houdini sabe cambiar, con su posición, su valor de fábrica, cómo se cambian y lo que se sabe que puede salir mal.

Todo lo de aquí vale **solo para el `MANAGER.EXE` de PCF 7 con la extensión, de 4.939.776 bytes**. Las posiciones están comprobadas contra ese ejecutable.

## Antes de nada

### Posiciones

El ejecutable es **plano**: la posición en el fichero es la dirección en memoria menos `0x400000`, en todas sus secciones. **Todas las posiciones de esta página son posiciones en el fichero**; cuando se habla de una variable que solo existe en memoria (las de la sección `.data` sin inicializar, por encima de `0x8B3000`), se dice «en memoria» y se da la dirección.

| Sección | Posición en el fichero | Tamaño en disco | Tamaño en memoria (VirtualSize) |
|---|---|---|---|
| `.text` | `0x1000` | `0x42A000` | `0x4298F2` |
| `.rdata` | `0x42B000` | `0x66000` | `0x658DC` |
| `.data` | `0x491000` | `0x22000` | `0x966148` |

### Cómo se cambia cada regla sin romper nada

Las reglas siguen las de siempre: **solo se sustituye, nunca se añade ni se quita**, y el fichero no cambia de tamaño. Además, cada regla tiene tres garantías:

1. **Se reconoce antes de tocarla.** Antes de escribir, se comprueban los bytes de alrededor (el código de la instrucción, con el número como comodín). Si no casan, esa regla no se ofrece y no se escribe nada: es lo que pasa con un ejecutable de otra edición o tocado por otra herramienta.
2. **Volver a fábrica deja el ejecutable idéntico.** Cada regla sabe deshacerse: los números vuelven a su valor, los saltos a su destino original y las cuevas se vuelven a llenar con lo que había (ceros o `CC`).
3. **No se fían de que el hueco esté libre.** Las que necesitan código nuevo lo ponen en una **cueva**: un hueco a cero o de relleno `CC` que se comprueba vacío antes de usarlo.

### El hueco del final de `.text`

La mayoría de las cuevas van en el relleno que queda entre el final del código (`0x42A8F2`) y el final de su última página (`0x42B000`): 1.806 bytes a cero. Windows carga ese relleno porque mapea por páginas, pero para no depender de ello, al acabar se **amplía el VirtualSize de `.text`** (el campo de 4 bytes en `0x208`) hasta cubrir el último byte escrito, sin pasar del tamaño en disco.

El reparto del hueco, de fábrica a cero:

| Posición | Bytes | Quién lo usa |
|---|---|---|
| `0x42A900` · `0x42A920` | 22 · 24 | Arreglos de fallos del juego (ver al final); amplían el VirtualSize a `0x429938` |
| `0x42AA00` | 217 (se exigen 224 a cero) | Lector de `comunitarios.txt` |
| desde `0x42AB00` | lo que haga falta | Economía (cueva de vallas, multiplicador de entradas, precio en pantalla) |
| `0x42AB80` | 56 (se exigen 64) | Progreso: atributos secundarios |
| `0x42ACE0` | 104 | Corrección del sorteo de selecciones |
| `0x42AD50` | de 58 a 73 (se exigen 80) | Retirada forzosa |
| `0x42ADC0` | 32, reservados | Botones anchos del Euromanager con 1ª RFEF |
| `0x42AE00` – `0x42AF76` | 55 + 29 + 65 + 18 + 118 | EuroPromanager |
| `0x42AF80` | 64, reservados | Pantalla del Euromanager con 1ª RFEF (código y rótulos) |
| el primer hueco de 8 libre | 8 cada una | Funciones de cupo de extracomunitarios que no existían |

Las posiciones son las preferidas: si una está ocupada, la regla busca el siguiente hueco a cero del tamaño que necesita, alineado a 16. El orden de escritura importa: primero los arreglos de fallos, después los ajustes, porque varios buscan sitio a partir del VirtualSize. La economía nunca escribe antes de `0x42AB00` y salta los dos trozos reservados del Euromanager: hasta la 1.26.1226.1736, el multiplicador de las entradas y el de las vallas podían acabar escritos encima de los rótulos del Euromanager con la 1ª RFEF.

Los textos nuevos (los avisos de extracomunitarios) van en el relleno del final de `.rdata`, de `0x4908DC` a `0x491000`.

## Año de comienzo

**De fábrica: 1999.** Rango admitido: de 1999 a 2046.

El año no está en un sitio: está escrito en **1.160 constantes de 16 bits** repartidas por todo el programa. 120 llevan el año base (1999, `CF 07`) y 1.040 el siguiente (2000, `D0 07`): el calendario, las fechas de partida nueva, las comparaciones de temporada, las edades y también el tope del «efecto 2000», el que solo acepta nacidos hasta el año 2000. La primera está en `0x2D06` y la última en `0x2EB4C9`.

**Cómo se cambia:** todas a la vez. Las 120 pasan al año nuevo y las 1.040 al siguiente. Solo cambia el byte bajo (el `07` se queda), y por eso el rango acaba en 2046. Antes de escribir se comprueba que las 1.160 llevan el mismo año; si una no cuadra, no se toca ninguna. Con el tope del efecto 2000 movido al año siguiente al nuevo, los nacidos después de 2000 calculan bien su edad.

**Riesgos:**

- **No basta con las 13 instrucciones que usan la variable de la fecha.** El método antiguo (las instrucciones con `5C 8B 8C 00 CF 07`, los dos cargadores de la partida guardada y el `B0 01` del día y el mes) arrancaba en el año nuevo pero **colgaba la simulación**. Lo sustituyó el de las 1.160 constantes.
- Las edades salen de restar el año de nacimiento al año del juego. Si se cambia el año sin mover los nacimientos, todos los jugadores envejecen o rejuvenecen lo mismo.

### El día de la semana (en pruebas)

El calendario está pensado para la temporada 1999-2000: con otro año, las mismas fechas caen en otros días de la semana. El juego calcula el día con la congruencia de Zeller en **dos funciones gemelas**: una en `0x2EB5C0`, la que coloca cada fecha del calendario en su día, y otra 160 bytes después, en `0x2EB660`, la que usan unas 120 llamadas para decidir en qué día caen los desempates, los descensos y las promociones.

**Cómo se corrige:** en las dos se reescriben **en el sitio** los 15 bytes del ajuste de mes, en `0x2EB5DA` y en `0x2EB67A`. De fábrica son `0F BF 36 83 F8 03 7D 06 83 C0 0D 4E EB 01 40`; corregidos, hacen lo mismo y además suman al año un desplazamiento `k` antes de calcular: `0F BF 36 83 C6 k 3C 03 7D 04 83 C0 0C 4E 40`. El `k` es el que hace que, durante 60 temporadas, cada fecha de agosto a junio caiga en el mismo día de la semana que en el calendario original; con `k = 0` vuelven los bytes de fábrica. La primera función es byte a byte la misma que la de PCF 2001, y se corrige con el mismo criterio.

**Riesgos:** retoca el código del juego y **no está probado en partida**. En la 1.26.1215.0032 pasó a aplicarse sola al cambiar el año; desde la 1.26.1215.2101 va aparte y no se aplica si no se pide, porque un retoque del mismo tipo en PCF 6.0 Oro dejaba las pantallas con los colores revueltos.

## Comunitarios

**De fábrica:** 19 nacionalidades comunitarias, escritas en el código.

La función que prepara la tabla de comunitarios empieza en `0xDBB4D`. Marca los países uno a uno con instrucciones `mov [reg+código], al` (`88 41 cc` o `88 42 cc`, donde `cc` es el código del país) sobre una tabla de banderas, un byte por país, que vive en memoria (puntero en `0x8BF800`, tamaño en `0x8BF804`). Los nombres de los países no están en el ejecutable.

**Cómo se cambia:** el ejecutable aprende a leer un fichero de texto, `comunitarios.txt`, en la carpeta del juego. El final de la función (`0xDBE69`, `81 C4 00 01 00 00 C3`: `add esp, 0x100` y `ret`) se cambia por un `jmp` a una cueva de 217 bytes en `0x42AA00`. La cueva:

1. abre `comunitarios.txt` con `fopen(…, "rb")`; si no existe, no hace nada y el juego usa su lista interna;
2. lee de una vez los primeros **1.024 bytes** y cierra el fichero;
3. pone a cero toda la tabla de banderas: el fichero **sustituye entera** a la lista interna;
4. recorre el texto: cada número es un código de país que pasa a ser comunitario; cualquier otro carácter separa, y `;` comenta hasta el final de la línea;
5. repite el `add esp, 0x100` y el `ret` que había tapado.

Las direcciones de `fopen`, `fread` y `fclose` se toman de la tabla de importaciones del ejecutable, por su nombre.

**Riesgos:** el juego solo lee los primeros 1.024 bytes del fichero; lo que pase de ahí no cuenta. Sin la cueva, el fichero no tiene ningún efecto; con la cueva y sin el fichero, el juego se comporta como el de fábrica.

## Extracomunitarios

Cada competición del juego es una clase con su tabla de métodos en `.rdata`, y cuatro de sus entradas, las **31 a 34** (a `+0x7C`, `+0x80`, `+0x84` y `+0x88` del inicio de la tabla), son esta regla:

| Entrada | Qué es | Forma de la función |
|---|---|---|
| 31 | Máximo en la plantilla, al fichar | `mov eax, N` · `ret` (`B8 N 00 00 00 C3`); 65.535 es sin límite |
| 32 | Texto del aviso al fichar | `mov eax, dirección del texto` · `ret` |
| 33 | Máximo alineable a la vez | `mov eax, N` · `ret` |
| 34 | Texto del aviso al alinear | `mov eax, dirección del texto` · `ret` |

Así que **plantilla y alineados son dos números distintos**: en Primera, de fábrica, se pueden tener 6 extracomunitarios en la plantilla y alinear 4.

Las funciones de fábrica que se usan:

| Devuelve | Posición |
|---|---|
| 0 (`xor eax, eax` · `ret`) | `0x16A810` |
| 3 | `0x158480` |
| 4 | `0x1A5DC0` |
| 6 | `0x158470` |
| sin límite (65.535) | `0x1A5DA0` |

Y los valores de fábrica por competición (posición de su tabla de métodos):

| Competición | Tablas | Plantilla · alineados |
|---|---|---|
| Primera · Segunda · Copa del Rey | `0x44F010` · `0x44F440` · `0x44EE4C` | 6 · 4 |
| Segunda B | `0x44F900` | 0 · 3 |
| Supercopa de España | `0x44FE48` | 6 · 3 |
| Premier · First · Second · Third · F.A. Cup · Worthington Cup · Charity Shield · otra inglesa sin nombre | `0x449F30` · `0x448DF0` · `0x44A3D8` · `0x44A998` · `0x4502F8` · `0x450134` · `0x4489FC` · `0x448BC0` | sin límite · 3 |
| Serie A · Serie B · Copa de Italia · Supercopa de Italia · otra italiana sin nombre | `0x44D1A8` · `0x44D63C` · `0x452284` · `0x44E02C` · `0x44CF9C` | 6 · 3 |
| Otra italiana sin nombre | `0x44DB34` | 0 · 0 |
| Bundesliga 1 · 2 · Copa de Alemania · Copa de la Liga · otra alemana sin nombre | `0x450894` · `0x4504BC` · `0x452BE8` · `0x455A4C` · `0x4529DC` | sin límite · 4 |
| División 1 · 2 · Copa de Francia · otra francesa sin nombre | `0x451044` · `0x450C6C` · `0x452818` · `0x45260C` | 6 · 3 |
| Copa de Europa · UEFA · Supercopa de Europa · Intercontinental · Trofeo de Campeones · Desafío América-Europa · Pretemporada · Amistoso · Simulador Mundial · los siete trofeos de verano · dos sin identificar | `0x453D5C` · `0x454B40` · `0x454D08` · `0x44AF9C` · `0x4553A4` · `0x44B160` · `0x44C764` · `0x452F70` · `0x453134` · de `0x44E1F0` a `0x44EC88`, cada `0x1C4` · `0x448838` · `0x452448` | 6 · 3 |

**Lo que no hay que hacer** es cambiar la `N` de una de esas funciones. El compilador **fusiona las funciones idénticas**: la `mov eax, 3` · `ret` de `0x158480` la usan muchas otras clases para cosas que no tienen nada que ver con el cupo, y cambiarla altera esas otras cosas (en PCF 7, la pantalla de elegir equipo llegó a pintar grupos de 2ªB de más).

**Cómo se cambia:** se cambia el **puntero** de la entrada de esa competición, para que apunte a otra función que devuelva el número elegido:

1. si el número es de los de fábrica (0, 3, 4, 6 o sin límite), a su función de la tabla de arriba;
2. si no, a una secuencia `B8 nn nn nn nn C3` que ya exista en el código;
3. y si tampoco, a una función nueva de 8 bytes (`mov eax, N` · `ret` · `nop` · `nop`, alineada a 8) en el hueco del final de `.text`.

El aviso se ajusta al número: «No se permite contratar más de N jugadores extracomunitarios.» y «No se permite alinear a más de N jugadores extracomunitarios.». Si ese texto ya existe en `.rdata` se reutiliza; si no, se escribe al final de `.rdata`, y su entrada 32 o 34 apunta a una función `mov eax, texto` · `ret` creada igual. Con «sin límite», el aviso vuelve al de fábrica, porque no llega a enseñarse. Volver al valor de fábrica restaura los dos punteros originales, y al final se ponen a cero las funciones y textos creados que ya no usa ninguna tabla.

**Riesgos:** las versiones de Houdini anteriores a la 1.26.1212 tenían dos topes globales (el 4 y el 3), con una copia de la función en el relleno de `90` que la sigue (8 bytes después de su inicio). Un mod que ya los tuviera puestos los sigue aplicando; el ajuste por competición los sustituye. Son extracomunitarios los jugadores cuya nacionalidad no está en la lista de comunitarios.

## Límite de plantilla

**De fábrica: 30.** Rango: de 16 a 99, probado en el juego hasta 40.

La acción de fichar del jugador humano cuenta la plantilla con una llamada en `0x4BEC2` y, si hay N o más, enseña el aviso de plantilla completa: `cmp eax, N` · `jae` (`83 F8 N 0F 83 EC 03 00 00`). El número es el byte de `0x4BEC9`. Es el único sitio donde se comprueba.

**Riesgos:** solo vale para el humano. La máquina tiene su propio tope (ver «Mercado»).

## Cambios por partido

**De fábrica: 3.** Rango: de 1 a 11.

Cada partido guarda los cambios que le quedan a cada equipo en dos campos de su ficha (`+0x20` y `+0x28`):

- **Valor inicial** al crear el partido: `mov ecx, 3` (`B9 03 00 00 00`), con el número en `0x1B6F8C`.
- **Al cargar una partida**, esos dos campos se leen en `0x1B6AC3` (`8B 02 89 43 20`) y `0x1B6AEB` (`8B 08 89 4B 28`).

**Cómo se cambia:** el número de `0x1B6F8C` y, para que las partidas cargadas también lo usen, las dos lecturas pasan a ser un `call` a un trocito que pone el número elegido (`C7 43 20 N 00 00 00 C3` y `C7 43 28 N 00 00 00 C3`). Los dos trocitos van en huecos de relleno de ocho `90` del propio código, en `0x1B74F1` y `0x1B59A7`. Con 3, todo vuelve a como estaba.

## Economía

Cada concepto se reconoce y se cambia por separado.

| Concepto | Dónde | Patrón | De fábrica | Rango |
|---|---|---|---|---|
| Ofertas de televisión | `0xBB60F`; el número, 4 bytes en `0xBB613` | `8D 04 12 BA K K K K 2B D0 B8 1F 85 EB 51` | 102 | de 102 a 2.040 |
| Duración de cada oferta de televisión | `0xB56A5`; el número en `0xB56A9` | `8B 56 08 6A N 89 56 0C E8` | 5 años | de 1 a 9 |
| Ofertas de vallas | `0xE1121` | `0F AF E9 89 6E 08` | ×1 | de ×1 a ×127 |
| Ingresos por entradas | `0xBBC94` y `0xBBD63`; el puntero en `0xBBC9C` y `0xBBD69` | `fmul dword [p]`, con `p` = `0x43C844` | 0,01 | de ×1 a ×20 |
| Precio mostrado en pantalla | `0x383B0` y los saltos de `0x3B709` y `0x3B799` | `8B 81 98 00 00 00 C3 90 90 90` · `89 44 24 04 57` | ×1 | el mismo que las entradas |

- **Televisión.** El importe base de cada oferta se multiplica por K/102. Con 102 es ×1; 153 es ×1,5, 510 es ×5 y 2.040 es ×20. Se cambia el número de 4 bytes.
- **Vallas.** El juego calcula precio × vallas × partidos con `imul ebp, ecx` · `mov [esi+8], ebp`. Para multiplicarlo, esa instrucción pasa a ser `jmp cueva` · `nop`, hacia 16 bytes en el hueco del final de `.text`: `imul ebp, ecx` · `imul ebp, ebp, N` · `mov [esi+8], ebp` · `jmp` de vuelta a `0xE1127`. Si la cueva ya existe, solo se cambia la N; con ×1 la cueva se queda, multiplicando por 1.
- **Entradas.** Ingresos por partido = espectadores × precio × un número de coma flotante de 4 bytes que vale 0,01 y que **comparten las dos rutinas**. Para otro valor se reserva un flotante propio en el hueco del final de `.text`, se apuntan a él las dos instrucciones y se escribe 0,01 × N. Si ya apuntan al hueco, solo se cambia el flotante.
- **Precio en pantalla.** Sin esto, la pantalla del estadio enseña el precio de siempre y la taquilla cobra el multiplicado. Con el MANAGER.EXE de fábrica, la función de `0x383B0` (`mov eax, [ecx+0x98]` · `ret`) recibe en `0x383B6` un `imul eax, eax, N` · `ret`, y cada uno de los dos saltos pasa a ir a una cueva propia de 16 bytes (`imul edx, eax, N` · `mov [esp+4], edx` · `push edi` · `jmp` de vuelta). Si el ejecutable ya traía el precio desviado por otra herramienta, con `lea eax, [eax+eax*2]` (×3), se cambia ese ×3 por `imul` con la N de las entradas. Viene apagado.

**Riesgos:** tras escribir, se vuelve a leer el ejecutable; si algo pedido no ha quedado así, no se guarda nada. El precio en pantalla está comprobado en el juego.

## Gradas

**De fábrica:** las tres ampliaciones de aforo (+4.000, +8.000 y +12.000 asientos) duran 20, 35 y 50 semanas, y cuestan semanas × tarifa de la categoría del club × 1.000.000 de pesetas.

Las tres opciones son la obra de tipo 1 de la rutina de precios de las obras, que empieza en `0xC0720` y se reconoce por sus 16 primeros bytes (`8B 4C 24 08 8B 44 24 10 8B 54 24 14 83 EC 08 49`).

- **Semanas:** tres `mov dword [edx], semanas` (`C7 02` y 4 bytes) en `0xC076B`, `0xC0763` y `0xC075B`, para +4.000, +8.000 y +12.000.
- **Tarifas:** una tabla de saltos de 9 entradas en `0xC0A0C` (categorías 0 a 8) y un `ja` en `0xC0778` (categoría 9 o más) llevan a bloques de 11 bytes `mov dword [eax], tarifa` · `jmp` a `0xC09AD`, donde la tarifa es un número de coma flotante, en millones por semana: de la categoría 0 a la 9, 85, 75, 65, 55, 45, 40, 35, 30, 25 y 20. Esos bloques **los comparten otras obras**.

**Cómo se cambia:** las semanas, en su sitio. El dinero no se toca en los bloques compartidos: las gradas pasan a tener **diez bloques propios**, uno por categoría, en huecos de relleno `CC` del código (`0x383455`, `0x3890A2`, `0x3EDAD2`, `0x3EDB85`, `0x3EDBA5`, `0x3EDC61`, `0x3EDCB3`, `0x3EDD05`, `0x3EDE35` y `0x3EDE55`), y la tabla de saltos y el `ja` apuntan a ellos. Cada bloque salta a un trocito común (`0x3EDF22`, 11 bytes, que recoge la opción elegida, y `0x3EDEA1`, 14 bytes, que multiplica) que multiplica la tarifa por un factor de cada opción, guardado como tres flotantes en `0x3EDF02`. El factor sale de un divisor del precio y de un modo:

- **independiente** (de fábrica): factor = (semanas originales ÷ divisor) ÷ semanas elegidas, y el precio es el original dividido por el divisor, dure lo que dure la obra;
- **proporcional**: factor = 1 ÷ divisor, y una obra más corta sale más barata.

Volver a fábrica rellena otra vez de `CC` los huecos y devuelve la tabla y el `ja` a los bloques compartidos. Las zonas, el equipamiento y los servicios no se tocan.

## Personal técnico

Casi todo son plazos al azar con la forma `push N` · `call rand` · `add esp, 4` · `add al, B`: duran de B a B+N−1 semanas. Para un mínimo y un máximo se escribe N = máximo − mínimo + 1 y B = mínimo.

| Regla | Dónde | De fábrica |
|---|---|---|
| Secretario técnico: plazo de una búsqueda | `push` en `0x8DF90` y `0xACE5E` (las dos rutinas que lo ponen; se escriben igual) | de 18 a 24 semanas |
| Ojeador: plazo de las búsquedas de juveniles | `push N` en `0x6A543`; cálculo en `0x6A588` (`B1 K 42 57 D1 EA D0 E2 2A CA 02 C1 88 47 07`) | rand(6) + 20 − nivel redondeado a par: de 18–23 semanas con nivel 1 a 10–15 con nivel 9 |
| Entrenador de juveniles: cuántos entrena a la vez | función en `0xB8145`: `mov eax, X` · `ret` para los niveles 1-2, 3-4 y 5-6, y `add eax, X` para el 7-8 (el 9 es el 7-8 más uno) | 1, 2, 2 y 3 |
| Cartera de fichajes: espera inicial, equipo español con datos | `mov byte [esi+0x24], X` en `0xCC87B` | 1 semana, fija |
| Cartera: España, otros casos · Europa · resto del mundo | tres plazos en `0xCC840`, `0xCC855` y `0xCC86A` | de 2 a 3 · de 3 a 5 · de 5 a 7 |
| Cartera: segunda fase | `push N` en `0xCC919` e `inc al` (`FE C0`) en `0xCC977` | de 1 a 2 |

- **Ojeador fijo:** para que el plazo no dependa del nivel se anula con dos `90` la resta del nivel (`2A CA`, en `0x6A590`) y K pasa a ser el mínimo. Volver a «según el nivel» repone N = 6, K = 20 y la resta.
- **Segunda fase de la cartera:** para otro mínimo, el `inc al` pasa a ser `add al, mínimo` (`04 mínimo`, también de 2 bytes).

La misma lógica se reconoce también en el MANAGER.EXE sin la extensión, con otras posiciones, que esta página no detalla.

## Mercado de la máquina

Todo está en la rutina diaria de fichajes de la máquina, que empieza en `0xB6CA0` y se ejecuta una vez al día por equipo. Son nueve bytes de comparaciones; antes de tocarlos se comprueban enteros los cuatro tramos de código que los rodean, con los nueve como comodín.

| Regla | Byte | De fábrica |
|---|---|---|
| Solo intenta fichar si su plantilla tiene menos de… | `0xB6CD1` (`cmp eax, N`) | 25 jugadores |
| Probabilidad diaria: sigue si rand(jugadores) < tope | `0xB6CE3` | 16 (con 16 jugadores o menos, siempre) |
| Equipos con el indicador `+0x50` a cero: solo 1 de cada N días | `0xB6CF2` (`push N` · `call rand`) | 35 |

Y la **ventana de medias**: cada fuente de candidatos compara la media de cuatro atributos del candidato con la de la plantilla del equipo, y lo descarta si está más de INF puntos por debajo o más de SUP por encima:

| Fuente | Código desde | INF | SUP |
|---|---|---|---|
| Transferibles | `0xB709C` | `0xB70A2` (2) | `0xB70AD` (4) |
| Cedibles | `0xB735F` | `0xB7365` (2) | `0xB736C` (4) |
| Búsqueda general | `0xB7498` | `0xB749A` (2) | `0xB74A7` (2) |

Una ventana más ancha por arriba hace que los jugadores de media alta reciban ofertas.

## Progreso de los jugadores

Todo está en la función de desarrollo anual de cada jugador, que empieza en `0xC9FF0`.

**Veteranos** (bloque en `0xCA027`). `cmp eax, EDAD` · `jb` (edad en `0xCA029`, **30** de fábrica). Desde esa edad, cada uno de cuatro atributos se compara con `cmp al, U` y, si vale al menos U, se le resta `sub al, D`:

| Atributo | U | D |
|---|---|---|
| Velocidad | `0xCA033` (35) | `0xCA037` (5) |
| Resistencia | `0xCA045` (35) | `0xCA049` (5) |
| Agresividad | `0xCA057` (33) | `0xCA05B` (3) |
| Entradas | `0xCA069` (33) | `0xCA071` (3) |

**Jóvenes** (bloque en `0xCA07D`). `cmp eax, EDAD` · `jae` (edad en `0xCA07F`, **25** de fábrica). A los menores de esa edad, fuera del equipo oculto de juveniles, se les hace la media de Calidad, Velocidad, Resistencia y Agresividad, y suben según tres tramos:

| Tramo | Media menor de | Partidos jugados esta temporada | Suben |
|---|---|---|---|
| 1 | `0xCA0E0` (85) | `0xCA0EF` (20) | `0xCA0F6` (3) |
| 2 | `0xCA0FB` (90) | `0xCA101` (15) | `0xCA108` (2) |
| 3 | `0xCA10D` (95) | `0xCA113` (10) | `0xCA11A` (1) |

Si no llega a los partidos de su tramo, prueba el siguiente. Las medias de los tramos tienen que ir de menor a mayor, y la edad de los jóvenes no puede pasar de la de los veteranos.

**Atributos secundarios** (opcional). En `0xCA11B` el juego hace `mov eax, [esp+0x10]` · `and eax, 0xFF` (9 bytes) para sumar la subida a los cuatro principales. Se cambia por un `jmp` (y cuatro `90`) a una cueva en `0x42AB80` que suma también la subida a los atributos de `+0xA5` a `+0xAA` de la ficha en memoria (Remate, Regate, Pase, Tiro, Entradas y Portero): los que valen menos de 25 no suben, y el tope es 99. Después repite las dos instrucciones y vuelve a `0xCA124`.

## Retirada y renacimiento

| Regla | Dónde | De fábrica |
|---|---|---|
| Edad de retirada | función en `0xD81D0`: `and al, NN` en `0xD81D7` y `add eax, P` con P en `0xD81DB` | porteros a los 35, jugadores de campo a los 33 |
| Renacimiento | `push N` · `call rand` · `add esp, 4` · `add al, B` en `0xD82DC`; B en `0xD82E8` | de 10 a 12 años más joven |
| Retirada forzosa | gancho en `0xCA180` | no se fuerza |

- **Edad de retirada.** La función hace `mov al, [ecx+0x1C]` · `neg al` · `sbb eax, eax` (0 si es portero, −1 si no), después `and al, NN` y `add eax, P`: el portero se retira a P años y el de campo a P − D, con NN = 256 − D. De fábrica P = 35 y D = 2. Con la misma edad para todos (D = 0), el `and al, NN` pasa a ser `xor eax, eax` (`31 C0`). Los porteros no pueden retirarse antes que los de campo, ni más de 20 años después.
- **Renacimiento.** Al retirarse, el jugador reaparece como uno nuevo, con el año de nacimiento adelantado rand(N) + B años. Entre el mínimo y el máximo no puede haber más de 20 años.
- **Retirada forzosa.** Los equipos de la máquina no renuevan ni sueltan a nadie: un veterano se queda con 0 años de contrato para siempre, y solo se retiran los libres. El gancho cambia `xor eax, eax` · `mov al, [esi+0x81]` (8 bytes) por `jmp cueva` y tres `90`. La cueva (de 58 a 73 bytes según las opciones, en `0x42AD50`) comprueba que una opción global del juego esté a cero (el byte de `0x492069`), que el equipo no sea humano (salvo que se pida también para los humanos) y, si se elige así, que le quede un año de contrato o menos; si la edad llega a la de retirada, lo retira. Después rehace las instrucciones tapadas y vuelve a `0xCA188`.

**Riesgos:** el modo «cuando acaba su contrato» no está probado en el juego.

## Calendario

### Pretemporada

Los **5 amistosos** tienen su día escrito como inmediato (`mov byte [esp+2], día`) en una rutina de 0x81 bytes en `0x146B60`. El mes (agosto, `mov cl, 8` en `0x146B62`) y el año (`mov eax, año` en `0x146B64`) no se tocan.

| Amistoso | 1.º | 2.º | 3.º | 4.º | 5.º |
|---|---|---|---|---|---|
| Byte del día | `0x146B6C` | `0x146B84` | `0x146B96` | `0x146BB4` | `0x146BC6` |
| De fábrica | 14 | 17 | 21 | 24 | 29 |

Los cinco tienen que ir en orden creciente. Si alguno cae el día de la primera jornada de liga o después, se cruzan.

### Las 42 jornadas de Segunda

Una rutina de 0x3F0 bytes en `0x18A5D0` rellena la tabla de 42 fechas de jornada de Segunda, en memoria en `0x8C55D0` (4 bytes por jornada: el año en los dos bajos, el día en el tercero y el mes en el cuarto). Lleva el año base en `0x18A5D4` y el siguiente en `0x18A7A6`.

**El fallo de fábrica:** Segunda llega a la última jornada de Primera (el 21 de mayo) en su jornada 40, y el juego cierra la temporada y decide ascensos y descensos **sin contar las jornadas 41 y 42**.

**Cómo se arregla:** se quitan esas dos fechas y se meten dos más antes (de fábrica se proponen el 22 de diciembre y el 12 de mayo), para que las 42 acaben el mismo día que Primera. La rutina se reescribe entera: por cada jornada, `lea edx, [reg + día y mes]` · `mov [tabla + 4·i], edx`, con `eax` = año base para agosto-diciembre y `esi` = año siguiente para enero-junio, y el resto relleno con `CC`. Los dos años quedan **en las mismas posiciones** que en la rutina original, así que el cambio de año los sigue encontrando. Volver al original restaura la rutina de fábrica con los años que tenga.

## EuroPromanager

Seis grupos de cambios, cada uno una lista de piezas con sus bytes de fábrica y sus bytes nuevos. Un grupo está puesto si todas sus piezas tienen los bytes nuevos y quitado si todas tienen los de fábrica; si alguna pieza no tiene ni unos ni otros, el grupo no se toca.

| Grupo | Piezas | Qué hace |
|---|---|---|
| Euromanager con normas de Promanager | `0x98C5` (6 bytes) y `0x7347A` (29) | El arranque y el botón del modo ponen la bandera de Promanager (en memoria, `0x8BDBF0`) también en el Euromanager: en vez de elegir equipo se reciben ofertas, y las partidas guardadas se siguen cargando |
| Ofertas de arranque de las 5 ligas | ganchos en `0x9BBC8`, `0x9BCEF` y `0x9BC9B`; rutinas nuevas en `0x42AE80`, `0x42AEE0` y `0x42AF00` | En las 10 primeras ofertas solo entran equipos de las cinco divisiones más bajas (Third Division, 2ªB, Serie C1, División 2 y Bundesliga 2), como mucho 2 de cada una; después, la progresión de siempre |
| Calendario inglés | `0x1129D4`, `0x1127C3` y `0x112980`; rutina nueva en `0x42AE00` | Las divisiones inglesas dejaban de avanzar de «Semana 1»: se compara con 0 y no con el contador global, no se reutiliza la lista de semanas guardada y la rutina nueva avanza la lista tantas veces como semanas lleva la competición. Así llegan las ofertas de TV y se puede consultar el pichichi |
| Fecha de la Bundesliga 2 | gancho en `0x1EA5AF`; rutina nueva en `0x42AE40` | Un partido de la jornada 2 trae la fecha corrupta y deja parada la clasificación: en la rutina que juega los partidos, una fecha imposible (más de 3.000) se cambia por la de la jornada |
| Orden de la base de datos | `0x112028`, `0x149809`, `0x16F03F`, `0x1E888F` y `0x1FAB7F` | Cinco saltos `0F 8D DE 00 00 00` pasan a `E9 DF 00 00 00 90`: los equipos de las ligas extranjeras se quedan en el orden de la base en vez de ordenarse por el alfabeto |
| Fichajes ingleses | entrada 31 de la Premier y las tres divisiones (`0x449FAC`, `0x448E6C`, `0x44A454` y `0x44AA14`) | De fábrica apunta a la función sin límite (`0x1A5DA0`); quitado, a la de 3 (`0x158480`) |

**Riesgos:** el grupo de los fichajes ingleses **no se ofrece**, porque toca las mismas entradas que el ajuste de extracomunitarios y los dos a la vez se pisaban. Las rutinas nuevas ocupan de `0x42AE00` a `0x42AF76`.

## Corrección del sorteo de selecciones

La rutina del sorteo de selecciones (empieza en `0x19C480`) saca un rival al azar y lo descarta si coincide con el anterior o el siguiente ya sorteados (`mov word [esi], 0` en `0x19C555` y `0x19C566`), y repite mientras el hueco siga a cero. La tabla de 58 selecciones **trae a Inglaterra dos veces**, así que puede ocurrir que el último hueco no se llene nunca: bucle infinito y juego colgado.

**Cómo se corrige:** los tres puntos (`0x19C53F`, `3B 4C 24 1C 7F A1`, y los dos `66 C7 06 00`) saltan a una cueva de 104 bytes en `0x42ACE0` que cuenta los rechazos seguidos (en memoria, en `0x8BF6C0`) y, pasados 5.000, deja repetir un rival ya sorteado, nunca el mismo equipo contra sí mismo. El contador vuelve a cero en cada hueco nuevo. Los sorteos que terminaban ya salen idénticos.

## Serie A con 20 equipos

**De fábrica:** 18 equipos, tabla en `0x49E294`.

Es un cambio de **estructura**: cambia cuántas plazas tiene la Serie A, así que se pone antes de escribir las divisiones. Son 42 tramos del código y de los datos (`refdata/pcf7_seriea20.json` los lista con sus bytes de antes y de después):

- **La rutina vieja que rellenaba el calendario de la Serie A se anula** con un `ret` en `0x1559B0`, y su espacio pasa a guardar datos: la lista de 20 equipos en `0x155A00` (40 bytes), las 19 fechas de la segunda vuelta en `0x155A40` (4 bytes cada una: año, día y mes) y el calendario de la primera vuelta en `0x155AA0` (190 partidos de 8 bytes: local, visitante y fecha).
- **La inicialización de la Serie A** apunta a esos datos en vez de a la tabla vieja y a las tablas de memoria de antes, y cambia 18 por 20 (`0x157AF1`).
- **Las ventanas** se redimensionan: la clasificación pasa a 20 filas, la tabla crece de 311 a 343 píxeles de alto, los resultados pasan a 10 partidos por jornada (dos cuevas pequeñas en `0x156200` y `0x156240`) y las cuatro marcas de «DESCIENDE» bajan a las filas 16 a 19.
- **En el modo Manager**, la lista genérica de la Serie A (18 instrucciones `66 C7 44 xx FE` con el código del equipo, la primera en `0x1AC87D`) recibe los dos equipos de más por una cueva de 75 bytes en `0x156100`, a la que salta `0x1ACA33`.

**Cómo se escriben los equipos:** la lista de 20, el calendario de la primera vuelta (las parejas salen de un orden fijo sobre las 20 plazas, y las fechas, del año del mod: agosto-diciembre el de comienzo y enero-junio el siguiente), los tres códigos de la cueva del modo Manager y la lista genérica. La tabla vieja de 18 se mantiene con los 18 primeros, porque la siguen leyendo otras partes del juego, como las copas.

**Riesgos:** las partidas guardadas con otra Serie A dejan de servir. Hacen falta dos equipos que no jueguen ninguna liga, y pasan a ser italianos. A diferencia del parche original, que comparaba la rutina vieja byte a byte con la de su autor (y daba «incompatible» con cualquier otra Serie A, también con la de fábrica), aquí los bytes de equipo de esa rutina no cuentan al reconocerla.

## 1ª RFEF: la 2ª B con dos grupos

**De fábrica:** cuatro grupos de 20, en `0x49F254` y cada 40 bytes, con liguilla de ascenso.

También es un cambio de estructura, y más grande: 77 tramos (`refdata/pcf7_rfef.json`). Lo que cambia:

- **Todas las rutinas que recorren los grupos** paran en el II: unos cuarenta límites de bucle de un byte, en la construcción, la búsqueda de equipos, la generación del calendario, el procesado de resultados, el guardado y la carga. El método que devolvía cuatro grupos devuelve dos (`0x1A5DC1`), y el total de equipos es por grupo × 2.
- **El final de liga** (`0x197DAA`, 342 bytes) sustituye el sorteo de la liguilla: **ascienden directos los dos primeros de cada grupo**.
- **La reserva para los filiales que bajan.** De fábrica son cinco equipos fijos (ver abajo); con la 1ª RFEF es una tabla de **64 plazas** en `0x197F00`, y el objeto de la 2ª B crece de `0xC80` a `0xD00` bytes para guardarla (`0x1A0C5E`). La elección al azar pasa a ser sobre 64, el expulsado ocupa el hueco del que entra y un filial que vuelve va al grupo I o II según su zona.
- **Los rótulos**: los nombres de grupo «2ªB I/II» pasan a «1ªRFEF I/II» (`0x49F244`), y las marcas de ascenso de la clasificación dicen «ASCIENDE», con el color de las de Segunda.

**La reserva** se rellena al generar el mod con los clubes españoles que no juegan en Primera, en Segunda ni en los dos grupos, por código y hasta 64, sin equipos especiales.

**Riesgos:** las partidas guardadas dejan de servir. Los equipos de los grupos III y IV se quedan sin liga, pero pueden jugar la Copa del Rey y entrar por un filial que baje.

### La pantalla de elegir equipo del Euromanager

Con la 1ª RFEF, esa pantalla se descolocaba. Reparte sus botones en **huecos fijos**: una tabla de rectángulos (en memoria, `0x8BF390`, 16 bytes cada uno) y otra de rótulos en `0x49915C`, con 2 huecos de Alemania, 4 de Italia, 6 de España («Primera», «Segunda», «2B I»…«2B IV»), 4 de Inglaterra y 2 de Francia. La rutina, en `0x973C0`, pregunta a cada liga cuántos grupos tiene y gasta un hueco por grupo (`add ebp, eax`, en `0x97456`). Con dos grupos, España gasta 4 en vez de 6: los botones ingleses empezaban dos huecos antes («Third» enseñaba la División 2 francesa) y Francia se quedaba sin botones.

**El arreglo**, propio de Houdini:

- **Los huecos:** `0x97456` salta a una cueva en `0x42AF80` que, si el país es España y la liga tiene dos grupos —solo puede ser la 1ª RFEF—, avanza 4 huecos. Los botones III y IV quedan vacíos. En la misma cueva, a partir de `+0x28`, van los rótulos «1ªRFEF I» y «1ªRFEF II», y las entradas 8 y 9 de la tabla de rótulos apuntan a ellos.
- **Los botones anchos** (desde la 1.26.1226.1736): los huecos 8 y 9, que de fábrica son la mitad izquierda y la derecha de la tercera fila, pasan a ser dos filas enteras, como Primera y Segunda. La rutina que rellena los rectángulos con inmediatos (en `0x96FD0`) cambia tres de ellos (`0x970D6`: de `0x101` a `0x12E`; `0x970FC`: de `0xFD` a `0xD1`; `0x9710B`: de `0x12D` a `0x12E`), y su `mov [0x8BF424], edx` de `0x9714A` pasa a llamar a 21 bytes propios en `0x42ADC0` que bajan el hueco 9 a la cuarta fila. La pantalla elige sola el fondo ancho cuando el botón mide 93 píxeles o más.

Si el ejecutable ya tenía el arreglo de los huecos sin los botones anchos, se completa.

## Lo que acompaña siempre al ejecutable

Estos cambios no son ajustes que se elijan: Houdini los hace al generar el MANAGER.EXE del mod.

### La reserva de la 2ª B de cuatro grupos

Cuando un club baja de Segunda y su filial juega en 2ª B, el juego echa al filial y mete en su lugar a uno de **cinco equipos de reserva**, que el constructor de la 2ª B escribe con inmediatos (`66 C7 86` · desplazamiento `0xC6C` a `0xC74` · código). Los códigos están en `0x1944E8`, `0x1944F1`, `0x1944FA`, `0x194503` y `0x19450C`, y de fábrica son 33, 45, 59, 153 y 159: los cinco clubes españoles sin liga.

**El fallo:** la rutina de cambio de temporada no comprueba que el elegido no juegue ya. Si en un mod esos códigos son clubes de Primera, Segunda o 2ª B, el club queda en dos plazas a la vez; cuando sube, se vacían las dos y solo se rellena una, el grupo se queda con un hueco (código 0) y la partida se cierra al empezar la temporada siguiente.

**El arreglo** (desde la 1.26.1218.1210): al generar el mod, la reserva solo lleva clubes españoles sin competición y que no sean filiales. Los que ya valen se quedan en su sitio; los demás se cambian por los libres que queden, por código, y si no hay bastantes, la plaza se queda a cero, que el juego trata como vacía. Las partidas ya empezadas llevan la reserva vieja dentro.

### Las listas del modo Manager

En una partida de Manager, las ligas de Inglaterra, Italia, Alemania y Francia no salen de las tablas de división: el juego carga sus equipos con instrucciones `66 C7 44 xx FE` · código, una por plaza y en el mismo orden que la tabla. Cada tabla se copia, ya escrita, a su lista:

| Liga | Tabla | Primer inmediato |
|---|---|---|
| Premier · First · Second · Third | `0x49D994` · `0x49D6A0` · `0x49DA6C` · `0x49DBC4` | `0x1AD8DD` · `0x1ADB6F` · `0x1ADE5F` · `0x1AE10F` |
| Serie A · Serie B · C1-A · C1-B | `0x49E294` · `0x49E3E8` · `0x49E490` · `0x49E4B4` | `0x1AC87D` · `0x1ACD0D` · `0x1AD270` · `0x1AD450` |
| Bundesliga 1 · 2 | `0x4A0370` · `0x4A03F4` | `0x1AED3D` · `0x1AEF6D` |
| Ligue 1 · 2 | `0x4A0108` · `0x4A01A8` | `0x1AE62D` · `0x1AE84D` |

Los demás inmediatos de cada lista se encuentran recorriendo el código: el siguiente `66 C7 44 xx FE` a menos de 40 bytes del anterior. Si la forma no cuadra, esa lista no se toca.

### Los calendarios de las ligas extranjeras

Los calendarios de esas doce divisiones están compilados: doce funciones, una por división, que escriben cada partido con `mov word [esp+d], código` y `mov r32, código`. `refdata/pcf7_calendario.json` guarda, para cada división, la lista de posiciones del código de cada plaza: entre 248 y 1.010 por división. Al cambiar el equipo de una plaza se cambia en todas sus posiciones del calendario, pero **solo donde hoy está el código del equipo que sale**; si no, esa posición no se toca y, en el peor caso, el calendario se queda como estaba.

### Arreglos de fallos del juego

Tres cierres del juego que destapan los mods ampliados. Solo se aplican si en su sitio están exactamente los bytes de fábrica.

| Dónde | Qué arregla |
|---|---|
| `0xD7673` (20 bytes) | Tras cada partido, el juego recorre las plantillas y, si un jugador figura como de **otro equipo**, busca ese equipo y lo usa sin comprobar que exista. Con un jugador de equipo 0 la búsqueda falla y el juego se cierra en el «Análisis en proceso». Ahora el de equipo 0 cuenta como de la plantilla en la que está |
| `0xD79BC` (9 bytes), cueva en `0x42A900` (22) | El mismo recorrido, con un equipo que **no existe** (borrado o con otro código con la partida empezada): si la búsqueda falla, pasa al jugador siguiente |
| `0xAFCE7` (11 bytes), cueva en `0x42A920` (24) | Al acabar un partido, el juego mira qué jugadores se pueden convocar y busca el club de cada uno; si no existe, el jugador no es convocable |

Los dos últimos amplían el VirtualSize de `.text` (de `0x4298F2` a `0x429916` y `0x429938`). Van **antes** que los ajustes, para que ninguna cueva les quite el sitio.

## Créditos

La mayoría de estos ajustes se portaron de un editor de PCF 7 compartido por la comunidad: de su versión 7.6, el año de comienzo, los comunitarios, los extracomunitarios, la plantilla, los cambios, la economía, las gradas, el personal técnico, el mercado, el progreso, la retirada, el calendario, el EuroPromanager y la corrección del sorteo; de la 7.9, la Serie A con 20 y la 1ª RFEF; de la 7.9.5, la idea de los botones anchos del Euromanager y la del precio en pantalla apagado por defecto. En cada caso se comprobó que el resultado es **idéntico byte a byte** al de ese editor. Son propios de Houdini el arreglo de la pantalla del Euromanager con la 1ª RFEF, la reserva de la 2ª B de cuatro grupos, los arreglos de fallos del juego, la corrección del día de la semana (con el mismo criterio que un editor de PCF 2001), que la Serie A con 20 se reconozca con cualquier composición y que el lector de comunitarios se pueda quitar, cosa que el original no hacía.
