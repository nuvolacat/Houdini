# Licencias de terceros

Houdini incorpora o se basa en trabajo de terceros publicado con licencias que piden conservar su aviso. Aquí va
cada aviso tal cual.

Las dos licencias son compatibles con la AGPL-3.0 de este repositorio: la MIT permite reutilizar el código en
cualquier licencia conservando su aviso, y la GPL-3.0 se puede combinar con la AGPL-3.0 (sección 13 de las dos).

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
