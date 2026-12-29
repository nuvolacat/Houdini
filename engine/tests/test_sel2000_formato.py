"""PCF Selección Española Europa 2000: la base usa el formato de PCF 2000 salvo la convocatoria de cada
selección, que va sin el byte «en plantilla» de cada jugador (u8 n + n × u32)."""
from pathlib import Path

import pytest

from houdini_engine.formats import pcf2000 as P

_DBDAT = [Path(__file__).resolve().parents[2] / "gamedata" / "PCSE2000" / "DBDAT"]


def _base():
    for d in _DBDAT:
        if (d / "EQ99022.FDI").exists() or (d / "eq99022.fdi").exists():
            return d
    pytest.skip("sin la base de Europa 2000")


def _lee(nombre):
    d = _base()
    p = d / nombre if (d / nombre).exists() else d / nombre.lower()
    return p.read_bytes()


@pytest.mark.parametrize("fichero", ["EQ99022.FDI", "JUG99022.FDI", "ENT99022.FDI", "EST99022.FDI"])
def test_lee_y_reescribe_identico(fichero):
    d = _lee(fichero)
    f = P.parse(d, fichero, "sel2000")
    assert not any(getattr(r, "opaque", False) for r in f.records)
    assert P.serialize(f) == d


def test_selecciones_y_convocatorias():
    eq = P.parse(_lee("EQ99022.FDI"), "EQ", "sel2000")
    jug = {p.code for p in P.parse(_lee("JUG99022.FDI"), "JUG").records}
    assert len(eq.records) == 52
    espana = next(t for t in eq.records if t.code == 22)
    assert espana.nombre == "España" and len(espana.jugadores) == 22
    assert all(ptr in jug for t in eq.records for _, ptr in t.jugadores)


def test_con_el_layout_de_pcf2000_no_cuadra():
    eq = P.parse(_lee("EQ99022.FDI"), "EQ", "2000")
    assert sum(1 for t in eq.records if t.opaque) >= 50


def test_convocatoria_editada_se_escribe_sin_byte_de_plantilla():
    eq = P.parse(_lee("EQ99022.FDI"), "EQ", "sel2000")
    t = next(t for t in eq.records if t.code == 22)
    antes = len(P._ser_team(t, "sel2000"))
    t.jugadores = t.jugadores[:-1]
    assert len(P._ser_team(t, "sel2000")) == antes - 4
    t2 = P._parse_team(P._ser_team(t, "sel2000"), 0, antes - 4, 22, "sel2000")
    assert t2.jugadores == t.jugadores
