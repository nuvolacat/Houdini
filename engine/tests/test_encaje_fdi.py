"""La regla del juego para el once en PCF 7, 2000 y 2001 (`encaje_fdi`), sujeta con lo visto DENTRO del juego
(22-dic-2026, PCF 7 Plus y PCF 2001 sin ventana, pantalla de Táctica del Barcelona): el color de cada fila (la línea
del hueco) y qué titulares salen con el triángulo rojo / moral 94."""
import os
import struct

import pytest

from houdini_engine import encaje_fdi as X

GD = os.environ.get("HOUDINI_GAMEDATA", os.path.join(os.path.dirname(__file__), "..", "..", "gamedata"))


def _equipo(ed: str, nombre: str):
    if ed == "pcf7":
        from houdini_engine.formats import pcf7 as P
        d = os.path.join(GD, "FUTBOL7", "DBDAT")
        eq, jg = "EQ99022.FDI", "JUG99022.FDI"
    else:
        from houdini_engine.formats import pcf2000 as P
        d = os.path.join(GD, "PCF2001", "DBDAT")
        eq, jg = "eq00022.fdi", "jug00022.fdi"
    if not os.path.isfile(os.path.join(d, eq)):
        pytest.skip("sin los datos del juego")
    e = P.parse(open(os.path.join(d, eq), "rb").read(), "EQ", *(() if ed == "pcf7" else ("2001",)))
    j = {p.code: p for p in P.parse(open(os.path.join(d, jg), "rb").read(), "JUG").records}
    t = next(t for t in e.records if getattr(t, "nombre_corto", "") == nombre)
    once = sorted((j[c] for en, c in t.jugadores if c in j and not en and 1 <= j[c].slot <= 11), key=lambda p: p.slot)
    return t, once


def test_pcf7_barcelona_de_fabrica_como_en_el_juego():
    t, once = _equipo("pcf7", "F.C. Barcelona")
    pts = X.puntos(t.tactica, "pcf7")
    # filas: amarilla, 4 verdes, 3 azules, roja, 2 azules
    assert X.lineas(pts) == [0, 1, 1, 1, 1, 2, 2, 2, 3, 2, 2]
    tri = [p.slot for p in once if not X.encaja(X.rol_de(p.roles[0]), pts[p.slot - 1], "pcf7")]
    assert tri == [5, 6, 7, 8, 9, 10, 11]          # De Boer, Cocu, Figo, Luis Enrique, Kluivert, Litmanen, Rivaldo


def test_pcf2001_barcelona_de_fabrica_como_en_el_juego():
    t, once = _equipo("pcf2001", "F.C. Barcelona")
    pts = X.puntos(t.tactica, "2001")
    tri = [p.slot for p in once if not X.encaja(X.rol_de(p.roles[0]), pts[p.slot - 1], "2001")]
    assert tri == [3, 5, 6, 7, 9]                  # Sergi, Abelardo, Cocu, Simao, Kluivert


@pytest.mark.parametrize("ed,nombre", [("pcf7", "F.C. Barcelona"), ("pcf2001", "F.C. Barcelona"),
                                       ("pcf2001", "Valencia C.F.")])
def test_recoloca_nunca_empeora(ed, nombre):
    t, once = _equipo(ed, nombre)
    pts = X.puntos(t.tactica, ed)
    roles = [X.rol_de(p.roles[0]) for p in once]
    orden = X.recoloca(roles, [p.demarcacion for p in once], pts, ed)
    assert sorted(orden) == list(range(11)) and orden[0] == 0
    assert X.cuenta([roles[j] for j in orden], pts, ed) <= X.cuenta(roles, pts, ed)


def test_pcf7_barcelona_ordenado_como_en_el_juego():
    """El «Ordenar por puesto» nuevo en el Barcelona de PCF 7: de 7 triángulos a 4 (visto en el juego)."""
    t, once = _equipo("pcf7", "F.C. Barcelona")
    pts = X.puntos(t.tactica, "pcf7")
    roles = [X.rol_de(p.roles[0]) for p in once]
    orden = X.recoloca(roles, [p.demarcacion for p in once], pts, "pcf7")
    assert X.cuenta(roles, pts) == 7 and X.cuenta([roles[j] for j in orden], pts) == 4


def test_predef_pcf7_da_los_mismos_puntos_que_el_boton_del_juego():
    """La cabecera de cada hueco en `Tactics/predef.0xx` son los dos puntos que el juego usa al pulsar el botón; al
    pasarla al FDI (`predef_pcf7_a_fdi`) y cargarla, salen los mismos. El 4-4-2 deja los delanteros en 8 y 9."""
    from houdini_engine.formats import pcf7 as F7
    pre = {p["name"]: bytes.fromhex(p["hex"]) for p in F7.fdi_tactic_presets("pcf7")}
    assert X.lineas(X.puntos(pre["4-4-2"])) == [0, 1, 1, 1, 1, 2, 2, 3, 3, 2, 2]
    # ninguna es ya una cuadrícula con las 40 zonas de cada hueco en el mismo punto
    for nombre, b in pre.items():
        for j in range(11):
            zonas = {struct.unpack_from("<2H", b, (j * 40 + k) * 4) for k in range(40)}
            assert len(zonas) > 1, (nombre, j)


def test_rectangulos_borde():
    # PCF 7: el borde derecho queda fuera; 2000/2001: dentro
    assert X.encaja(0, (0, 0, 28, 100), "pcf7") and not X.encaja(0, (0, 0, 29, 100), "pcf7")
    assert X.encaja(0, (0, 0, 30, 100), "2001") and not X.encaja(0, (0, 0, 31, 100), "2001")
