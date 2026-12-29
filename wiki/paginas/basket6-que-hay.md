# PC Basket 6.0 y 6.5: qué hay dentro

El mapa de la carpeta `DBDAT`. Las dos ediciones comparten formato, y es de la familia de PCF 5.0 y 6.0: contenedores PKF, un DBC por equipo y las imágenes como BMP de 8 bits. Lo que cambia entre una y otra es el contenido, y está al final de esta página.

> Documentación hecha por la comunidad con fines de interoperabilidad y modding. Trabaja siempre sobre tu propia copia del juego. PC Basket es una marca de sus titulares; este proyecto no está afiliado a ellos.

**Créditos.** La estructura de los equipos y jugadores de PC Basket 6.5 parte del Editor PCBasket de **Mou** (licencia GPL v3, usado con permiso del autor). Lo de esta página está comprobado contra los ficheros de los dos CD.

## Cuál es cuál

- **PC Basket 6.0** es el CD de 1997. También lo trae, como «PC Basket 6», el CD de PC Basket 4.5 de La Colección de Videojuegos para PC.
- **PC Basket 6.5** es el de 1998: el de La Colección de Videojuegos '99 o el de PC Basket 6. **Su CD pone «PC Basket 6.0»**, así que el nombre no sirve para distinguirlos.

Se distinguen por el contenido de `EQ022022.PKF` (163 equipos el 6.0, 177 el 6.5) y por el tamaño del ejecutable `MANAGER.EXE`: 2.581.504 bytes en el 6.5, y 2.619.392 o 2.522.624 en el 6.0. El juego se arranca con `PCB6.EXE`.

## Los datos: la carpeta `DBDAT`

| Fichero | Qué guarda |
|---|---|
| `EQ022022.PKF` | **El corazón.** Un DBC por equipo (`EQBAnnnn.DBC`) con el club, sus entrenadores y sus jugadores, con sus medias |
| `PAISES.22` | La lista de países: los códigos que usan equipos y jugadores |
| `BIGFOTO.PKF` | Fotos de jugador y de entrenador para la ficha, 124×182 |
| `MEDFOTO.PKF` | Las mismas, 60×88, con un marco blanco de 2 píxeles |
| `MINIFOTO.PKF` | La cara (cabeza y hombros), 36×40 |
| `NANOFOTO.PKF` | La cara con marco, 24×26 |
| `3DESC.PKF` | El escudo grande, 120×120, fondo blanco, con su máscara |
| `MINIESC.PKF` | El escudo de las listas de equipos, 54×70, fondo negro, con su máscara |
| `NANOESC.PKF` | Escudo de 30×30 (36×36 en algunos) |
| `RIDIESC.PKF` | Escudo de 18×18 (16×20 en algunos), el que sale junto al nombre de cada jugador |

Igual que en PCF 5.0 y 6.0, **`RIDIESC` no es una camisetita**: aquí es un escudo diminuto.

## Por dónde empezar

- **Nombres, pabellón, aforo, presidente, entrenadores, plantillas y medias** → `EQ022022.PKF`.
- **Fotos de jugador o entrenador** → los cuatro PKF de fotos a la vez: la misma foto va en las cuatro medidas.
- **Escudos** → los cuatro PKF de escudos a la vez, y en `3DESC` y `MINIESC` también su máscara.
- **Países** → `PAISES.22` solo se lee: equipos y jugadores llevan el código.

## Las cifras de fábrica

| | PC Basket 6.0 | PC Basket 6.5 |
|---|---|---|
| Equipos (DBC en `EQ022022.PKF`) | **163** | **177** |
| De ellos, con la ficha completa de la ACB | 18 | 21 |
| Jugadores | 1.867 | 1.986 |
| Jugadores con ficha completa | 216 | 237 |
| Tamaño de `EQ022022.PKF` | 1.632.501 | 1.601.938 |
| Códigos de país en `PAISES.22` | 52 | 55 |
| Fotos en `BIGFOTO.PKF` (jugadores + entrenadores) | 194 + 19 | 199 + 21 |
| Escudos en `3DESC.PKF` (escudos + máscaras) | 169 + 170 | 181 + 169 |
| Escudos en `NANOESC.PKF` y `RIDIESC.PKF` | 208 | 218 |

## Diferencias entre 6.0 y 6.5

- **El formato es el mismo**: las mismas estructuras de equipo y jugador, los mismos ficheros de imagen con las mismas medidas y la misma paleta.
- **El 6.5 trae 14 equipos más.** Los 163 números de equipo (`EQBAnnnn`) del 6.0 están todos en el 6.5, aunque el contenido de alguno cambia: hay plazas de la ACB que en el 6.5 ocupa otro club.
- **La ACB con ficha completa pasa de 18 a 21 equipos.** Equipos españoles con ficha corta: 4 en el 6.0 y 1 en el 6.5.
- **Entrenadores de la ACB**: en el 6.0 los 18 equipos traen dos; en el 6.5, 19 traen dos y 2 solo uno.
