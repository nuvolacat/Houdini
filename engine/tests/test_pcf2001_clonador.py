"""Clonador de ligas de PCF 2001 (en desarrollo): la copia de la plantilla es equivalente al original."""
import os
import struct
import sys

import pytest

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(RAIZ, "engine"))
MANAGER = os.path.join(os.environ.get("HOUDINI_GAMEDATA") or os.path.join(RAIZ, "gamedata"), "PCF2001", "manager.exe")

from houdini_engine.formats.pcf2001_ligas import clonador as C  # noqa: E402


@pytest.fixture(scope="module")
def exe():
    if not os.path.exists(MANAGER):
        pytest.skip("sin el manager.exe de PCF2001")
    with open(MANAGER, "rb") as f:
        return f.read()


@pytest.fixture(scope="module")
def clon(exe):
    return C.clona(exe)


def test_plan_coherente():
    pl = C.plan()
    assert pl["plantilla"] == [1018, 1019] and pl["pais"] == 47
    rangos = [(a, b) for _f, a, b in pl["funciones"]]
    assert all(a < b for a, b in rangos)
    assert [(v["liga"], v["clase"], v["entradas"]) for v in pl["vtables"]] == [
        (1018, "ligera", 132), (1018, "completa", 149), (1019, "ligera", 132), (1019, "completa", 149)]
    assert {x for v in pl["vtables"] for _i, x in v["propias"]} <= {f for f, _a, _b in pl["funciones"]}
    assert {c["inicio"] for c in pl["casos"]} <= {f for f, _a, _b in pl["funciones"]}
    assert len(pl["vtable_en"]) == 4
    # el país y los ID de liga se cambian donde el juego los lleva escritos (casos, inicializadores, ascensos…)
    assert {x["tipo"] for x in pl["inmediatos"]} == {"pais", "liga"}
    assert len(pl["inicializadores"]) == 10
    for c in pl["correcciones"]:
        assert any(a <= c["en"] and c["en"] + 4 <= b for a, b in rangos), hex(c["en"])


def test_copia_equivalente(exe, clon):
    nuevo, c = clon
    assert C.verifica(exe, nuevo, c) == []


def test_solo_añade(exe, clon):
    """Nada del exe original cambia salvo la cabecera PE (una sección más y SizeOfImage)."""
    nuevo, _c = clon
    p = struct.unpack_from("<I", exe, 0x3C)[0]
    cab = 0x400
    assert nuevo[cab:len(exe)] == exe[cab:]
    assert nuevo[:p + 6] == exe[:p + 6]


def test_vtables_nuevas(exe, clon):
    nuevo, c = clon
    pl = C.plan()
    for v in pl["vtables"]:
        on, ov = C._off(nuevo, c.vtables[v["va"]]), C._off(exe, v["va"])
        propias = dict(v["propias"])
        for i in range(v["entradas"]):
            x = struct.unpack_from("<I", nuevo, on + 4 * i)[0]
            if i in propias:
                assert x == c.funciones[propias[i]]
            else:
                assert x == struct.unpack_from("<I", exe, ov + 4 * i)[0]


def _en_copia(c, pl, va):
    f, a = next((f, a) for f, a, b in pl["funciones"] if a <= va < b)
    return c.funciones[f] + va - a


def test_pais_e_ids_nuevos(exe):
    nuevo, c = C.clona(exe, pais=50, ids={1018: 1027, 1019: 1028})
    pl = C.plan()
    for x in pl["inmediatos"]:
        o = C._off(nuevo, _en_copia(c, pl, x["en"]))
        v = int.from_bytes(nuevo[o:o + x["ancho"]], "little")
        assert v == (50 if x["tipo"] == "pais" else {1018: 1027, 1019: 1028}[x["valor"]]), x["ins"]
    for x in pl["vtable_en"]:
        assert struct.unpack_from("<I", nuevo, C._off(nuevo, _en_copia(c, pl, x["en"])))[0] == c.vtables[x["vtable"]]
    assert C.verifica(exe, nuevo, c) == []
    assert set(c.casos) == {1018, 1019} and len(c.inicializadores) == 10


