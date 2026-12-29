# Escudos en todas las ediciones

Cada edición guarda el escudo de un club en varias imágenes de tamaño distinto, con su paleta y su forma de colocarlo dentro del lienzo. Aquí están las medidas de cada variante, dónde va cada una y las reglas que sigue Houdini al convertir una imagen cualquiera para que el escudo salga del mismo tamaño y con el mismo acabado que los de Dinamic.

## Las medidas, edición por edición

### PCF 5.0 y 6.0

Contenedores `PKF` en `DBDAT`, o BMP sueltos con el nombre `eq96NNNN.bmp` en la carpeta del mismo nombre (ver [escudos, fotos y banderas](v56-imagenes.html)).

| Variante | Carpeta | Medida | Medido en 5.0 Oro · 6.0 Oro |
|---|---|---|---|
| Diminuto | `NANOESC` | 24 × 32 | 526 de 528 · 677 de 681 |
| Pequeño | `MINIESC` | 48 × 64 | 526 de 528 · 678 de 681 |
| Grande | `BIGESC` | variable | 160 × 194 el más común (74 de 166 · 149 de 264), luego 164 × 219 y 164 × 174 |
| Camisetita de clasificación | `RIDIESC` | 17 × 20 | 644 de 644 · 794 de 794 |

**`RIDIESC` no es un escudo**: es la camiseta que sale junto al equipo en las tablas. Houdini no la pisa con el escudo en los equipos que ya la traen; solo los equipos añadidos, que no tienen ninguna, reciben una (la de su equipación del simulador o, si no la hay, el escudo).

El escudo grande nuevo se escribe a **164 × 174**, una de las medidas que el juego ya trae.

### PCF 7

| Variante | Dónde | Medida |
|---|---|---|
| Diminuto | `DBDAT\NANOESC\eq98NNNN.bmp` | 24 × 32 |
| Pequeño | `DBDAT\MINIESC\eq98NNNN.bmp` | 48 × 64 |
| Grande | dentro de `DBDAT\Bigesc.pkf`, entrada `EQ98NNNN.BMP` | variable |
| Camisetita de clasificación | `RIDIESC` | 17 × 20 |

El escudo grande **no va suelto**: Houdini reempaqueta `Bigesc.pkf` con las entradas cambiadas y deja las demás byte a byte. Los 121 grandes de fábrica miden de 94 × 220 a 169 × 206; el más repetido es **160 × 194** (70 de 121). Si el club ya tiene uno, se respeta su medida; si no, se usa 160 × 194.

### PCF 2000, 2001 y Selección Española Europa 2000

| Variante | Dónde | Medida | Medido en 2000 · 2001 |
|---|---|---|---|
| Diminuto | `DBDAT\NANOESC\eq98NNNN.bmp` | 24 × 32 | 1.033 de 1.052 · 1.333 de 1.452 (el resto, 24 × 29 casi todos) |
| Pequeño | `DBDAT\MINIESC\eq98NNNN.bmp` | 48 × 64 | 1.052 de 1.052 · 1.452 de 1.452 |
| Grande | `BIGESC.PAK` | variable | 127 · 120 entradas, de medidas muy dispares (160 × 194 la más repetida) |
| Camisetita de clasificación | `RIDIESC` | 17 × 20 | todas |

El prefijo de los BMP sueltos es **`eq98`**, no el de la temporada: es el nombre interno de las imágenes de los `.pak` y el que el juego busca. Houdini escribe el pequeño y el diminuto; el grande no lo toca. En 2001 los `RIDIESC` de los primeros clubes son camiseta y pantalón: la camiseta que se sube va ahí, a 17 × 20 y sin deformar.

Europa 2000 trae los mismos contenedores con las mismas medidas (52 escudos de 48 × 64 y de 24 × 32, 57 camisetitas de 17 × 20). En Mundial '98 y Eurocopa '96 Houdini no escribe escudos.

### PCF 4.0 y 4.5

Ficheros sueltos `.DFG` de 16 colores en planos de bits (ver [escudos, fotos y camisetas en 4.0 y 4.5](pcf4-imagenes.html)):

| Variante | Dónde | Medida | Paleta |
|---|---|---|---|
| Pequeño | `DBDAT\MINIESC\EQnnnnnn.DFG` | 48 × 64 | fija de escudos; fondo el **15, blanco** |
| Grande | `DBDAT\BIGESC\EQnnnnnn.DFG` | variable, en la cabecera | propia, 16 colores, fondo blanco |
| Del partido | `ESCUDOS\EQnnnnnn.EMP` | 52 × 65 (32 × 45 en PC Calcio) | la del simulador, 256 colores; el 0 es el fondo |

