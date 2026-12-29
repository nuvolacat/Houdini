"""La regla del juego para el once en PCF 5.0 Oro, 6.0 y 6.0 Oro (`encaje_fdi`, variantes "pcf5oro" y "pcf6"), sacada de
su ejecutable (23-dic-2026, petición del foro): la demarcación de la ficha tiene que caer en su rectángulo (si no, −15
de moral) y el tipo general tiene que cuadrar con la profundidad del hueco (si no, la media a ¾)."""
import os
import struct

import pytest

from houdini_engine import encaje_fdi as X

GD = os.environ.get("HOUDINI_GAMEDATA", os.path.join(os.path.dirname(__file__), "..", "..", "gamedata"))

# dónde está la tabla de 18 rectángulos en cada ejecutable (offset en el fichero)
TABLA = {"pcf5oro": 0x225010, "pcf6": 0x2414d8, "pcf6oro": 0x249fe8}


def _exe(juego: str) -> bytes:
    p = os.path.join(GD, juego, "manager.exe")
    if not os.path.isfile(p):
        pytest.skip("sin el ejecutable del juego")
    return open(p, "rb").read()


@pytest.mark.parametrize("juego", sorted(TABLA))
def test_la_tabla_es_la_del_ejecutable(juego):
    d = _exe(juego)
    filas = [struct.unpack_from("<5i", d, TABLA[juego] + 20 * k) for k in range(18)]
    assert filas == X._RECT_V56


def test_el_50_sin_oro_no_trae_la_tabla():
    d = _exe("pcf5")
    assert struct.pack("<5i", *X._RECT_V56[0]) not in d
    assert X.variante_v56("pcf5") is None


def test_variantes():
    assert X.variante_v56("pcf6oro") == X.variante_v56("pcf6") == "pcf6"
    assert X.variante_v56("calcio6") == X.variante_v56("premier6") == "pcf6"
    assert X.variante_v56("pcf5oro") == "pcf5oro"
    assert X.variante_v56("pcf7") is None and X.variante_v56("pcf2001") is None
    assert X.es_v56("pcf6") and X.es_v56("pcf5oro") and not X.es_v56("pcf7")


def test_encaja_bordes_y_puntos():
    # lateral derecho (rol 1): rectángulo de repliegue x 0..100, y 120..180; borde derecho/inferior fuera
    assert X.encaja(1, (300, 10, 30, 150), "pcf6")
    assert not X.encaja(1, (30, 150, 100, 150), "pcf6")       # x = x1: fuera
    assert not X.encaja(1, (30, 150, 300, 10), "pcf6")        # mira el de repliegue, no el de ataque
    # delantero centro (rol 8): con balón, x 220..300, y 40..140
    assert X.encaja(8, (250, 88, 120, 88), "pcf6")
    assert not X.encaja(8, (210, 88, 250, 88), "pcf6")


def test_50_oro_compara_la_x_con_el_borde_de_la_y():
    # 5.0 Oro (0x5b5513): y0 <= x < x1. Un lateral derecho (y0 = 120, x1 = 100) no puede encajar NUNCA; en 6.0, sí
    pt = (300, 10, 30, 150)
    assert X.encaja(1, pt, "pcf6") and not X.encaja(1, pt, "pcf5oro")
    assert not any(X.encaja(1, (300, 10, x, 150), "pcf5oro") for x in range(0, 321))
    # un delantero centro (y0 = 40) sí: con balón en x 40..299
    assert X.encaja(8, (250, 88, 120, 88), "pcf5oro") and X.encaja(8, (100, 88, 120, 88), "pcf5oro")
    assert not X.encaja(8, (100, 88, 120, 88), "pcf6")


