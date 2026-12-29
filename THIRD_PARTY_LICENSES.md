# Licencias de terceros

Houdini incorpora o se basa en trabajo de terceros publicado con licencias que piden conservar su aviso. Aquí va
cada aviso tal cual.

Las dos licencias son compatibles con la AGPL-3.0 de este repositorio: la MIT permite reutilizar el código en
cualquier licencia conservando su aviso, y la GPL-3.0 se puede combinar con la AGPL-3.0 (sección 13 de las dos).

## Material incluido con permiso de su autor

Estos trabajos no tienen una licencia escrita. Lo que se ha portado de ellos va en este repositorio **incluido con
permiso de su autor**.

- **Editor de PCF 7 (v7.6 y v7.9)**, editor compartido por la comunidad, con permiso de su autor. Los ajustes del
  `MANAGER.EXE` de PCF 7 (`engine/houdini_engine/formats/pcf7_ajustes/`) están portados de su núcleo, con las mismas
  direcciones, comprobaciones y bytes. De la v7.9 salen la Serie A con 20 equipos y la 2.ª B con dos grupos (1.ª RFEF):
  `formats/pcf7_estructura.py`, `refdata/pcf7_seriea20.json` y `refdata/pcf7_rfef.json`. Las referencias de
  `engine/tests/data/pcf7_ajustes/` salen de ejecutar su código.
- **Editor de PCF 2001**, creado por **Pablinho** y continuado por **Stojakovic**, incluido con permiso de sus autores.
  Los ajustes del manager.exe de PCF 2001 (`formats/pcf2001_ajustes/`: año de comienzo con la corrección del día de
  la semana, cierres de gfxwin.dll, comunitarios y cupos de extracomunitarios por liga, salarios y cláusulas) están
  portados de su núcleo. De él salen también la lista de sitios del año (`pcf2001_ajustes/_anio_sitios.py`), la
  tabla del calendario de las ligas extranjeras (`refdata/pcf2001_calendario.json`) y las doce tácticas predefinidas
  de PCF 2000/2001 (`refdata/pcf2000_fdi_tactics.json`). Las referencias de `engine/tests/data/pcf2001_ajustes/`
  salen de ejecutar su código.
- **Escudero PCF** y **Fotero PCF**, de **Mourg5**, incluidos con permiso de su autor. La conversión de escudos y
  fotos de `engine/houdini_engine/codec/mou.py` reproduce su proceso con ImageMagick y su reasignación de paleta,
  portados línea a línea, y usa sus ficheros de paleta (`refdata/mou/*.bmp`).

## Editor PCBasket (PC Basket 6.5) — Mou

- Código: «Editor PCBasket» (C#, 2020), licencia GNU GPL v3.
- Uso en Houdini **con permiso del autor**: el soporte de PC Basket 6.5 (`engine/houdini_engine/formats/pcbasket65.py`
  y lo que se construya encima) parte de su descripción de los equipos y jugadores de EQ022022.PKF (cadenas
  cifradas, orden de los campos del jugador, demarcaciones y las 11 medias). Houdini lo reimplementa en Python y
  lo amplía para leer los DBC del CD tal cual (historia, textos y estadísticas).

## Editor de PC Basket 4.5 — bodickerdev

- Proyecto: https://github.com/bodickerdev/pcbasketeditor
- Uso en Houdini: el soporte de PC Basket 4.5 (`engine/houdini_engine/formats/pcbasket45.py` y lo que se construya
  encima) parte de su descripción de los formatos (BASKET96.DBC, BASKET96.DGF, CARAS.BIN, ESCUDOS.BIN y los nombres
  del marcador de MANAGER.DAT) y busca la paridad con sus funciones. El código de Houdini es propio; si se porta
  código suyo, se indica en el fichero correspondiente.
- Licencia:

```
MIT License

Copyright (c) 2026 bodickerdev

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
