"""Escudo del SIMULADOR de PCF 4.0/4.5 — ficheros `ESCUDOS/EQ95NNNN.EMP`.

Es el escudo que se ve en el partido 2D (distinto del MINIESC de la ficha). Formato
(ingeniería inversa confirmada con FUTBOL_RELOAD, del creador de la comunidad):

    offset 0..23    : cabecera de 24 bytes (0x18) — se PRESERVA tal cual del original
    offset 24..    : PIXELS bytes = imagen W×H, índices de una paleta propia de 256
                      colores (`refdata/pcf4_palette_sim.json`), escritos en **4 pasadas
                      entrelazadas por columna**: pasada p recorre las columnas p, p+4, p+8…
    offset ..final : 4 bytes de cola — se PRESERVAN tal cual

Dos VARIANTES (se detectan por tamaño de fichero, como en FUTBOL_RELOAD):
  - ESPAÑOLA (PCF 4.0/4.5): 52×65 → 3380 px, total 3408 B (size ≥ 1500).
  - ITALIANA (PC Calcio 4.5): 32×45 → 1440 px, total 1468 B (size < 1500).

Para editar hace falta el `.EMP` original como base (cabecera+cola); solo se sustituye la
región de píxeles. El juego los lee sueltos de `ESCUDOS/`.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from PIL import Image

# variante ESPAÑOLA (por defecto). Las dims REALES se deciden por tamaño con _dims().
WIDTH = 52
HEIGHT = 65
HEADER = 24
PIXELS = WIDTH * HEIGHT              # 3380
TAIL = 4
TOTAL = HEADER + PIXELS + TAIL       # 3408

# (ancho, alto) por variante. El italiano (PC Calcio) es 32×45.
_DIMS_ES = (52, 65)
_DIMS_IT = (32, 45)

_PAL_PATH = Path(__file__).resolve().parent.parent / "refdata" / "pcf4_palette_sim.json"


@lru_cache(maxsize=1)
def palette() -> list[tuple[int, int, int]]:
    """256 colores (r,g,b) del simulador de PCF4."""
    raw = json.loads(_PAL_PATH.read_bytes())
    return [tuple(c) for c in raw]


def _dims(data: bytes) -> tuple[int, int]:
    """(ancho, alto) de un `.EMP` según su tamaño: <1500 = italiano 32×45, si no español 52×65."""
    return _DIMS_IT if len(data) < 1500 else _DIMS_ES


@lru_cache(maxsize=4)
def _interleave_positions(w: int, h: int) -> tuple[tuple[int, int], ...]:
    """Orden (fila, columna) en que se serializan los w×h píxeles (4 pasadas por columna)."""
    order: list[tuple[int, int]] = []
    for p in range(4):
        for row in range(h):
            for col in range(p, w, 4):
                order.append((row, col))
    return tuple(order)


_ORDER = _interleave_positions(WIDTH, HEIGHT)


def decode(data: bytes) -> Image.Image:
    """`.EMP` → imagen RGB (52×65 español o 32×45 italiano, según tamaño)."""
    w, h = _dims(data)
    pixels = w * h
    if len(data) < HEADER + pixels:
        raise ValueError(f"EMP demasiado corto: {len(data)}")
    pix = data[HEADER:HEADER + pixels]
    pal = palette()
    img = Image.new("RGB", (w, h))
    px = img.load()
    for i, (row, col) in enumerate(_interleave_positions(w, h)):
        px[col, row] = pal[pix[i]]
    return img


def _nearest(pal: list[tuple[int, int, int]], rgb: tuple[int, int, int]) -> int:
    r, g, b = rgb
    best, bi = 1 << 30, 0
    for i, (pr, pg, pb) in enumerate(pal):
        d = (pr - r) ** 2 + (pg - g) ** 2 + (pb - b) ** 2
        if d < best:
            best, bi = d, i
            if d == 0:
                break
    return bi


# COLOCACIÓN como la de Dinamic (medido en los 234 `ESCUDOS/EQ95NNNN.EMP` de PCF 4.0, 27-dic-2026):
#   · el escudo NO llena el 52×65: ancho mediana 43 (p90 45), alto mediana 48 y 55 en los alargados;
#   · lleva SOMBRA verde oscuro (0,65,0) desplazada (+3, +2) en 209 de 234 (el índice 143 de la paleta);
#   · el conjunto escudo+sombra va centrado en horizontal (márgenes 3|3 los más comunes) y en vertical
#     centrado o 1-2 px más arriba (arriba − abajo = −2 en 51, −1 en 29, 0 en 21).
# Antes se ESTIRABA el PNG entero al 52×65: con el aire del lienzo el Atlético ocupaba 38×47
# y uno ancho (Leverkusen) salía deformado. Ahora: fuera el aire (`image.recorta_aire`), encajado sin
# deformar en 44×56 y con su sombra (foro, 27-dic-2026). El italiano (32×45, sin muestras en el
# repo) va a escala: caja 27×39 y sombra (+2, +1).
_CAJA = {(52, 65): ((44, 56), (3, 2)), (32, 45): ((27, 39), (2, 1))}
SOMBRA_RGB = (0, 65, 0)


def coloca_escudo(src: Image.Image, w: int, h: int) -> tuple[Image.Image, Image.Image, tuple[int, int]]:
    """(escudo encajado, máscara de su sombra, posición del escudo) en un lienzo w×h, como Dinamic."""

    from ..codec.image import prepara_escudo
    (bw, bh), (dx, dy) = _CAJA.get((w, h), ((round(w * 44 / 52), round(h * 56 / 65)), (3, 2)))
    esc = prepara_escudo(src, (bw, bh))          # sin aire, sin contorno oscuro y sin halo
    tw, th = esc.width + dx, esc.height + dy
    pos = ((w - tw) // 2, max(0, (h - th) // 2 - 1))
    forma = esc.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    sombra = Image.new("L", (w, h), 0)
    sombra.paste(forma, (pos[0] + dx, pos[1] + dy))
    return esc, sombra, pos


def encode(original_emp: bytes, source_png: bytes,
           bg_index: int = 0, estira: bool = False) -> bytes:
    """Genera un `.EMP` nuevo: conserva cabecera y cola del `original_emp` y sustituye la región de
    píxeles por `source_png` llevado a la paleta del simulador y colocado como los de Dinamic
    (`coloca_escudo`: sin aire, sin deformar, centrado y con sombra). Los píxeles transparentes van a
    `bg_index` (0 = negro/fondo). `estira=True`: lo de antes (el PNG entero estirado al lienzo)."""
    w, h = _dims(original_emp)
    pixels = w * h
    if len(original_emp) < HEADER + pixels:
        raise ValueError("EMP original inválido (base para cabecera/cola)")
    header = original_emp[:HEADER]
    tail = original_emp[HEADER + pixels:]            # normalmente 4 bytes
    pal = palette()

    src = Image.open(__import__("io").BytesIO(source_png)).convert("RGBA")
    sombra = None
    if estira:
        src = src.resize((w, h), Image.LANCZOS)
    else:
        esc, sombra, pos = coloca_escudo(src, w, h)
        src = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        src.paste(esc, pos)
    sp = src.load()
    sm = sombra.load() if sombra is not None else None
    i_sombra = _nearest(pal, SOMBRA_RGB)

    idx = [[bg_index] * w for _ in range(h)]
    for row in range(h):
        for col in range(w):
            r, g, b, a = sp[col, row]
            if a >= 128:
                idx[row][col] = _nearest(pal, (r, g, b))
            elif sm is not None and sm[col, row]:
                idx[row][col] = i_sombra

    out = bytearray(header)
    out += bytes(idx[row][col] for (row, col) in _interleave_positions(w, h))
    out += tail
    return bytes(out)


def reencode_indices(original_emp: bytes) -> bytes:
    """Round-trip de control: reescribe el `.EMP` con SUS MISMOS índices (debe ser idéntico)."""
    w, h = _dims(original_emp)
    pixels = w * h
    header = original_emp[:HEADER]
    pix = original_emp[HEADER:HEADER + pixels]
    tail = original_emp[HEADER + pixels:]
    return bytes(header) + bytes(pix) + bytes(tail)