El grande nuevo se encaja sin deformar en una caja de **130 × 178** y se escribe con la medida que resulte, que va en su cabecera.

### PCF 3.0

Dentro del `.DGF` de la división, en el grupo de gráficos del club (ver [gráficos y sonido de 3.0](pcf3-graficos.html)), y el del partido en ficheros aparte:

| Variante | Dónde | Medida |
|---|---|---|
| Pequeño | `LIG94951.DGF`, `LIG94952.DGF` | 48 × 64 |
| Grande | ídem | el del hueco: de 105 × 173 a 139 × 152 |
| Del partido | `1.EMP` … `20.EMP` | 48 × 51 |

Cada imagen lleva **su propia paleta de 16 colores** y se reescribe con las mismas medidas que la que sustituye, para que ocupe los mismos bytes y no se mueva ningún puntero.

### PC Basket

**4.5.** Los escudos de los menús van en el `.DGF` con su máscara al lado (15 = se ve, 0 = transparente); la medida es la de la cabecera de cada imagen, y si la máscara es dos píxeles mayor, el escudo lleva un contorno de un píxel (el pequeño de las clasificaciones). El escudo del partido va en `ESCUDOS.BIN`, a **44 × 46**, con la paleta del partido y el color 0 transparente.

**6.0 y 6.5.** Contenedores `PKF` con BMP de 8 bits completos, entradas `EQBAnnnn.BMP`:

| Contenedor | Medida | Notas |
|---|---|---|
| `3DESC.PKF` | 120 × 120 | fondo blanco, con máscara `_ALPHA` |
| `MINIESC.PKF` | 54 × 70 | fondo negro, con máscara `_ALPHA` |
| `NANOESC.PKF` | 30 × 30 | 36 × 36 en algunos |
| `RIDIESC.PKF` | 18 × 18 | 16 × 20 en algunos |

La máscara `_ALPHA` es de grises (255 se ve, 0 no) y su borde difuminado es lo que da la sombra del escudo. Houdini deja un margen del 6 % del lado menor en los que llevan máscara y genera la máscara nueva a partir de la forma del escudo.

El trabajo de PC Basket 4.5 parte del editor de bodickerdev (licencia MIT), y el de PC Basket 6.5, del Editor PCBasket de Mou (GPL v3, usado con permiso del autor).

## La paleta y el color transparente

| Edición | Paleta del escudo | Transparente |
|---|---|---|
| 5.0 y 6.0 | la fija del juego ([paleta](v56-paleta.html)) | índice 0 |
| 7 | la principal de 7, que difiere de la de 5.0/6.0 en 19 colores | índice 0 |
| 2000 y 2001 | **la de cada BMP**: los `.pak` traen decenas distintas, de 145 a 256 colores | fondo negro en el índice 0 (que el juego lo trate como transparente, sin confirmar) |
| 4.x | fija de 16 (pequeño), propia de 16 (grande), la del simulador (partido) | fondo blanco; 0 en el del partido |
| 3.0 | propia de 16 por imagen | fondo blanco |

Dos reglas que salen de que el **0 sea transparente** en 5.0, 6.0 y 7 (y que Houdini aplica también en 2000 y 2001):

- **El negro del dibujo no puede ir al 0**, o el escudo sale agujereado. Dinamic lo pinta con el **índice 135, `(22,22,22)`**; en los originales las cuatro esquinas son 0 y el negro del dibujo es siempre el 135. Houdini hace lo mismo; en 2000 y 2001, con el color `(22,22,22)` de la paleta propia del BMP.
- En 5.0 y 6.0 se evitan los **índices 16, 73 y 129**, tres verdes que los escudos de Dinamic no usan (seis píxeles como mucho en todo 6.0 Oro). Si la conversión cae en ellos, salen puntitos verdes.

## La conversión, la misma del Escudero PCF

Houdini convierte los escudos y las minifotos igual que el **Escudero PCF y el Fotero PCF de Mourg5**, píxel a píxel: los mismos pasos con ImageMagick 7.1.1 Q16 sin HDRI (otra compilación no da los mismos bytes) y la misma reasignación a la paleta del juego. Para el escudo:

1. Se centra, todo lo casi negro (a un 15 % del negro) se pasa al negro visible, se aplana sobre negro y se reduce y encaja al lienzo.
2. Se pasa a 256 colores y se reasigna a la paleta del juego: cada color al mismo de la paleta si está, y si no al más cercano por suma de diferencias de canal.

