"""Margen de sombra de los escudos de 5.0/6.0.

El juego pinta la sombra del escudo 3 px a la derecha y abajo en MINIESC y 2 px en NANOESC.
Dinamic dejaba ese hueco libre (medido en los escudos de fábrica de 5.0 Oro y 6.0 Oro: margen
derecho e inferior de al menos 3 y 2, el izquierdo y el de arriba hasta 0). RIDIESC y BIGESC no.
"""
import os
import struct
from io import BytesIO

import pytest

from houdini_engine.codec import image as IMG
from houdini_engine.codec import mou

Image = pytest.importorskip("PIL.Image")
RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
GAMEDATA = os.environ.get("HOUDINI_GAMEDATA") or os.path.join(RAIZ, "gamedata")


def _png(w, h, color=(210, 0, 0)):
    im = Image.new("RGBA", (w, h), color + (255,))
    buf = BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _margenes(bmp):
    """(izquierda, arriba, derecha, abajo) libres (índice 0) alrededor del dibujo."""
    im = Image.open(BytesIO(bmp))
    px = im.load()
    w, h = im.size
    pts = [(x, y) for x in range(w) for y in range(h) if px[x, y] != 0]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), w - 1 - max(xs), h - 1 - max(ys)


@pytest.fixture(params=["pillow", "mou"])
def via(request, monkeypatch):
    if request.param == "mou" and not mou.disponible():
        pytest.skip("sin ImageMagick")
    if request.param == "pillow":
        monkeypatch.setattr(mou, "disponible", lambda: False)
    return request.param


@pytest.mark.parametrize("forma", [(300, 300), (200, 100), (100, 400)])
def test_mini_y_nano_dejan_la_sombra_libre(via, forma):
    juego = IMG.escudo_set(_png(*forma))
    for nombre, m in (("mini", 3), ("nano", 2)):
        bmp = juego[nombre]
        assert Image.open(BytesIO(bmp)).size == IMG.ESCUDO_SIZES[nombre]
        izq, arr, der, aba = _margenes(bmp)
        assert der >= m and aba >= m, f"{nombre} {forma}: {der}, {aba}"


def test_un_escudo_que_llena_el_ancho_llega_al_borde_izquierdo(via):
    """El escudo va pegado arriba a la izquierda del lienzo menos la sombra."""
    izq, arr, der, aba = _margenes(IMG.escudo_set(_png(300, 100))["mini"])
    assert izq == 0 and der == 3


def test_ridi_y_big_sin_margen(via):
    """La camisetita y el escudo grande salen igual que antes, a lienzo completo."""
    png = _png(300, 300)
    juego = IMG.escudo_set(png)
    for nombre in ("ridi", "big"):
        size = IMG.ESCUDO_SIZES[nombre]
        antes = (mou.escudo(png, size, "v56") if via == "mou"
                 else IMG.to_game_bmp(png, size, flat=True, encaja=True))
        assert juego[nombre] == antes


def test_la_paleta_sigue_siendo_la_del_juego(via):
    juego = IMG.escudo_set(_png(300, 300))
    pal = Image.open(BytesIO(juego["ridi"])).getpalette()[:768]
    for nombre in ("mini", "nano"):
        assert Image.open(BytesIO(juego[nombre])).getpalette()[:768] == pal


@pytest.mark.skipif(not os.path.isfile(os.path.join(GAMEDATA, "pcf5oro", "MINIESC.PKF")),
                    reason="sin gamedata")
@pytest.mark.parametrize("cont,m", [("MINIESC.PKF", 3), ("NANOESC.PKF", 2)])
def test_la_regla_es_la_de_los_escudos_de_fabrica(cont, m):
    """En 5.0 Oro casi todos los escudos dejan al menos ese margen a la derecha y abajo, y muchos
    llegan al borde izquierdo o al de arriba."""
    from houdini_engine.formats import imagenes_pkf as I
    c = I.parse(open(os.path.join(GAMEDATA, "pcf5oro", cont), "rb").read())
    cumple = pegados = n = 0
    for ptr in c.pointers:
        b = c.blob(ptr)
        bisize = struct.unpack_from("<I", b, 14)[0]
        w, h = struct.unpack_from("<ii" if bisize == 40 else "<HH", b, 18)
        px = b[54 if bisize == 40 else 26:]
        st, h = (w + 3) & ~3, abs(h)
        px = px.ljust(st * h, b"\0")
        pts = [(x, h - 1 - y) for y in range(h) for x in range(w) if px[y * st + x]]
        if not pts:
            continue
        n += 1
        der = w - 1 - max(p[0] for p in pts)
        aba = h - 1 - max(p[1] for p in pts)
        cumple += der >= m - 1 and aba >= m - 1
        pegados += min(p[0] for p in pts) == 0 or min(p[1] for p in pts) == 0
    assert cumple >= 0.97 * n and pegados >= 0.15 * n
