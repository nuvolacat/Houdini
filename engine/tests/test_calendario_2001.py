"""Recolocar una liga extranjera de PCF2001 tiene que rehacer también su CALENDARIO.

El calendario de esas ligas no es una tabla de datos: es **código**. El ejecutable trae
instrucciones `mov word [dir], <id>` que rellenan el cuadro de partidos, con el id del equipo
como inmediato. Al recolocar una liga se actualizaba la tabla de la división y el calendario
seguía emparejando a los equipos de 1999-2000: el fixture citaba clubes que ya no jugaban ahí.

Los offsets salen de un editor de la comunidad (no se incluyen en este repositorio) y están verificados: los **9.124**
llevan exactamente el id de la plaza a la que pertenecen. España y Argentina no tienen
calendario compilado —el juego se lo sortea— y por eso no aparecen.

Lo que se sujeta:
  · el mapa sigue casando con el binario (si algún día cambia, salta aquí y no en un mod);
  · al cambiar una plaza se cambian sus partidos;
  · y sobre todo, **no se escribe un solo byte fuera** de la liga y su calendario.
"""
import os
import struct
import sys

import pytest

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(RAIZ, "engine"))

MANAGER = os.path.join(RAIZ, "gamedata", "PCF2001", "manager.exe")
BUNDESLIGA1 = 7566024


def _p7():
    try:
        from houdini_engine.formats import pcf7_manager as P
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"sin el motor ({e})")
    return P


def _exe():
    if not os.path.exists(MANAGER):
        pytest.skip("sin el manager.exe de PCF2001")
    with open(MANAGER, "rb") as f:
        return f.read()


def test_hay_calendario_para_las_ligas_extranjeras():
    import json
    import pathlib
    P = _p7()
    f = pathlib.Path(P.__file__).parent.parent / "refdata" / "pcf2001_calendario.json"
    if not f.exists():
        pytest.skip("la tabla de calendarios de 2001 no se incluye en este repositorio")
    cal01 = json.loads(f.read_text(encoding="utf-8"))
    assert len(cal01) == 20, "deberían ser las 20 ligas extranjeras de 2001 con calendario compilado"
    assert sum(sum(len(p) for p in v) for v in cal01.values()) == 9124
    # y las tres del mapa propio (Serie C1 A y B, Primera de Argentina), sin pisar ninguna de las anteriores
    propio = json.loads((f.parent / "pcf2001_calendario_propio.json").read_text(encoding="utf-8"))
    assert sorted(map(int, propio)) == [7549760, 7549796, 7567252]
    assert not set(propio) & set(cal01)
    # desde el 23-nov-2026 la misma tabla lleva también las 12 divisiones de PCF 7 (foro)
    assert len(P._calendario()) == 35


def test_espanya_y_primera_b_argentina_NO_tienen_calendario():
    """España se lo sortea el juego. La Primera B de Argentina tiene calendario en código pero cinco clubes no aparecen
    en él: hasta entenderlo no se mapea. Si apareciera aquí sería un error de mapeo."""
    cal = _p7()._calendario()
    for base in (7555436, 7555820, 7567880, 7567912):
        assert base not in cal


def test_argentina_y_serie_c1_tienen_calendario_completo():
    """19 jornadas de la Primera argentina y 17 de cada grupo de la C1, con TODAS las plazas mapeadas."""
    cal = _p7()._calendario()
    for base, n in ((7567252, 20), (7549760, 18), (7549796, 18)):
        assert len(cal[base]) == n and all(cal[base])


def test_cada_offset_lleva_el_id_de_SU_plaza():
    """La comprobación que valida el mapa entero contra el binario de verdad."""
    from houdini_engine.formats import pcf2000_manager as PM
    P = _p7()
    raw = _exe()
    cal = P._calendario()
    revisados = 0
    for _pais, etiqueta, off, n in PM.DIVISIONS["2001"]:
        plazas = cal.get(off)
        if not plazas:
            continue
        assert len(plazas) == n, f"«{etiqueta}»: {len(plazas)} plazas de calendario para {n}"
        for i in range(n):
            esperado = struct.unpack_from("<H", raw, off + i * 2)[0]
            for co in plazas[i]:
                assert struct.unpack_from("<H", raw, co)[0] == esperado, (
                    f"«{etiqueta}» plaza {i}: el offset {co} no lleva el equipo de esa plaza")
                revisados += 1
    assert revisados > 3000, f"solo se han comprobado {revisados} offsets"


