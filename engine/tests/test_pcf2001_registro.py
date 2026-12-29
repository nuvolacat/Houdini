"""Registro de las ligas clonadas en PCF 2001 (en desarrollo): desvíos de la fábrica, las listas y el país activable."""
import os
import struct
import sys

import pytest

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(RAIZ, "engine"))
MANAGER = os.path.join(os.environ.get("HOUDINI_GAMEDATA") or os.path.join(RAIZ, "gamedata"), "PCF2001", "manager.exe")

from houdini_engine.formats.pcf2001_ligas import clonador as C  # noqa: E402
from houdini_engine.formats.pcf2001_ligas import registro as R  # noqa: E402

IDS = {1018: 1027, 1019: 1028}


@pytest.fixture(scope="module")
def exe():
    if not os.path.exists(MANAGER):
        pytest.skip("sin el manager.exe de PCF2001")
    with open(MANAGER, "rb") as f:
        return f.read()


@pytest.fixture(scope="module")
def reg(exe):
    return R.registra(exe, 50, IDS)


def _rel(d, va):
    return va + 5 + struct.unpack_from("<i", d, C._off(d, va) + 1)[0]


def test_desvios(exe, reg):
    n, c = reg
    assert n[C._off(n, R.FABRICA)] == 0xE9 and _rel(n, R.FABRICA) == c.registro["fabrica"]
    assert n[C._off(n, R.ACTIVABLE)] == 0xE9 and _rel(n, R.ACTIVABLE) == c.registro["activable"]
    assert len(c.registro["listas"]) == 2
    for va in c.registro["listas"]:
        assert _rel(exe, va) == R.ADD and _rel(n, va) == c.registro["anade"]


