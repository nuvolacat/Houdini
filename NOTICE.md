# Avisos y créditos

## Marcas

Los juegos del catálogo de Dinamic Multimedia (PCF, PC Basket, PC Calcio, PC Premier y PCF Selección
Española) y sus marcas pertenecen a sus respectivos titulares. Este proyecto no está afiliado a ellos ni
cuenta con su respaldo.

## Ficheros de los juegos

Este repositorio **no contiene ficheros de los juegos** (ejecutables, bases de datos, gráficos ni
sonido). El motor trabaja sobre la copia del juego que aporte cada usuario. Lo único que incluye son
tablas técnicas pequeñas en `engine/houdini_engine/refdata/` (paletas, las tácticas predefinidas
de PCF 7, 2000 y 2001, punteros de equipos y países, offsets del calendario), necesarias para la
interoperabilidad con esos ficheros. Las referencias de los tests (`engine/tests/data/`) guardan solo
offsets y bytes nuevos, nunca los del juego.

Los parches que el motor sabe aplicar al ejecutable del juego son código y offsets: tocan
**reglas de juego** (plazas de las divisiones, competiciones, límites de extranjeros, años de
nacimiento…) y arreglan fallos del ejecutable (el bloqueo del sorteo de PCF 7, jugar sin el CD).
No se distribuye ningún ejecutable, ni original ni modificado: se aplican sobre la copia de cada usuario.

## Material de terceros

Los avisos de licencia completos del material de PC Basket, y la lista del material incluido con permiso de su
autor, están en [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

- **FUTBOL_RELOAD** (pcnimdock), con licencia LGPL v3: las tablas de colores y el mapa de sprites
  de las camisetas del simulador de PCF 4 (`formats/pcf4_kits.py`), la tabla de países de PCF 4
  (`formats/pcf4.py`), las paletas de las minifotos de PCF 4 (`codec/pcf4_image.py`) y la tabla
  de caracteres de PCF 4 (`codec/pcf4_text.py`) parten de su trabajo.
- **PCx-Utils**, con licencia AGPL v3: algunos patrones de búsqueda en el ejecutable y el criterio
  para recorrer los bloques de datos se basan en su documentación y su código.
- **Editores y documentación de la comunidad**: offsets y estructuras documentados por los
  editores de carky12, MultiEditorPCC (1Simo1), EPCF7, el editor de 2001 de Jordi Gironés, el
  editor de PCF2001 y los hilos de la comunidad, KeksPatch, J-Competiciones y Manager5Oro. Todo
  se ha verificado contra los ficheros del juego.
- **Editor de PC Basket 4.5**, de **bodickerdev** (licencia MIT,
  [pcbasketeditor](https://github.com/bodickerdev/pcbasketeditor)): la descripción de los formatos de PC Basket 4.5
  (`BASKET96.DBC`, `BASKET96.DGF`, `CARAS.BIN`, `ESCUDOS.BIN` y los nombres del marcador de `MANAGER.DAT`) de la
  que parte la documentación de PC Basket 4.0 y 4.5.
- **Editor PCBasket**, de **Mou** (licencia GPL v3, usado con permiso del autor): la estructura de los equipos y
  jugadores de PC Basket 6.5 (`EQ022022.PKF`: cadenas cifradas, orden de los campos del jugador, demarcaciones y
  las 11 medias), de la que parte la documentación de PC Basket 6.0 y 6.5.
- **Ligas del Mundo**, el mod de PCF 2001 de **queque**: de su trabajo parte la idea de varias reglas del
  ejecutable de PCF 2001 documentadas en la wiki (plazas y premios europeos por país, fin de temporada antes de la
  Intertoto, dorsales del 1 al 99, cupo de extranjeros por liga y ligas nuevas). La documentación y el código son
  propios; no se incorpora nada del mod.
- **Editor de PCF 2001**, de **Pablinho**, continuado por **Stojakovic**, incluido con permiso de sus autores: el
  cambio del año de comienzo con la corrección del día de la semana, la corrección de cierres de `gfxwin.dll`, los
  comunitarios y cupos por liga y el multiplicador de salarios y cláusulas (`formats/pcf2001_ajustes/`), portados
  de su código; y de él salen también la tabla del calendario de las ligas extranjeras
  (`refdata/pcf2001_calendario.json`) y las tácticas predefinidas de PCF 2000/2001 (`refdata/pcf2000_fdi_tactics.json`).
- **Editor de PCF 7 (v7.6, v7.9 y v7.9.5)**, editor compartido por la comunidad, con permiso de su autor: los ajustes
  del `MANAGER.EXE` de PCF 7 (`formats/pcf7_ajustes/`) y, de la v7.9, la Serie A con 20 equipos y la 1ª RFEF
  (`formats/pcf7_estructura.py`, `refdata/pcf7_seriea20.json`, `refdata/pcf7_rfef.json`), portados de su código y
  comprobados byte a byte.
- **Escudero PCF** y **Fotero PCF**, de **Mourg5**, incluidos con permiso de su autor: la conversión de escudos y
  fotos de `codec/mou.py` (su proceso con ImageMagick y su reasignación de paleta, portados línea a línea) y sus
  ficheros de paleta (`refdata/mou/*.bmp`).
- **Esquemas de PC Calcio 7+** de **Simone (1Simo1)**, de la comunidad
  [PC Calcio 4 Ever](https://pccalcio4ever.forumcommunity.net/): los esquemas de los ficheros FDI 700,
  PKF y `main.dat` con los que se han contrastado campo a campo los formatos de PCF 7 (PC Calcio 7+ es
  el PCF 7 italiano, con el mismo formato).
- **Datos de referencia** (`refdata/`): la numeración de equipos (`community_pointers.json`) es la
  tabla «Punteros Equipos V.2020» de peu7510; países, equipos y tácticas proceden de la base de
  datos de un editor comunitario de PCF 5.0/6.0.

Si eres autor de alguno de estos trabajos y quieres que se cite de otra forma o que se retire
algo, abre un issue.

## Créditos

Casi todo lo que se sabe de estos formatos viene de la comunidad: **carky12**, **peu7510**,
**pcnimdock** (FUTBOL_RELOAD), **Simone (1Simo1)** (MultiEditorPCC y los esquemas de PC Calcio 7+), **Pablinho** (EPCF7 y el editor de
2001), **Stojakovic**, **josewolf22**, **Mourg5**, **Jordi Gironés**, **Marchi (LSSL)**, **lupus**,
**bodickerdev** y **Mou** (PC Basket), **queque** (Ligas del Mundo) y la gente de PC Calcio 4 Ever, TRONIC,
KeksPatch y PCx-Utils.
