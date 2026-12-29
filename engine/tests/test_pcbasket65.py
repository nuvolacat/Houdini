"""PC Basket 6.5 (`formats.pcbasket65`): EQ022022.PKF del CD se lee entero (177 equipos, 1.986 jugadores) y sin
cambios se escribe idéntico byte a byte; lo que se cambia se relee como se dejó y el resto no se mueve.

Necesita `gamedata/PCB6/DBDAT` (EQ022022.PKF y PAISES.22 del CD de PC Basket 6.5); sin ella se salta."""
import os
import struct
from pathlib import Path

import pytest

from houdini_engine.formats import imagenes_pkf
from houdini_engine.formats import pcbasket65 as B

RAIZ = Path(__file__).resolve().parents[2]
G = Path(os.environ.get("HOUDINI_GAMEDATA") or RAIZ / "gamedata") / "PCB6" / "DBDAT"

pytestmark = pytest.mark.skipif(not (G / "EQ022022.PKF").is_file(), reason="sin gamedata/PCB6")


@pytest.fixture(scope="module")
def pkf() -> bytes:
    return (G / "EQ022022.PKF").read_bytes()


def test_identico_y_de_fabrica(pkf):
    b = B.lee_pkf(pkf)
    assert b.escribe() == pkf
    eqs = b.equipos()
    assert len(eqs) == B.FABRICA["equipos"]
    assert sum(len(e.jugadores) for e in eqs) == B.FABRICA["jugadores"]
    assert sum(e.completo for e in eqs) == B.FABRICA["completos"]
    bar = b.equipo("EQBA0001.DBC")
    assert (bar.corto, bar.pabellon, bar.aforo, bar.fundacion) == ("Barcelona", "Palau Blaugrana", 8000, 1926)
    assert bar.patrocinador == "BANCA CATALANA" and bar.equipador == "Nike" and bar.presupuesto == 1350
    j = bar.jugadores[0]
    assert (j.corto, j.dorsal, j.posicion, j.anyo, j.altura, j.peso) == ("DE LA FUENTE", 16, "Escolta", 1976, 198, 95)
    usa = b.equipo("EQBA9900.DBC")
    assert not usa.completo and usa.entrenador == "Bird" and usa.jugadores[0].corto == "K. BRYANT"


def test_cada_dbc_se_recorre_hasta_el_ultimo_byte(pkf):
    b = B.lee_pkf(pkf)
    for n, d in b.dbc.items():
        e = B.lee_dbc(n, d)
        for j in e.jugadores:
            assert d[j.off] == 1 and len(j.medias) == 11
        assert d[-1] == 0


