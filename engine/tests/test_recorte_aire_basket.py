"""PC Basket 4.x y 6.x: el escudo se encaja SIN el aire transparente de alrededor (foro,
27-dic-2026). Con aire o sin él tiene que salir lo mismo en los menús (DGF), en el partido (ESCUDOS.BIN), en el
marcador y en los PKF de 6.0/6.5."""
import os
from pathlib import Path

import pytest

from _escudo_aire import AIRE_TM, escudo_im

RAIZ = Path(__file__).resolve().parents[2]
GD = Path(os.environ.get("HOUDINI_GAMEDATA") or RAIZ / "gamedata")


def _b4():
    g = GD / "BASKET4"
    if not (g / "BASKET96.DBC").is_file():
        pytest.skip("sin gamedata/BASKET4")
    from houdini_engine.formats import pcbasket45 as B
    return B, B.lee_dbc((g / "BASKET96.DBC").read_bytes()), (g / "BASKET96.DGF").read_bytes()


@pytest.mark.parametrize("forma", [(102, 130), (137, 108)])
def test_basket4_menus_con_aire_igual_que_sin_aire(forma):
    from houdini_engine.formats import pcbasket45_imagenes as PI
    B, b, dg = _b4()
    e = b.equipos[0]
    for a, m, borde in PI.ESCUDOS_DGF[e.clase]:
        if a >= len(e.graficos):
            continue
        om = e.graficos[m] if m is not None else None
        con = PI.escudo_y_mascara(escudo_im(*forma, aire=AIRE_TM), dg, e.graficos[a], om, borde)
        assert con == PI.escudo_y_mascara(escudo_im(*forma), dg, e.graficos[a], om, borde)
        if con[1] is not None:                     # la máscara toca el lienzo por un lado: lo llena
            an, al, _ = B.dgf_cabecera(dg, om)
            from PIL import Image
            caja = Image.frombytes("L", (an, al), bytes(255 if v else 0 for v in con[1])).getbbox()
            assert caja[2] - caja[0] >= an - 2 or caja[3] - caja[1] >= al - 2


def test_basket4_partido_y_marcador_con_aire_igual_que_sin_aire():
    from houdini_engine.formats import pcbasket45_imagenes as PI
    pal = [(i, (i * 7) % 256, (i * 13) % 256) for i in range(256)]
    cols = list(range(1, 16))
    for an, al in ((44, 46), (24, 24)):
        con = PI.escudo_partido(escudo_im(aire=AIRE_TM), an, al, pal, cols)
        assert con == PI.escudo_partido(escudo_im(), an, al, pal, cols)
        filas = [any(con[y * an:(y + 1) * an]) for y in range(al)]
        assert filas[0] or filas[1]                  # alto: llega arriba (antes quedaba aire)


@pytest.mark.parametrize("v", ["PCB6", "PCB60"])
def test_basket6_con_aire_igual_que_sin_aire(v):
    from houdini_engine.formats import pcbasket65_imagenes as I
    d = GD / v / "DBDAT"
    if not all((d / f).is_file() for f in I.FICHEROS):
        pytest.skip(f"sin los PKF de imágenes en gamedata/{v}")
    for f in I.ESCUDOS:
        c = I.lee_contenedor(f, (d / f).read_bytes())
        n, nm = I.nombre_escudo(1), I.nombre_escudo(1, True)
        mascara = c.lee(nm) if f in I.CON_MASCARA else None
        assert I.escudo(escudo_im(aire=AIRE_TM), c.lee(n), mascara) == I.escudo(escudo_im(), c.lee(n), mascara)