Houdini se aparta del Escudero en cuatro cosas: el negro visible es `#161616` (el índice 135) y no `#101010`, que el tramado repartía con el 0; en 5.0 y 6.0 se reasigna a la paleta de 5.0/6.0, no a la de 7; en **2000 y 2001 no hay paso 2**, porque cada BMP lleva su paleta; y antes de todo se quitan el borde transparente, el halo y el contorno, como se explica abajo. Sin ImageMagick, Houdini usa una conversión propia con Pillow: también recorta el borde transparente y respeta el negro visible y la paleta, pero no da los mismos bytes ni quita el halo ni el contorno.

## Antes de encajar: fuera el borde transparente

Muchas imágenes traen el escudo en un lienzo más grande, con **un borde transparente alrededor**. Si se encaja el lienzo entero, ese aire también cuenta y el escudo sale más pequeño que los de Dinamic, que llenan su caja: un escudo de 102 × 130 dentro de un lienzo de 139 × 181 se quedaba en 35 × 45 en el `MINIESC` de 48 × 64 de PCF 4, y ocupa 48 × 61 una vez recortado.

La regla: **se recorta a la caja de lo opaco**, los píxeles con alfa de 128 o más. Sin canal alfa no se toca nada. Se aplica en todas las ediciones y en todos los tamaños.

## Colocación en el lienzo

Encajar es siempre **sin deformar**: se reduce hasta que quepa conservando la proporción. Lo que cambia de una edición a otra es dónde se coloca y qué margen se deja.

| Edición y variante | Colocación |
|---|---|
| 5.0 y 6.0, `MINIESC` | encajado en 45 × 61 y pegado **arriba a la izquierda**; quedan libres 3 píxeles a la derecha y abajo |
| 5.0 y 6.0, `NANOESC` | encajado en 22 × 30, arriba a la izquierda; quedan libres 2 píxeles |
| 5.0 y 6.0, `BIGESC` | centrado, sin margen |
| 7, 2000 y 2001 | centrado en el lienzo entero |
| 4.x, pequeño y grande | centrado, sobre fondo blanco |
| 4.x, del partido (52 × 65) | encajado en **44 × 56**, con sombra, centrado en horizontal y un píxel por encima del centro |
| 3.0, pequeño (48 × 64) | encajado con 2 píxeles de margen por lado, con sombra, centrado |
| 3.0, grande | centrado, sin margen: la imagen mide lo que el escudo |
| 3.0, del partido | arriba a la izquierda, sin margen |

### La sombra en 5.0 y 6.0

La regla que sigue Houdini es que el juego pinta la sombra del escudo pequeño **3 píxeles a la derecha y abajo**, y la del diminuto **2**, y que por eso Dinamic dejaba ese hueco libre. Así que encaja el escudo en el lienzo menos ese margen. Medido en los contenedores originales, contando desde el último píxel distinto de 0:

| Contenedor | Margen derecho | Margen inferior |
|---|---|---|
| `MINIESC` 5.0 Oro | 3 o más en 501 de 528 (2 en 26) | 3 o más en 524 de 528 |
| `MINIESC` 6.0 Oro | 3 o más en 592 de 681 (2 en 87) | 3 o más en 674 de 681 |
| `NANOESC` 5.0 Oro | 2 o más en 462 de 528 (1 en 66) | 2 o más en 513 de 528 |
| `NANOESC` 6.0 Oro | 2 o más en 547 de 681 (1 en 133) | 2 o más en 662 de 681 |

El margen izquierdo y el de arriba, en cambio, llegan a 0 en decenas de escudos. Es decir: **el hueco libre está a la derecha y abajo**, y no al revés. Lo que confirman las medidas es el hueco; que lo ocupe una sombra que pinta el ejecutable está sin confirmar en su código.

En PCF 7 los originales también dejan un margen fijo en el pequeño —1 píxel a la izquierda, 3 arriba, 2 a la derecha y 4 abajo en la gran mayoría—, pero Houdini no lo reproduce: allí centra.

### La sombra de 4.x y 3.0

En estas ediciones la sombra **está dibujada dentro de la imagen**, así que hay que pintarla al convertir:

| Escudo | Color | Desplazamiento | Medido en |
|---|---|---|---|
| 4.x, del partido | verde oscuro `(0,65,0)`, índice 143 de la paleta del simulador | +3, +2 | 209 de los 234 `.EMP` de 4.0 |
| 3.0, pequeño | gris claro `(207,207,207)` (203 en Segunda) | +1, +1 (+2, +2 en algunos) | `LIG94951.DGF` y `LIG94952.DGF` |

