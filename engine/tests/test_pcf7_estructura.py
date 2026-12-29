"""Estructura de las ligas en el MANAGER.EXE de PCF7 (`formats/pcf7_estructura`): Serie A con 20 equipos y
2.ª B con dos grupos (1.ª RFEF).

Las REFERENCIAS (`tests/data/pcf7_estructura/*.json`) salen de ejecutar el código original del editor HTML de
PCF7 v7.9 que compartió la comunidad sobre el MANAGER.EXE de fábrica; aquí tiene que salir IDÉNTICO, byte a
byte. La Serie A original solo reconoce la rutina vieja con la Serie A de su autor, así que su referencia se
hizo sobre el de fábrica con esa rutina copiada encima: la rutina se reescribe entera, y el resultado es el
mismo que el nuestro sobre el de fábrica tal cual. Las referencias no van en el repositorio: sin ellas, esas dos pruebas se saltan.
"""
import json
import os
from pathlib import Path

import pytest

from houdini_engine.formats import pcf7_estructura as E
from houdini_engine.formats import pcf7_manager as PM

_RAIZ = Path(__file__).resolve().parents[2]
_CANDIDATOS = [_RAIZ / "gamedata" / "FUTBOL7" / "MANAGER.EXE",
               Path(os.environ.get("HOUDINI_GAMEDATA") or _RAIZ / "gamedata") / "FUTBOL7" / "MANAGER.EXE"]
DATOS = Path(__file__).parent / "data" / "pcf7_estructura"


def _referencia(nombre: str) -> dict:
    f = DATOS / nombre
    if not f.exists():
        pytest.skip(f"sin la referencia {nombre}")
    return json.loads(f.read_text())


def _exe() -> bytes:
    for p in _CANDIDATOS:
        if p.exists():
            return p.read_bytes()
    pytest.skip("sin gamedata de PCF7")


def _cambios(a: bytes, b: bytes) -> list:
    out, i = [], 0
    while i < len(a):
        if a[i] != b[i]:
            j = i
            while j < len(a) and a[j] != b[j]:
                j += 1
            out.append([i, j - i, b[i:j].hex()])   # (offset, nº de bytes, bytes nuevos)
            i = j
        else:
            i += 1
    return out


def test_serie_a_igual_que_el_original():
    mb = _exe()
    assert E.serie_a_estado(mb) == "original"           # el original decía «incompatible» con el de fábrica
    for caso in _referencia("seriea20.json")["casos"]:
        nuevo = E.serie_a_escribe(mb, caso["ids"])
        assert len(nuevo) == len(mb)
        assert _cambios(mb, nuevo) == caso["cambios"], caso["ids"]
        assert E.serie_a_estado(nuevo) == "modificado"
        assert E.serie_a_ids(nuevo) == caso["ids"]


def test_serie_a_con_cualquier_composicion():
    """Con otra Serie A ya escrita (rutina vieja con otros equipos) se sigue reconociendo."""
    mb = _exe()
    tablas = [(p, l, c) for p, l, c in PM.read_divisions(mb)]
    ita = [c for p, l, c in tablas if p == 36]
    otra = [(p, l, list(reversed(c)) if l == "Serie A" else c) for p, l, c in tablas]
    cambiado = PM.set_divisions(mb, otra)
    assert cambiado != mb and ita
    assert E.serie_a_estado(cambiado) == "original"


def test_serie_a_sigue_el_anio():
    mb = _exe()
    ids = [c for p, l, c in PM.read_divisions(mb) if l == "Serie A"][0] + [570, 571]
    nuevo = E.serie_a_escribe(mb, ids, anio=1999)
    import struct
    anios = {struct.unpack_from("<H", nuevo, E.T1_OFF + 8 * k + 4)[0] for k in range(190)}
    anios |= {struct.unpack_from("<H", nuevo, E.FECHAS2_OFF + 4 * i)[0] for i in range(19)}
    assert anios == {1999, 2000}
    assert E.serie_a_estado(nuevo) == "modificado"


def test_serie_a_rechaza_listas_malas():
    mb = _exe()
    with pytest.raises(ValueError):
        E.serie_a_escribe(mb, list(range(201, 220)))       # 19
    with pytest.raises(ValueError):
        E.serie_a_escribe(mb, [201] * 20)


def test_rfef_igual_que_el_original():
    mb = _exe()
    assert E.rfef_estado(mb) == "original"
    for caso in _referencia("rfef.json")["casos"]:
        nuevo = E.rfef_escribe(mb, caso["reserva"])
        assert _cambios(mb, nuevo) == caso["cambios"], caso["reserva"]
        assert E.rfef_estado(nuevo) == "modificado"


def test_divisiones_segun_la_estructura():
    mb = _exe()
    base = PM.DIVISIONS
    assert E.divisiones(mb, base) == list(base)
    ids = [c for p, l, c in PM.read_divisions(mb) if l == "Serie A"][0] + [570, 571]
    nuevo = E.rfef_escribe(E.serie_a_escribe(mb, ids))
    d = {(p, l): n for p, l, _o, n in E.divisiones(nuevo, base)}
    assert d[(36, "Serie A")] == 20
    assert d[(22, "1ª RFEF · Grupo I")] == 20 and d[(22, "1ª RFEF · Grupo II")] == 20
    assert (22, "Segunda B · Grupo III") not in d and (22, "Segunda B · Grupo IV") not in d


# ── reserva de la 2.ª B de 4 grupos  ──
def test_bolsa_2b_de_fabrica():
    """De fábrica son los cinco clubes españoles que no juegan ninguna liga: no hay nada que cambiar."""
    mb = _exe()
    assert E.bolsa_2b(mb) == [33, 45, 59, 153, 159]
    assert not set(E.bolsa_2b(mb)) & E.con_competicion_4_grupos(mb)
    espanoles = list(range(1, 183))
    assert E.bolsa_2b_escribe(mb, espanoles) == mb


def test_bolsa_2b_con_los_codigos_en_liga():
    """Un mod real: 33 y 153 juegan la 2.ª B y hay otros clubes libres (aquí 190-192). Los que juegan se cambian por libres
    (sin filiales), el que sigue libre se queda en su sitio y no se toca nada más del ejecutable."""
    mb = bytearray(_exe())
    g1, g4 = 0x49F254, 0x49F2CC
    E._wr(mb, g1, 33)
    E._wr(mb, g4, 153)
    mb = bytes(mb)
    comp = E.con_competicion_4_grupos(mb)
    espanoles = [c for c in range(1, 183) if c in comp] + [45, 59, 159, 190, 191, 192]
    nuevo = E.bolsa_2b_escribe(mb, espanoles, filiales={190})
    assert E.bolsa_2b(nuevo) == [191, 45, 59, 192, 159]
    assert [o for o in range(len(mb)) if mb[o] != nuevo[o]] == [E.BOLSA_2B[0], E.BOLSA_2B[3]]
    assert {33, 153} <= comp and not {45, 59, 159, 190, 191, 192} & comp


def test_bolsa_2b_sin_libres_deja_huecos():
    mb = bytearray(_exe())
    E._wr(mb, 0x49F254, 33)
    nuevo = E.bolsa_2b_escribe(bytes(mb), [33, 45, 59, 153, 159])
    assert E.bolsa_2b(nuevo) == [0, 45, 59, 153, 159]


def test_bolsa_2b_con_la_1a_rfef_no_toca():
    nuevo = E.rfef_escribe(_exe())
    assert E.bolsa_2b(nuevo) is None
    assert E.bolsa_2b_escribe(nuevo, list(range(1, 183))) == nuevo