def test_cambios_de_jugador_se_releen(pkf):
    b = B.lee_pkf(pkf)
    n = "EQBA0003.DBC"
    antes = b.equipo(n)
    d = B.edita_jugador(n, b.dbc[n], 2, corto="PRUEBA LARGA", largo="Nombre Ñoño de PRUEBA", dorsal=44,
                        demarcacion=5, pais=22, anyo=1980, dia=7, mes=3, altura=211, peso=101,
                        medias=[99, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    b.pon(n, d)
    e = B.lee_dbc(n, d)
    j = e.jugadores[2]
    assert (j.corto, j.largo, j.dorsal, j.demarcacion, j.pais, j.anyo, j.dia, j.mes, j.altura, j.peso) == (
        "PRUEBA LARGA", "Nombre Ñoño de PRUEBA", 44, 5, 22, 1980, 7, 3, 211, 101)
    assert j.medias == [99, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    assert d[j.campos["bis"]] == 4                    # la demarcación repetida (− 1) va a la par
    # los demás jugadores, igual
    for a, c in zip(antes.jugadores, e.jugadores):
        if a is not antes.jugadores[2]:
            assert (a.corto, a.largo, a.medias, a.anyo) == (c.corto, c.largo, c.medias, c.anyo)
    # y el PKF se relee con el cambio y el resto de equipos intactos
    out = b.escribe()
    b2 = B.lee_pkf(out)
    assert b2.equipo(n).jugadores[2].corto == "PRUEBA LARGA"
    for m in b.dbc:
        if m != n:
            assert b2.dbc[m] == B.lee_pkf(pkf).dbc[m]


def test_cambios_de_equipo_y_compacto(pkf):
    b = B.lee_pkf(pkf)
    n = "EQBA0001.DBC"
    d = B.edita_equipo(n, b.dbc[n], corto="Barça", largo="FC Barcelona Prueba", pabellon="Palau", aforo=7585,
                       presidente="Presidente Prueba", presupuesto=2000, patrocinador="PATRO", equipador="Marca",
                       pais=22, fundacion=1899)
    e = B.lee_dbc(n, d)
    assert (e.corto, e.largo, e.pabellon, e.aforo, e.presidente, e.presupuesto, e.patrocinador, e.equipador,
            e.fundacion) == ("Barça", "FC Barcelona Prueba", "Palau", 7585, "Presidente Prueba", 2000, "PATRO",
                             "Marca", 1899)
    assert len(e.jugadores) == len(b.equipo(n).jugadores)
    m = "EQBA0101.DBC"
    d2 = B.edita_equipo(m, b.dbc[m], corto="Alba", entrenador="Entrenador Nuevo")
    e2 = B.lee_dbc(m, d2)
    assert e2.entrenador == "Entrenador Nuevo" and e2.corto == "Alba"
    with pytest.raises(B.ErrorPCB65):
        B.edita_equipo(m, b.dbc[m], presidente="No tiene")
    with pytest.raises(B.ErrorPCB65):
        B.edita_jugador(m, b.dbc[m], 0, medias=[100] * 11)
    with pytest.raises(B.ErrorPCB65):
        B.edita_jugador(m, b.dbc[m], 0, corto="X" * 30)


def test_en_su_sitio_si_cabe_y_al_final_si_no(pkf):
    b = B.lee_pkf(pkf)
    corto, largo = "EQBA0002.DBC", "EQBA0004.DBC"
    b.pon(corto, B.edita_jugador(corto, b.dbc[corto], 0, corto="A"))
    b.pon(largo, B.edita_jugador(largo, b.dbc[largo], 0, largo="Nombre mucho más largo que antes"))
    out = b.escribe()
    pos_c, off_c, _ = b.miembros[corto]
    pos_l, off_l, _ = b.miembros[largo]
    assert struct.unpack_from("<I", out, pos_c + 26)[0] == off_c
    assert struct.unpack_from("<I", out, pos_l + 26)[0] >= len(pkf)
    assert len(imagenes_pkf.entries(out)) == len(imagenes_pkf.entries(pkf))
    b2 = B.lee_pkf(out)
    assert b2.dbc[corto] == b.dbc[corto] and b2.dbc[largo] == b.dbc[largo]


def test_paises():
    p = B.lee_paises((G / "PAISES.22").read_bytes())
    assert p[22] == "ESPAÑA" and p[61] == "ESTADOS UNIDOS" and len(p) >= 50


def test_entrenadores_acb(pkf):
    """Los de la ACB llevan su ficha entera (1.º y casi siempre 2.º) justo antes del primer jugador: número de foto,
    nombre corto y completo y los 5 textos. Se editan y el resto del equipo no se mueve."""
    b = B.lee_pkf(pkf)
    eqs = b.equipos()
    acb = [e for e in eqs if e.completo]
    assert all(1 <= len(e.entrenadores) <= 2 for e in acb)
    assert sum(len(e.entrenadores) for e in acb) == 40              # el Xacobeo y el Breogán, uno solo
    assert all(len(e.entrenadores) == 1 and e.entrenadores[0].largo is None for e in eqs if not e.completo)
    n = "EQBA0001.DBC"
    a, t = b.equipo(n).entrenadores
    assert (a.numero, a.corto, a.largo, t.numero, t.corto) == (148, "Aito", "Aito Gª Reneses", 725, "Trumbo")
    assert a.textos[0].startswith("* Nacido en Madrid") and a.textos[2].startswith("73-74,")
    assert len(a.textos) == len(B.TEXTOS_ENTRENADOR)
    antes = b.equipo(n)
    d = B.edita_entrenador(n, b.dbc[n], 0, corto="Houdini", largo="Entrenador Houdini Ñ",
                           texto0="* Perfil nuevo.\r\n\r\n* Con dos párrafos.", texto4="")
    d = B.edita_entrenador(n, d, 1, texto3="x" * 3000)
    e = B.lee_dbc(n, d)
    a2, t2 = e.entrenadores
    assert (a2.corto, a2.largo, a2.textos[0], a2.textos[4]) == ("Houdini", "Entrenador Houdini Ñ",
                                                               "* Perfil nuevo.\r\n\r\n* Con dos párrafos.", "")
    assert a2.textos[1:4] == a.textos[1:4] and t2.textos[3] == "x" * 3000 and t2.corto == "Trumbo"
    assert [(j.corto, j.medias) for j in e.jugadores] == [(j.corto, j.medias) for j in antes.jugadores]
    assert (e.presidente, e.historia if hasattr(e, "historia") else None) == (antes.presidente, None)
    b.pon(n, d)
    assert B.lee_pkf(b.escribe()).equipo(n).entrenadores[0].corto == "Houdini"
    # los de fuera de la ACB: solo el nombre
    m = "EQBA0101.DBC"
    d2 = B.edita_entrenador(m, b.dbc[m], 0, corto="Otro")
    assert B.lee_dbc(m, d2).entrenador == "Otro"
    with pytest.raises(B.ErrorPCB65):
        B.edita_entrenador(m, b.dbc[m], 0, texto0="no tiene")
    with pytest.raises(B.ErrorPCB65):
        B.edita_entrenador(n, b.dbc[n], 2, corto="no hay tercero")
    with pytest.raises(B.ErrorPCB65):
        B.edita_entrenador(n, b.dbc[n], 0, corto="X" * 41)