def test_linea_ok():
    assert X.linea_ok(0, 0, (0, 88, 0, 88), "pcf6")
    assert not X.linea_ok(1, 0, (0, 88, 0, 88), "pcf6")         # jugador de campo en la portería
    assert not X.linea_ok(0, 3, (60, 88, 40, 88), "pcf6")       # portero fuera de la portería
    assert X.linea_ok(1, 2, (150, 30, 106, 30), "pcf6") and not X.linea_ok(1, 2, (150, 30, 107, 30), "pcf6")
    assert X.linea_ok(2, 5, (200, 88, 90, 88), "pcf6") and X.linea_ok(2, 5, (200, 88, 181, 88), "pcf6")
    assert not X.linea_ok(2, 5, (200, 88, 89, 88), "pcf6") and not X.linea_ok(2, 5, (250, 88, 182, 88), "pcf6")
    assert X.linea_ok(3, 9, (212, 88, 150, 88), "pcf6") and not X.linea_ok(3, 9, (211, 88, 150, 88), "pcf6")
    assert X.linea_ok(3, 9, (100, 88, 50, 88), "pcf7")          # fuera de 5.0 Oro/6.0 no aplica


def _fabrica(juego: str):
    from houdini_engine.formats import equipos_pkf as E
    p = os.path.join(GD, juego, "EQ022022.PKF")
    if not os.path.isfile(p):
        pytest.skip("sin los datos del juego")
    pf = E.parse(open(p, "rb").read(), "EQ022022.PKF")
    for t in pf.teams:
        pts = X.puntos_v56(E.get_tactic_shape(pf, t))
        once = sorted((p for p in t.players if 1 <= p.lineup_position <= 11), key=lambda p: p.lineup_position)
        if len(pts) == 11 and [p.lineup_position for p in once] == list(range(1, 12)):
            yield t, once, pts


def test_60_oro_de_fabrica():
    """Los números de los equipos de fábrica de 6.0 Oro (los que tienen el once completo, del 1 al 11): 1719 de 2607
    titulares encajan en su rectángulo y 2123 están en un hueco de su línea. Con los puntos de ataque y repliegue cambiados saldría un 15 %: la lectura es la buena."""
    tot = enc = lin = 0
    for _t, once, pts in _fabrica("pcf6oro"):
        for h, p in enumerate(once):
            tot += 1
            r = X.rol_de(p.demarcations[0])
            enc += r is not None and X.encaja(r, pts[h], "pcf6")
            lin += X.linea_ok(p.ptype, h, pts[h], "pcf6")
    assert (tot, enc, lin) == (2607, 1719, 2123)


def test_recoloca_nunca_empeora_y_prioriza_la_linea():
    peor_lin = peor_enc = mejor = 0
    for _t, once, pts in list(_fabrica("pcf6oro"))[:80]:
        roles = [X.rol_de(p.demarcations[0]) for p in once]
        tipos = [p.ptype for p in once]
        orden = X.recoloca(roles, tipos, pts, "pcf6")
        assert sorted(orden) == list(range(11)) and orden[0] == 0          # el portero no se toca
        def fallos(o):
            return (sum(not X.linea_ok(tipos[j], h, pts[h], "pcf6") for h, j in enumerate(o)),
                    X.cuenta([roles[j] for j in o], pts, "pcf6"))
        a, d = fallos(list(range(11))), fallos(orden)
        peor_lin += d[0] > a[0]
        peor_enc += d[0] == a[0] and d[1] > a[1]
        mejor += d < a
    assert peor_lin == 0 and peor_enc == 0
    assert mejor > 0


def test_50_oro_portero_lateral_y_central_derechos_nunca_encajan():
    """Comprobado en el juego (VM de 5.0 Oro, 23-12): pierden 15 de moral en cualquier hueco."""
    nunca = [X.NOMBRES[r] for r in range(18) if X.nunca_encaja(r, "pcf5oro")]
    assert nunca == ["Portero", "Lateral derecho", "Central derecho"]
    assert not any(X.nunca_encaja(r, "pcf6") for r in range(18))
    for r in range(18):
        if X.nunca_encaja(r, "pcf5oro"):
            assert not any(X.encaja(r, (x, y, x, y), "pcf5oro") for x in range(0, 321, 4) for y in range(0, 177, 4))