def test_llamadas_internas_van_a_la_copia(exe, clon):
    """Una llamada de una copia a otra función copiada no puede ir al original (usaría las globales de Portugal)."""
    nuevo, c = clon
    pl = C.plan()
    internas = [x for x in pl["correcciones"] if x["tipo"] == "rel" and x["a"] in c.funciones]
    assert internas
    for x in internas:
        f = next(f for f, a, b in pl["funciones"] if a <= x["en"] < b)
        a = next(a for g, a, b in pl["funciones"] if g == f)
        en = c.funciones[f] + x["en"] - a
        assert en + 4 + struct.unpack_from("<i", nuevo, C._off(nuevo, en))[0] == c.funciones[x["a"]]


def test_globales_propias_con_contenido(exe, clon):
    nuevo, c = clon
    for g, n in c.globales.items():
        o = C._off(exe, g)
        if o is not None:
            assert nuevo[C._off(nuevo, n):C._off(nuevo, n) + 4] == exe[o:o + 4]


def test_no_clona_dos_veces(clon):
    nuevo, _c = clon
    with pytest.raises(ValueError):
        C.clona(nuevo)


def test_tablas_de_equipos_propias(exe):
    """Cada división nueva tiene su tabla de equipos y su nombre corto; la de Portugal (que usa también su copa)
    no cambia."""
    pl = C.plan()
    t1, t2 = pl["tablas_equipos"]
    assert (t1["equipos"], t1["nombre"], t2["equipos"], t2["nombre"]) == (18, "PORTUG1", 18, "PORTUG2")
    rusos = list(range(751, 760)) + list(range(901, 910))
    nuevo, c = C.clona(exe, pais=50, ids={1018: 1027, 1019: 1028}, equipos={1018: rusos},
                       nombres={1018: "RUSIA1", 1019: "RUSIA2"})
    assert C.verifica(exe, nuevo, c) == []
    o_orig = C._off(nuevo, t1["va"])
    assert nuevo[o_orig:o_orig + 36] == exe[C._off(exe, t1["va"]):C._off(exe, t1["va"]) + 36]
    # dónde quedó la copia: la dirección a la que apunta ahora una referencia de la plantilla a la tabla
    ref = next(x for x in pl["correcciones"] if x["tipo"] == "abs" and x["a"] == t1["va"])
    f, a = next((f, a) for f, a, b in pl["funciones"] if a <= ref["en"] < b)
    copia = struct.unpack_from("<I", nuevo, C._off(nuevo, c.funciones[f] + ref["en"] - a))[0]
    oc = C._off(nuevo, copia)
    assert [struct.unpack_from("<H", nuevo, oc + 2 * k)[0] for k in range(18)] == rusos
    assert nuevo[oc + 40:oc + 48] == b"RUSIA1\0\0"
    with pytest.raises(ValueError):
        C.clona(exe, equipos={1018: rusos[:10]})
    with pytest.raises(ValueError):
        C.clona(exe, nombres={1018: "RUSIA_PRIMERA"})



def test_calendario_de_la_copia_con_los_equipos_nuevos(exe):
    """El calendario compilado de la división nueva enfrenta a SUS equipos (antes seguía con los de Portugal: la liga
    avanzaba de jornada sin que ningún equipo suyo jugara). El de Portugal no cambia."""
    pl = C.plan()
    t1, t2 = pl["tablas_equipos"]
    rusos = list(range(751, 760)) + list(range(901, 910))
    nuevo, c = C.clona(exe, pais=50, ids={1018: 1027, 1019: 1028}, equipos={1018: rusos})
    f, a = next((f, a) for f, a, b in pl["funciones"] if a <= C.calendario_plantilla(exe, t1)[0][0] < b)
    portugal = struct.unpack_from("<18H", exe, C._off(exe, t1["va"]))
    vistos = 0
    for i, plaza in enumerate(C.calendario_plantilla(exe, t1)):
        for va in plaza:
            assert struct.unpack_from("<H", nuevo, C._off(nuevo, va))[0] == portugal[i]
            assert struct.unpack_from("<H", nuevo, C._off(nuevo, c.funciones[f] + va - a))[0] == rusos[i]
            vistos += 1
    assert vistos >= 18 * 9
    # la 2ª, sin equipos dados, queda como la plantilla
    for i, plaza in enumerate(C.calendario_plantilla(exe, t2)):
        f2, a2 = next((f, a) for f, a, b in pl["funciones"] if a <= plaza[0] < b)
        cod = struct.unpack_from("<H", exe, C._off(exe, plaza[0]))[0]
        assert struct.unpack_from("<H", nuevo, C._off(nuevo, c.funciones[f2] + plaza[0] - a2))[0] == cod
