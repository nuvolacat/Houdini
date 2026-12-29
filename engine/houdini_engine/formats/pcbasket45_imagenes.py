"""PC Basket 4.5: convertir una imagen (PNG, JPG…) a los gráficos del juego.

Dónde sale cada imagen y con qué colores (comprobado con los ficheros de 1996; los colores fijos y la idea de usar
solo los de las caras originales vienen del editor MIT de bodickerdev, ver THIRD_PARTY_LICENSES.md):

- **Retrato** del partido (CARAS.BIN, 24×24, paleta del partido de CAMPO800.BIN): solo los jugadores de la ACB
  (equipo × 12 + puesto). Se usan los colores que llevan las caras de 1996 en al menos tres equipos (piel, pelo,
  grises), no los de las equipaciones, que cambian con cada partido. Fondo y «sin foto»: color 180.
- **Cara de la previa** (BASKET96.DGF, 24×24, 16 colores): la pantalla previa al partido. Lleva su paleta en la
  cabecera de la imagen (`CARA_PALETA`); en negro = el juego no enseña cara.
- **Foto** de la ficha (BASKET96.DGF, 124×182) y **escudos** de los menús (DGF, con su máscara): 16 colores de la
  paleta global del juego, menos el 1 y el 2, que cambian según la pantalla.
- **Escudo del partido** (ESCUDOS.BIN, 44×46, paleta del partido): el color 0 es transparente. Para los equipos
  que no son de la ACB, el escudo pequeño del marcador va también en CARAS.BIN (216 + equipo − 18).
"""
from __future__ import annotations

from dataclasses import dataclass

from . import pcbasket45 as PB

FONDO_RETRATO = 180          # negro de los retratos («sin foto» si todo el retrato es de este color)
HUECO_RETRATO = 105          # blanco: hueco sin jugador
COLORES_RETRATO = (
    2, 5, 6, 11, 13, 15, 16, 18, 21, 25, 26, 32, 33, 36, 39, 40, 43, 45, 46, 53, 58, 63,
    67, 68, 73, 74, 76, 79, 80, 81, 82, 83, 84, 106, 107, 108, 109, 110, 111, 112, 113,
    114, 115, 116, 117, 122, 127, 128, 130, 131, 132, 135, 137, 142, 143, 144, 145, 146,
    147, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 171, 172, 173,
    174, 175, 177, 178, 179, 180, 181, 183, 184, 185, 186, 187, 188, 189, 190, 191, 193,
    194, 201, 202, 203, 204, 205, 206, 208, 209, 215, 216, 217, 218, 219, 220, 221, 222,
    223, 224, 230, 231, 233, 234, 245, 249, 250, 251, 253, 254,
)
CARA_PALETA = [(0, 0, 0), (252, 208, 156), (212, 120, 96), (155, 43, 0), (255, 219, 27), (11, 39, 163),
               (23, 107, 19), (47, 211, 47), (231, 167, 0), (255, 0, 0), (39, 87, 255), (227, 107, 0),
               (99, 99, 99), (151, 151, 151), (203, 203, 203), (255, 255, 255)]
CARA_COLORES = (0, 1, 2, 3, 4, 8, 11, 12, 13, 14, 15)     # los que usan las caras de 1996
DGF_FIJOS = (0,) + tuple(range(3, 16))                     # paleta global sin el 1 y el 2


@dataclass
class Recorte:
    """Trozo de la imagen de origen (en sus píxeles) que se usa; None = la imagen entera."""
    x: int
    y: int
    ancho: int
    alto: int


def abre(datos: bytes, recorte: Recorte | None = None):
    """La imagen subida, recortada, en RGBA. Rechaza lo que no es imagen o es enorme."""
    import io

    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 40_000_000
    try:
        im = Image.open(io.BytesIO(datos))
        im.load()
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"no es una imagen que se pueda abrir ({e.__class__.__name__})") from None
    im = im.convert("RGBA")
    if recorte is not None:
        x0 = max(0, min(recorte.x, im.width - 1))
        y0 = max(0, min(recorte.y, im.height - 1))
        x1 = max(x0 + 1, min(recorte.x + recorte.ancho, im.width))
        y1 = max(y0 + 1, min(recorte.y + recorte.alto, im.height))
        im = im.crop((x0, y0, x1, y1))
    return im


def _sobre(im, fondo: tuple[int, int, int]):
    from PIL import Image
    base = Image.new("RGBA", im.size, fondo + (255,))
    base.alpha_composite(im)
    return base.convert("RGB")


def _cercano(rgb, colores: list[tuple[int, tuple[int, int, int]]], cache: dict) -> int:
    k = cache.get(rgb)
    if k is None:
        r, g, b = rgb
        # distancia ponderada: el ojo distingue más en el verde
        k = min(colores, key=lambda c: 3 * (c[1][0] - r) ** 2 + 4 * (c[1][1] - g) ** 2 + 2 * (c[1][2] - b) ** 2)[0]
        cache[rgb] = k
    return k


def reduce(im, ancho: int, alto: int, paleta: list, indices, fondo: int) -> bytes:
    """Imagen RGBA → `ancho`×`alto` píxeles con solo los `indices` de `paleta` (lo transparente, `fondo`)."""
    from PIL import Image
    rgb = _sobre(im, tuple(paleta[fondo])).resize((ancho, alto), Image.LANCZOS)
    cols = [(i, tuple(paleta[i])) for i in indices]
    cache: dict = {}
    return bytes(_cercano(p, cols, cache) for p in rgb.getdata())


def retrato(im, paleta_partido: list) -> bytes:
    """Retrato del partido (24×24) para CARAS.BIN."""
    return reduce(im, 24, 24, paleta_partido, COLORES_RETRATO, FONDO_RETRATO)


