"""Ajuste «liga nueva (prueba)»: apagado no toca nada; encendido registra Rusia y combina con los demás ajustes."""
import os
from pathlib import Path

import pytest

from houdini_engine.formats import pcf2001_ajustes as AJ
from houdini_engine.formats.pcf2001_ajustes import liga_nueva as LN

EXE = Path(os.environ.get("HOUDINI_GAMEDATA") or Path(__file__).resolve().parents[2] / "gamedata") / "PCF2001" / "manager.exe"
pytestmark = pytest.mark.skipif(not EXE.exists(), reason="sin el manager.exe de PCF 2001")


@pytest.fixture(scope="module")
def exe():
    return EXE.read_bytes()


def test_apagado_por_defecto(exe):
    g = next(g for g in AJ.info(exe) if g["clave"] == "liga_nueva")
    assert [(c["clave"], c["valor"], c["fabrica"]) for c in g["campos"]] == [("activa", False, False)]
    assert "partida nueva" in g["descripcion"]
    assert LN.aplicar(exe, {"activa": False}) == exe
    assert AJ.aplicar(exe, {"liga_nueva": {"activa": False}}) == exe


def test_equipos_sin_repetir_ni_de_liga_jugable():
    eq = LN.equipos()
    assert len(eq) == 36 and len(set(eq)) == 36
    assert all(len(v) == 18 for v in LN.reparto().values())
    assert set(range(751, 760)) <= set(eq)


def test_reparto_con_rusos_del_mod():
    rusos = [755, 751] + list(range(760, 777))          # 19 rusos, de mejor a peor
    r = LN.reparto(rusos)
    assert r[1018] == rusos[:18]                          # la 1ª, los 18 mejores
    assert r[1019][0] == rusos[18] and r[1019][1:] == LN.RELLENO[:17]
    todos = LN.reparto(list(range(751, 801)) )            # con 36 o más rusos no entra relleno
    assert not set(todos[1018] + todos[1019]) & set(LN.RELLENO)
    d = [751, 751] + list(range(752, 760))
    assert LN.reparto(d)[1018][:9] == list(range(751, 760))     # sin repetir
    with pytest.raises(ValueError):
        LN.reparto([751, 752])                                  # 2 + 27 de relleno no llegan a 36


def test_encendido(exe):
    n = AJ.aplicar(exe, {"liga_nueva": {"activa": True}})
    assert n != exe and len(n) > len(exe) and LN.SECCION in n[:0x1000]
    g = next(g for g in AJ.info(n) if g["clave"] == "liga_nueva")
    assert g["campos"][0]["valor"] is True
    assert LN.aplicar(n, {"activa": True}) == n          # no se aplica dos veces


def test_equipos_del_mod_en_la_tabla(exe):
    from houdini_engine.formats.pcf2001_ligas import clonador as C
    import struct
    rusos = list(range(751, 760)) + list(range(760, 770))
    n = LN.aplicar(exe, {"activa": True, "equipos": rusos})
    # la tabla de la 1ª copiada lleva los 18 primeros
    pat = struct.pack("<18H", *rusos[:18])
    assert pat in n[len(exe):]


def test_con_otros_ajustes(exe):
    n = AJ.aplicar(exe, {"premios_europeos": {"ce": 2.0}, "liga_nueva": {"activa": True}})
    solo = AJ.aplicar(exe, {"premios_europeos": {"ce": 2.0}})
    o = 0x21B9B0                                         # un premio de la Copa de Europa
    assert solo[o:o + 4] != exe[o:o + 4] and n[o:o + 4] == solo[o:o + 4]
    assert LN.SECCION in n[:0x1000]