def test_cambiar_una_plaza_cambia_sus_partidos():
    P = _p7()
    raw = _exe()
    b = bytearray(raw)
    cal = P._calendario()[BUNDESLIGA1]
    antes = [struct.unpack_from("<H", b, BUNDESLIGA1 + i * 2)[0] for i in range(18)]
    nuevos = antes[::-1]                       # cada plaza recibe otro equipo
    for i, c in enumerate(nuevos):
        P._pon_plaza(b, BUNDESLIGA1, i, c)
    for i in range(18):
        assert struct.unpack_from("<H", b, BUNDESLIGA1 + i * 2)[0] == nuevos[i]
        for co in cal[i]:
            assert struct.unpack_from("<H", b, co)[0] == nuevos[i], "partido sin actualizar"


def test_no_se_escribe_NI_UN_BYTE_fuera_de_la_liga_y_su_calendario():
    """El guardarraíl de verdad: son offsets sueltos repartidos por el código del ejecutable,
    así que una escritura de más no da un error, corrompe el programa."""
    P = _p7()
    raw = _exe()
    b = bytearray(raw)
    cal = P._calendario()[BUNDESLIGA1]
    antes = [struct.unpack_from("<H", b, BUNDESLIGA1 + i * 2)[0] for i in range(18)]
    for i, c in enumerate(antes[::-1]):
        P._pon_plaza(b, BUNDESLIGA1, i, c)
    permitido = set()
    for i in range(18):
        permitido.update((BUNDESLIGA1 + i * 2, BUNDESLIGA1 + i * 2 + 1))
        for co in cal[i]:
            permitido.update((co, co + 1))
    fuera = [i for i in range(len(raw)) if b[i] != raw[i] and i not in permitido]
    assert not fuera, f"{len(fuera)} bytes escritos fuera de sitio: {fuera[:5]}"


def test_no_toca_el_calendario_si_la_plaza_no_casa():
    """Un build distinto, o una liga ya tocada a mano: el offset no lleva lo que creemos y no
    se escribe. Vale más dejar el calendario viejo que romper el ejecutable."""
    P = _p7()
    raw = _exe()
    b = bytearray(raw)
    cal = P._calendario()[BUNDESLIGA1]
    # se ensucia el primer partido de la plaza 0: ya no coincide con su plaza
    struct.pack_into("<H", b, cal[0][0], 1234)
    P._pon_plaza(b, BUNDESLIGA1, 0, 4321)
    assert struct.unpack_from("<H", b, BUNDESLIGA1)[0] == 4321, "la plaza sí se escribe"
    assert struct.unpack_from("<H", b, cal[0][0])[0] == 1234, "no debía tocar ese partido"
    # los demás partidos de esa plaza sí, porque esos sí casaban
    assert struct.unpack_from("<H", b, cal[0][1])[0] == 4321


@pytest.mark.parametrize("base,n", [(7567252, 20), (7549760, 18), (7549796, 18)])
def test_mapa_propio_cambia_partidos_y_nada_mas(base, n):
    """Argentina y Serie C1: al dar la vuelta a la tabla, cada partido lleva el club nuevo de su plaza y no se escribe
    ni un byte fuera de la tabla y de su calendario."""
    P = _p7()
    raw = _exe()
    b = bytearray(raw)
    cal = P._calendario()[base]
    antes = [struct.unpack_from("<H", b, base + i * 2)[0] for i in range(n)]
    for i, c in enumerate(antes[::-1]):
        P._pon_plaza(b, base, i, c)
    permitido = set()
    for i in range(n):
        permitido.update((base + i * 2, base + i * 2 + 1))
        for co in cal[i]:
            assert struct.unpack_from("<H", b, co)[0] == antes[::-1][i], "partido sin actualizar"
            permitido.update((co, co + 1))
    assert not [i for i in range(len(raw)) if b[i] != raw[i] and i not in permitido]