def test_solo_cambia_lo_previsto(exe, reg):
    """Fuera de la cabecera PE y de los tres desvíos, el exe original queda igual."""
    n, c = reg
    tocado = set(range(C._off(exe, R.FABRICA), C._off(exe, R.FABRICA) + 21))
    tocado |= set(range(C._off(exe, R.ACTIVABLE), C._off(exe, R.ACTIVABLE) + 8))
    for va in c.registro["listas"]:
        tocado |= set(range(C._off(exe, va) + 1, C._off(exe, va) + 5))
    for va in c.registro["cargas"]:
        tocado |= set(range(C._off(exe, va), C._off(exe, va) + 6))
    tocado |= set(range(C._off(exe, R.DIVISION_FIN), C._off(exe, R.DIVISION_FIN) + 8))
    tocado |= set(range(C._off(exe, R.BANDERA), C._off(exe, R.BANDERA) + 8))
    for va, orig, _k in R.SELECTOR_DIR + R.SELECTOR_CUENTA:
        tocado |= set(range(C._off(exe, va), C._off(exe, va) + len(orig) // 2))
    for va, orig, *_r in R.ESPECIALES:
        tocado |= set(range(C._off(exe, va), C._off(exe, va) + len(orig) // 2))
    for va in R.SELECTOR_MAPAS:
        tocado |= set(range(C._off(exe, va) + 8, C._off(exe, va) + 12))
    dif = [i for i in range(0x400, len(exe)) if exe[i] != n[i] and i not in tocado]
    assert dif == []


def test_fabrica_reparte_ids(reg):
    """El código de la fábrica compara con cada ID nuevo y salta a la copia de su caso tras los inicializadores."""
    n, c = reg
    o = C._off(n, c.registro["fabrica"])
    codigo = n[o:o + 0x80]
    for lid, nuevo in IDS.items():
        assert b"\x3d" + struct.pack("<I", nuevo - 1000) in codigo
    destinos = {c.registro["fabrica"] + k + 5 + struct.unpack_from("<i", codigo, k + 1)[0]
                for k in range(len(codigo) - 5) if codigo[k] == 0xE9}
    assert {c.casos[lid] for lid in IDS} <= destinos
    assert c.registro["bandera"] >= c.extra


def test_ids_fuera_de_rango(exe):
    with pytest.raises(ValueError):
        R.registra(exe, 50, {1018: 1020, 1019: 1028})


def test_no_dos_veces(reg):
    n, _c = reg
    with pytest.raises(ValueError):
        R.registra(n, 50, IDS)


def test_copia_sigue_equivalente(exe, reg):
    n, c = reg
    assert C.verifica(exe, n, c) == []


def test_cargas_del_id_traducen(exe, reg):
    """Las 42 cargas del ID de liga van a un trozo que lee igual que el original y traduce 1027→1018 y 1028→1019."""
    n, c = reg
    pl = C.plan()
    assert len(pl["cargas_id"]) == 44
    for x in pl["cargas_id"]:
        o = C._off(n, x["en"])
        assert n[o] == 0xE8 and n[o + 5] == 0x90
        trozo = c.registro["cargas"][x["en"]]
        assert _rel(n, x["en"]) == trozo
        ot = C._off(n, trozo)
        assert n[ot:ot + 6].hex() == x["bytes"]                       # la misma carga
        cuerpo = n[ot:ot + 40]
        for lid, nuevo in IDS.items():
            assert struct.pack("<I", nuevo) in cuerpo and struct.pack("<I", lid) in cuerpo


def test_especiales(exe, reg):
    n, c = reg
    for va, orig, antes, despues in R.ESPECIALES:
        assert exe[C._off(exe, va):C._off(exe, va) + len(orig) // 2].hex() == orig
        assert _rel(n, va) == c.registro["especiales"][va]
        ot = C._off(n, c.registro["especiales"][va])
        assert n[ot:ot + len(antes) // 2].hex() == antes


def test_division_del_pais_nuevo(exe, reg):
    n, c = reg
    assert exe[C._off(exe, R.DIVISION_FIN):C._off(exe, R.DIVISION_FIN) + 8].hex() == R.DIVISION_FIN_BYTES
    assert exe[C._off(exe, R.DIVISION_PLANTILLA) - 4:C._off(exe, R.DIVISION_PLANTILLA)] == bytes.fromhex("3c2f7524")
    assert _rel(n, R.DIVISION_FIN) == c.registro["division"]
    o = C._off(n, c.registro["division"])
    assert n[o + 8:o + 10] == bytes([0x3C, 50])


def test_selector_de_pais(exe, reg):
    n, c = reg
    t = c.registro["selector"]
    assert struct.unpack_from("<11I", n, C._off(n, t)) == R.SELECTOR_PAISES + (50,)
    for va, orig, k in R.SELECTOR_DIR:
        viejo = struct.unpack_from("<I", exe, C._off(exe, va) + k)[0]
        fin = 4 if viejo == R.SELECTOR_TABLA + 40 else 0
        assert struct.unpack_from("<I", n, C._off(n, va) + k)[0] == t + viejo - R.SELECTOR_TABLA + fin
    for va, orig, k in R.SELECTOR_CUENTA:
        assert n[C._off(n, va) + k] == 11
    # el clic de la lista desplegable llega también al control del país nuevo (0x1195 + 10)
    o = C._off(n, R.SELECTOR_MAPA)
    assert struct.unpack_from("<4I", n, o) == (1, 0x1194, 0x119F, 0x473AF0)
    assert struct.unpack_from("<4I", exe, o) == (1, 0x1194, 0x119E, 0x473AF0)
    # y en las demás pantallas con la lista de países (Clasificación, Buscar equipo, Las competiciones...)
    assert len(set(R.SELECTOR_MAPAS)) == 16
    for va in R.SELECTOR_MAPAS:
        o = C._off(n, va)
        assert struct.unpack_from("<3I", exe, o) == (1, 0x1194, 0x119E)
        assert struct.unpack_from("<4I", n, o) == (1, 0x1194, 0x119F, struct.unpack_from("<I", exe, o + 12)[0])


def test_bandera_de_la_plantilla(exe, reg):
    n, c = reg
    assert exe[C._off(exe, R.BANDERA):C._off(exe, R.BANDERA) + 8].hex() == R.BANDERA_BYTES
    assert _rel(n, R.BANDERA) == c.registro["bandera"]
    o = C._off(n, c.registro["bandera"])
    assert n[o:o + 12] == bytes.fromhex("3d32000000" "7505" "b82f000000")


def test_comunitarios_del_pais_nuevo(exe, reg):
    """El método 50 de cada vtable nueva: el país nuevo no es extracomunitario; los demás, como en la plantilla."""
    n, c = reg
    assert len(c.registro["comunitario"]) == len(c.vtables) == 4
    for vn, (f, antes) in c.registro["comunitario"].items():
        assert struct.unpack_from("<I", n, C._off(n, vn + R.COMUNITARIO_CASILLA))[0] == f
        o = C._off(n, f)
        cod = n[o:o + 26]
        assert cod[:9] == bytes.fromhex("8b44240425ffff0000")
        assert cod[9] == 0x3D and struct.unpack_from("<I", cod, 10)[0] == 50
        assert cod[14:16] == b"\x0f\x85" and f + 20 + struct.unpack_from("<i", cod, 16)[0] == antes
        assert cod[20:25] == bytes.fromhex("31c0c20400")
        vo = [k for k, v in c.vtables.items() if v == vn][0]
        assert antes == struct.unpack_from("<I", exe, C._off(exe, vo + R.COMUNITARIO_CASILLA))[0]
