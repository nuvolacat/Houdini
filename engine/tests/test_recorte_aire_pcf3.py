"""PCF 3: escudos sin aire y sin estirar (27-dic-2026).

Antes el PNG se ESTIRABA al hueco del `.DGF` y al marco del simulador. Ahora, como los de Dinamic (medidos en
LIG94951/2.DGF y en 1.EMP…20.EMP, ver `formats/pcf3_dgf.py` y `formats/pcf4_emp_sprite.py`):
  · escudo 48×64: sin aire, encajado sin deformar con su sombra gris (+1, +1), 2 px de margen y centrado;
  · escudo grande: sin aire, encajado sin deformar y centrado, sin margen;
  · escudo del partido: sin aire, encajado sin deformar y pegado arriba a la izquierda.
Las equipaciones (mismo `replace_image`, sin `escudo`) siguen estirándose como siempre."""
from io import BytesIO

import pytest

from _escudo_aire import AIRE_TM, escudo_png

Image = pytest.importorskip("PIL.Image")
from houdini_engine.codec import pcf4_image as IMG  # noqa: E402
from houdini_engine.formats import pcf3_dgf as DGF  # noqa: E402
from houdini_engine.formats import pcf4_emp_sprite as SP  # noqa: E402


def _hueco(w, h):
    data = IMG.encode_palfile_exact(escudo_png(w, h), w, h)
    return data, {"off": 0, "size": len(data), "w": w, "h": h}


def _caja(data, im):
    png = DGF.decode_png(data, im, key="auto")            # el fondo (esquina) conectado al borde → transparente
    return Image.open(BytesIO(png)).getchannel("A").getbbox()


@pytest.mark.parametrize("forma", [(102, 130), (137, 108)])
def test_escudo_48x64_centrado_con_2px_sin_aire_ni_deformar(forma):
    data, im = _hueco(48, 64)
    con = DGF.replace_image(data, im, escudo_png(*forma, aire=AIRE_TM), escudo="esc")
    assert con == DGF.replace_image(data, im, escudo_png(*forma), escudo="esc")
    x0, y0, x1, y1 = _caja(con, im)
    assert x0 >= 2 and y0 >= 2 and x1 <= 46 and y1 <= 62
    assert x1 - x0 == 44 or y1 - y0 == 60                   # llena la caja menos el margen
    assert abs(x0 - (48 - x1)) <= 1 and abs(y0 - (64 - y1)) <= 1
    assert abs((x1 - x0) / (y1 - y0) - forma[0] / forma[1]) < 0.06
    rgb, w, h = IMG.decode_bitplane_palfile(con)
    px = Image.frombytes("RGB", (w, h), rgb).load()
    gris = px[x1 - 1, (y0 + y1) // 2]                        # la sombra, a la derecha (la paleta de 16 la redondea)
    assert gris[0] == gris[1] == gris[2] and abs(gris[0] - DGF.SOMBRA_RGB[0]) <= 8


def test_escudo_grande_lo_llena_centrado():
    data, im = _hueco(120, 164)
    con = DGF.replace_image(data, im, escudo_png(aire=AIRE_TM), escudo="escbig")
    x0, y0, x1, y1 = _caja(con, im)
    assert x1 - x0 == 120 and abs(y0 - (164 - y1)) <= 1      # 102×130 → 120×153, centrado


def test_equipacion_sin_cambios():
    data, im = _hueco(71, 37)
    png = escudo_png(aire=AIRE_TM)
    assert DGF.replace_image(data, im, png) == IMG.encode_palfile_exact(png, 71, 37)


def _marco(w, h):
    bpr = (w + 3) // 4
    return bytearray(bpr * h * 4), SP.Frame(offset=0, datos=0, ancho=w, alto=h, bpr=bpr, tam_plano=bpr * h)


def _caja_marco(d, f):
    pal = [(0, 0, 0)] + [(i, i, i) for i in range(1, 256)]
    return SP.decode_frame(bytes(d), f, pal).getchannel("A").getbbox()


@pytest.mark.parametrize("forma", [(102, 130), (137, 108)])
def test_escudo_del_partido_arriba_a_la_izquierda(forma):
    pal = [(0, 0, 0)] + [(r, g, b) for r in (0, 128, 255) for g in (0, 128, 255) for b in (0, 128, 255)][1:]
    d1, f = _marco(48, 53)
    SP.encode_frame(d1, f, escudo_png(*forma, aire=AIRE_TM), pal, escudo=True)
    d2, _ = _marco(48, 53)
    SP.encode_frame(d2, f, escudo_png(*forma), pal, escudo=True)
    assert d1 == d2
    x0, y0, x1, y1 = _caja_marco(d1, f)
    assert (x0, y0) == (0, 0) and (x1 == 48 or y1 == 53)
    assert abs((x1 - x0) / (y1 - y0) - forma[0] / forma[1]) < 0.06
    d3, _ = _marco(48, 53)
    SP.encode_frame(d3, f, escudo_png(*forma, aire=AIRE_TM), pal)   # lo de siempre (otros sprites): estira
    assert _caja_marco(d3, f) != (x0, y0, x1, y1)
