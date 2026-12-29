"""PCF 4: escudos sin el aire transparente de alrededor (27-dic-2026).

MINIESC (48×64) y BIGESC (grande): se recorta el aire antes de encajar. El EMP del simulador (52×65) ya no
se estira: sin aire, encajado sin deformar en 44×56, con la sombra verde (0,65,0) a (+3, +2) y centrado,
como los 234 de Dinamic (ver `formats/pcf4_emp.py`)."""
import pytest

from _escudo_aire import AIRE_TM, escudo_png

Image = pytest.importorskip("PIL.Image")
from houdini_engine.codec import pcf4_image as IMG  # noqa: E402
from houdini_engine.formats import pcf4_emp as EMP  # noqa: E402


def _mini(png, **k):
    return IMG.encode_bitplane_fixed(png, IMG.PALETA_MINIESC, 48, 64, keep_aspect=True, saturate=1.6, **k)


def _caja_dfg(dfg, fondo):
    rgb, w, h = IMG.decode("MINIESC", dfg) if dfg[0] == 0x01 else IMG.decode_bigfoto(dfg)
    im = Image.frombytes("RGB", (w, h), rgb)
    return Image.frombytes("L", (w, h), bytes(0 if p == fondo else 255 for p in im.get_flattened_data())).getbbox(), (w, h)


def test_miniesc_con_aire_igual_que_sin_aire():
    sin, con = _mini(escudo_png(), recorta_aire=True), _mini(escudo_png(aire=AIRE_TM), recorta_aire=True)
    assert con == sin
    (x0, y0, x1, y1), _ = _caja_dfg(con, (255, 255, 255))
    assert (x1 - x0, y1 - y0) == (48, 61)                    # llena el ancho (antes 35×45)
    antes, _ = _caja_dfg(_mini(escudo_png(aire=AIRE_TM)), (255, 255, 255))
    assert antes[2] - antes[0] < 40


def test_miniesc_camisetas_no_cambian():
    """El recorte es solo para escudos: por defecto (camisetas, minifotos) todo sigue igual."""
    png = escudo_png(aire=AIRE_TM)
    assert IMG.encode_bitplane_fixed(png, IMG.PALETA_MINIFOTO, 71, 37) == \
        IMG.encode_bitplane_fixed(png, IMG.PALETA_MINIFOTO, 71, 37, recorta_aire=False)


def test_bigesc_con_aire_igual_que_sin_aire():
    sin, con = IMG.encode_bigesc(escudo_png()), IMG.encode_bigesc(escudo_png(aire=AIRE_TM))
    assert con == sin
    _, (w, h) = _caja_dfg(con, None)
    assert (w, h) == (130, 166)                              # antes 130×170 con el aire dentro
    _, (w0, h0) = _caja_dfg(IMG.encode_bigesc(escudo_png(aire=AIRE_TM), recorta=False), None)
    assert (w0, h0) == (130, 169)


def _emp_base(w=52, h=65):
    """Un `.EMP` vacío del tamaño de los de 4.0 (52×65) o del italiano (32×45): `_dims` va por el tamaño."""
    return b"\0" * EMP.HEADER + b"\0" * (w * h) + b"\0\0\0\0"


def _indices(emp):
    w, h = EMP._dims(emp)
    pix = emp[EMP.HEADER:EMP.HEADER + w * h]
    a = bytearray(w * h)
    for i, (r, c) in enumerate(EMP._interleave_positions(w, h)):
        a[r * w + c] = pix[i]
    return a, w, h


def _cajas(emp):
    a, w, h = _indices(emp)
    esc = Image.frombytes("L", (w, h), bytes(255 if v not in (0, 143) else 0 for v in a)).getbbox()
    todo = Image.frombytes("L", (w, h), bytes(255 if v else 0 for v in a)).getbbox()
    return esc, todo, w, h


@pytest.mark.parametrize("forma", [(102, 130), (137, 108), (60, 140)])
def test_emp_sin_aire_sin_deformar_centrado_y_con_sombra(forma):
    base = _emp_base()
    con = EMP.encode(base, escudo_png(*forma, aire=AIRE_TM))
    assert con == EMP.encode(base, escudo_png(*forma))      # el aire no cambia nada
    esc, todo, w, h = _cajas(con)
    ew, eh = esc[2] - esc[0], esc[3] - esc[1]
    assert ew <= 44 and eh <= 56 and (ew == 44 or eh == 56)  # encajado en su caja
    assert abs(ew / eh - forma[0] / forma[1]) < 0.05         # sin deformar
    assert (todo[2] - esc[2], todo[3] - esc[3]) == (3, 2)    # sombra a (+3, +2)
    assert abs(todo[0] - (w - todo[2])) <= 1                 # centrado en horizontal
    assert -3 <= todo[1] - (h - todo[3]) <= 0                # y en vertical, como mucho algo más arriba
    a, *_ = _indices(con)
    assert 143 in a                                          # la sombra es el verde (0,65,0)


def test_emp_estira_reproduce_lo_de_antes():
    base = _emp_base()
    esc, todo, w, h = _cajas(EMP.encode(base, escudo_png(137, 108), estira=True))
    assert esc == todo == (0, 0, 52, 65)                     # estirado a todo el lienzo, sin sombra


def test_emp_italiano_32x45():
    base = _emp_base(32, 45)
    esc, todo, w, h = _cajas(EMP.encode(base, escudo_png(aire=AIRE_TM)))
    assert (w, h) == (32, 45) and esc[2] - esc[0] == 27 and (todo[2] - esc[2], todo[3] - esc[3]) == (2, 1)