def cara_previa(im, brillo: float = 1.15, contraste: float = 1.15) -> bytes:
    """Cara de la pantalla previa (24×24, índices de `CARA_PALETA`). Lo muy oscuro, negro limpio: el tramado lo
    llenaba de puntos."""
    from PIL import Image, ImageEnhance
    rgb = _sobre(im, (0, 0, 0)).resize((24, 24), Image.LANCZOS)
    rgb = ImageEnhance.Contrast(ImageEnhance.Brightness(rgb).enhance(brillo)).enhance(contraste)
    pal = [CARA_PALETA[c] for c in CARA_COLORES]
    pimg = Image.new("P", (1, 1))
    pimg.putpalette([v for c in pal for v in c] + [0] * (768 - 3 * len(pal)))
    q = rgb.quantize(palette=pimg, dither=Image.Dither.FLOYDSTEINBERG)
    out = bytearray()
    for (r, g, b), v in zip(rgb.getdata(), q.getdata()):
        out.append(0 if 0.3 * r + 0.59 * g + 0.11 * b < 40 else CARA_COLORES[v])
    return bytes(out)


def cara_desde_retrato(px: bytes, paleta_partido: list) -> bytes:
    """La cara de la previa a partir de un retrato ya en el juego (para que las dos casen). Sin foto → negro."""
    from PIL import Image
    if all(c == FONDO_RETRATO for c in px) or all(c == HUECO_RETRATO for c in px):
        return bytes(24 * 24)
    im = Image.frombytes("P", (24, 24), bytes(px))
    im.putpalette([v for c in paleta_partido for v in c] + [0] * (768 - 3 * len(paleta_partido)))
    return cara_previa(im.convert("RGBA"), 1.3, 1.2)


def paleta_dgf(dgf: bytes, off: int) -> list[tuple[int, int, int]]:
    """Los 16 colores de la cabecera de una imagen del DGF."""
    p = dgf[off + 2: off + 50]
    return [tuple(p[i:i + 3]) for i in range(0, 48, 3)]


def pon_paleta_dgf(dgf: bytearray, off: int, paleta: list) -> None:
    dgf[off + 2: off + 50] = bytes(v for c in paleta for v in c)


def foto(im, dgf: bytes, off: int) -> bytes:
    """Foto de la ficha, del tamaño de la que hay, con la paleta global."""
    an, al, _pl = PB.dgf_cabecera(dgf, off)
    return reduce(im, an, al, paleta_dgf(dgf, off), DGF_FIJOS, 0)


def escudo_y_mascara(im, dgf: bytes, off: int, off_mascara: int | None, borde: bool = False) -> tuple[bytes, bytes | None]:
    """Escudo de los menús (centrado, sin deformar) y su máscara (15 = se ve, 0 = transparente). Si la máscara es
    2 píxeles mayor, lleva un contorno de 1 píxel (el escudo pequeño de las clasificaciones).
    Antes de encajarlo se quitan el aire y el contorno oscuro, y se escala sin halo (`image.prepara_escudo`). Con un lienzo
    de 139×181 con aire el escudo encogía (27-dic-2026)."""
    from PIL import Image

    from ..codec.image import prepara_escudo
    an, al, _ = PB.dgf_cabecera(dgf, off)
    lg = prepara_escudo(im, (an, al))   # sin aire, sin contorno oscuro y sin halo (27-dic-2026)
    lienzo = Image.new("RGBA", (an, al), (0, 0, 0, 0))
    lienzo.alpha_composite(lg, ((an - lg.width) // 2, (al - lg.height) // 2))
    pal = paleta_dgf(dgf, off)
    cols = [(i, pal[i]) for i in DGF_FIJOS]
    cache: dict = {}
    px = bytearray(an * al)
    forma = [False] * (an * al)
    for i, (r, g, b, a) in enumerate(lienzo.getdata()):
        if a >= 128:
            forma[i] = True
            px[i] = _cercano((r, g, b), cols, cache)
    if off_mascara is None:
        return bytes(px), None
    man, mal, _ = PB.dgf_cabecera(dgf, off_mascara)
    dx, dy = (man - an) // 2, (mal - al) // 2
    b = 1 if borde else 0
    m = bytearray(man * mal)
    for y in range(al):
        for x in range(an):
            if forma[y * an + x]:
                for yy in range(y + dy - b, y + dy + b + 1):
                    for xx in range(x + dx - b, x + dx + b + 1):
                        if 0 <= xx < man and 0 <= yy < mal:
                            m[yy * man + xx] = 15
    return bytes(px), bytes(m)


def escudo_partido(im, ancho: int, alto: int, paleta_partido: list, colores) -> bytes:
    """Escudo de ESCUDOS.BIN o del marcador en CARAS.BIN: centrado, lo transparente con el color 0.
    Como en los menús, sin aire, sin contorno oscuro y sin halo (`image.prepara_escudo`)."""
    from PIL import Image

    from ..codec.image import prepara_escudo
    lg = prepara_escudo(im, (ancho, alto))
    lienzo = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    lienzo.alpha_composite(lg, ((ancho - lg.width) // 2, (alto - lg.height) // 2))
    cols = [(i, tuple(paleta_partido[i])) for i in colores if i != 0]
    cache: dict = {}
    return bytes(_cercano((r, g, b), cols, cache) if a >= 128 else 0 for r, g, b, a in lienzo.getdata())


# Escudos de los menús en el DGF: (imagen, máscara, ¿contorno?) por clase de equipo (punteros gráficos del equipo)
ESCUDOS_DGF = {"ACB": ((0, 1, False), (2, 3, False), (4, 5, True)),
               "EUROPA": ((0, 1, False), (2, 3, False)),
               "ALLSTAR": ((0, None, False),)}