def test_calendario_ruso_con_portugal_editado_y_los_demas_ajustes(exe):
    """Con los equipos de Portugal cambiados por el editor (aquí: el primero de cada división se cambia por el del
    otro) y los ajustes de las tandas 1 y 2 puestos a la vez, el calendario de cada división rusa enfrenta solo a sus
    equipos, todos con sus partidos (el mapa cuenta sitios de código, no partidos: un club cargado en un registro se
    usa en varios), y Portugal sigue con su tabla y su calendario cuadrados."""
    import struct
    from houdini_engine.formats import pcf7_manager as M7
    from houdini_engine.formats.pcf2001_ligas import clonador as C
    pl = C.plan()
    t1, t2 = pl["tablas_equipos"]
    o1, o2 = C._off(exe, t1["va"]), C._off(exe, t2["va"])
    p1 = list(struct.unpack_from("<18H", exe, o1))
    p2 = list(struct.unpack_from("<18H", exe, o2))
    p1[0], p2[0] = p2[0], p1[0]
    b = bytearray(exe)
    M7.escribe_divisiones(b, [(o1, 18, p1), (o2, 18, p2)])
    editado = bytes(b)
    assert list(struct.unpack_from("<18H", editado, o1)) == p1
    rusos = list(range(751, 760)) + list(LN.RELLENO)
    n = AJ.aplicar(editado, {
        "dorsales": {"activo": True}, "comunitarios_liga": {"PORTUGAL": [3], "PORTUGAL_extranjeros": True},
        "premios_europeos": {"ce": 2.0}, "fin_temporada": {"adelantar": True},
        "liga_nueva": {"activa": True, "equipos": rusos}})
    assert LN.SECCION in n[:0x1000]
    reparto = LN.reparto(rusos)
    funcs = [(f, a, b_) for f, a, b_ in pl["funciones"]]
    # dónde quedó cada función copiada: por su firma (los primeros bytes, que no llevan códigos de club)
    for lid, t, tabla in ((1018, t1, p1), (1019, t2, p2)):
        plazas = C.calendario_plantilla(editado, t)
        f, a, fin = next(x for x in funcs if x[1] <= plazas[0][0] < x[2])
        # la copia de la función: la que repite sus bytes salvo los códigos
        cab = editado[C._off(editado, a):C._off(editado, a) + 32]
        copia = n.find(cab, len(exe) - 0x1000)
        assert copia > 0
        base = copia - (C._off(editado, a))
        partidos = {c: 0 for c in reparto[lid]}
        for i, plaza in enumerate(plazas):
            for va in plaza:
                o = C._off(editado, va)
                assert struct.unpack_from("<H", n, o)[0] == tabla[i]                  # Portugal, intacto
                assert struct.unpack_from("<H", n, o + base)[0] == reparto[lid][i]    # Rusia, su club
                partidos[reparto[lid][i]] += 1
        assert all(v > 0 for v in partidos.values()), partidos      # todos sus clubes salen en su calendario


def test_rusia_sin_segundo_club_de_copa_de_europa_por_pais_sin_liga(exe):
    """El exe pide un 2.º club de Copa de Europa a 6 países sin liga (Rusia entre ellos); con la liga rusa ese bloque se
    salta y los otros 5 siguen igual. Apagado, el exe queda idéntico."""
    from houdini_engine.formats.pcf2001_ligas import clonador as C
    o = C._off(exe, LN.CE_EXTRA_RUSIA)
    t = len(LN.CE_EXTRA_RUSIA_BYTES)
    assert exe[o:o + t] == LN.CE_EXTRA_RUSIA_BYTES and exe[o + 7:o + 9] == b"\x6a\x32"     # push 50 (Rusia)
    n = LN.aplicar(exe, {"activa": True})
    assert n[o:o + 2] == bytes([0xEB, t - 2]) and n[o + 2:o + t] == b"\x90" * (t - 2)
    assert n[o + t:o + t + 4] == exe[o + t:o + t + 4] == bytes.fromhex("8d542412")       # el bloque siguiente, intacto
    antes = exe[C._off(exe, 0x619448):o]
    assert n[C._off(n, 0x619448):o] == antes and b"\x6a\x2c" in antes                  # el de antes (país 44), intacto
    assert LN.aplicar(exe, {"activa": False}) == exe


def test_rusia_sin_clubes_repetidos_en_europa(exe):
    """Las casillas fijas de Rusia (club al azar del país) descartan a los rusos ya clasificados: 0x6017d0 salta a un
    desvío que, solo para clubes del país 50, mira el conjunto de clasificados y las listas 0xbe4/0xbec; si no, hace
    lo de siempre. Apagado, el exe queda idéntico."""
    import struct
    from houdini_engine.formats.pcf2001_ligas import clonador as C
    o = C._off(exe, LN.ELEGIDO)
    assert exe[o:o + 6] == LN.ELEGIDO_BYTES
    n = LN.aplicar(exe, {"activa": True})
    assert n[o] == 0xE9 and n[o + 5] == 0x90 and n[o + 6:o + 32] == exe[o + 6:o + 32]
    va = LN.ELEGIDO + 5 + struct.unpack_from("<i", n, o + 1)[0]
    d = n[C._off(n, va):C._off(n, va) + 0xA0]
    assert bytes.fromhex("80b8a400000032") in d                                   # solo el país 50
    for llamada in (LN.CLUB, LN.CLASIFICADO, LN.EN_LISTA):
        assert any(d[i] == 0xE8 and va + i + 5 + struct.unpack_from("<i", d, i + 1)[0] == llamada for i in range(len(d) - 5))
    fin = d.index(LN.ELEGIDO_BYTES)                                                # lo original, y vuelta a 0x6017d6
    assert d[fin + 6] == 0xE9 and va + fin + 11 + struct.unpack_from("<i", d, fin + 7)[0] == LN.ELEGIDO + 6
    assert d[fin + 11:fin + 19] == bytes.fromhex("b801000000c20400")              # ya clasificado: cuenta como elegido
    assert LN.aplicar(exe, {"activa": False}) == exe