La sombra tiene la forma del escudo y se pinta detrás. En el escudo del partido de 4.x, el ancho de los originales es de 43 de mediana y el alto de 48, o 55 en los alargados; de ahí la caja de 44 × 56. Para el escudo italiano de 32 × 45 Houdini usa la misma proporción, caja de 27 × 39 y sombra a +2, +1, pero no hay originales medidos: **sin confirmar**.

El escudo grande de 3.0 tiene un gris oscuro a la derecha que no es una sombra regular, y no se imita. Las equipaciones de 3.0 se siguen estirando a su hueco: no son escudos.

## El halo oscuro al reducir

Un escudo con el borde suavizado tiene píxeles semitransparentes. Si se aplana sobre negro **antes** de reducirlo —lo que hace el Escudero—, ese negro se mezcla con el borde y el escudo sale rodeado de un punteado oscuro que los de Dinamic no tienen.

Se evita reduciendo **con el alfa premultiplicado**: el color de los píxeles transparentes no entra en la mezcla. Después el alfa se deja **binario** —128 o más, opaco; menos, transparente—, sin medios tonos, que con una paleta fija se verían como motas. La imagen llega ya a su tamaño final, y el resto de la conversión no la vuelve a escalar.

Esto se hace **siempre** que la imagen trae transparencia, en todas las ediciones (salvo en la conversión de reserva sin ImageMagick).

## El contorno dibujado: se quita entero o no se quita

Algunas imágenes traen **un anillo negro opaco** alrededor del escudo. Dinamic no lo pone, y por defecto Houdini lo quita. El criterio está pensado para no dejar nunca restos: **o se quita entero, o se deja entero**.

1. **¿Hay anillo?** Se miran los píxeles opacos que tocan el fondo de fuera. Si al menos el **60 %** son casi negros —**los tres canales por debajo de 70**—, hay anillo. Si no, no se toca nada. Por canal y no por luminosidad: un azul marino como `(3,24,112)` no es casi negro.
2. **El contorno es una región conectada.** Se inunda desde fuera, en 8 vecinos, todo lo casi negro que se alcanza pasando solo por casi negro. Un trazo negro del dibujo pegado al anillo (una cruz, unas puntas) entra entero en la región.
3. **Tope de grosor: el 3,5 % del lado menor** (2 píxeles como mínimo). Si la inundación llega más hondo, se ha metido en el diseño —letras, rayas, costuras— y el caso es **dudoso**.
4. **Sin restos.** Con la región se va el gris del suavizado que la toca (los tres canales por debajo de 120) y lo semitransparente de fuera. Si después más del 2 % del borde nuevo sigue siendo oscuro, o aparece alguna isla suelta (un grupo opaco de menos del 1 % que antes estaba unido al escudo), el caso también es dudoso.

**Dudoso = contorno entero.** Más vale un escudo con su contorno que uno con restos. Como referencia: un anillo de 4 píxeles en un escudo de 139 de lado menor (2,9 %) y uno de 3 en 117 (2,6 %) se quitan; un escudo cuya corona negra toca el anillo (la inundación entra 92 píxeles en 130) y otro de rayas negras que llegan al borde (16 en 114) se quedan como están.

Si la imagen es mucho mayor que el lienzo, antes de medir el contorno se reduce a cuatro veces su tamaño, para que los umbrales valgan a una escala parecida. Hay una opción para conservar el contorno; con ella marcada no se aplican los pasos de este apartado, pero sí el recorte del borde y la reducción sin halo.

Una versión anterior quitaba siempre 2 píxeles fijos y dejaba restos en las puntas de algunos escudos; se sustituyó por esta regla.

## Huecos por dentro

Algunas imágenes traen transparente también **dentro** del escudo: franjas o fondos blancos que se han quitado junto con el fondo de fuera. Al pasarlos al juego, esa zona cae en el índice 0 y el escudo sale agujereado. Los de Dinamic no tienen ningún hueco.

- **Antes de convertir**, toda zona transparente que no está conectada con el borde (4 vecinos) se pinta de **blanco**, crecida un píxel para cubrir el suavizado. Se hace dos veces, con el corte de alfa en 128 y en 64, para que las líneas semitransparentes también cierren huecos.
- **Después de convertir**, cualquier índice 0 que no toque el fondo de fuera es un resto de un píxel y pasa al negro visible.

## Cuándo hay que rehacerlos

En 7, 2000 y 2001 el escudo se guarda como imagen de origen y se convierte al exportar, así que una conversión nueva o el cambio de la opción del contorno se aplica sola. En 5.0, 6.0 y 4.x se guarda ya convertido, y en 3.0 y PC Basket se escribe directamente en los ficheros del juego: en esas ediciones hay que volver a subir el escudo.
