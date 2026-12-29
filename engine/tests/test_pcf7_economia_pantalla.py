"""Economía de PCF 7: casilla «Multiplicar también el precio mostrado en pantalla» y comprobación al escribir.

La desviación del precio en pantalla solo existe en ejecutables que ya la traen (0x4383B6 y dos cuevas a las que
saltan 0x43B709/0x43B799); aquí se monta sobre el MANAGER.EXE de fábrica para probarla.
"""
import os
import struct
from pathlib import Path

import pytest

from houdini_engine.formats.pcf7_ajustes import economia as EC
from houdini_engine.formats.pcf7_ajustes.pe import ErrorExe

_CANDIDATOS = [Path(__file__).resolve().parents[2] / "gamedata" / "FUTBOL7" / "MANAGER.EXE",
               Path(os.environ.get("HOUDINI_GAMEDATA") or "gamedata") / "FUTBOL7" / "MANAGER.EXE"]
_CUEVAS = (0x82AF00, 0x82AF10)


@pytest.fixture(scope="module")
def exe():
    for p in _CANDIDATOS:
        if p.exists():
            return p.read_bytes()
    pytest.skip("sin gamedata de PCF7")


def _con_pantalla(mb: bytes, n: int = 3) -> bytes:
    b = bytearray(mb)
    o = EC._DISP_G1 - 0x400000
    b[o:o + 4] = bytes([0x8D, 0x04, 0x40, 0xC3]) if n == 3 else bytes([0x6B, 0xC0, n, 0xC3])
    for h, cv in zip(EC._DISP_SALTOS, _CUEVAS):
        cod = (bytes([0x8D, 0x14, 0x40]) if n == 3 else bytes([0x6B, 0xD0, n])) + bytes([0x89, 0x54, 0x24, 0x04, 0x57, 0xE9])
        cod += struct.pack("<i", (h + 5) - (cv + len(cod) + 4))
        b[cv - 0x400000:cv - 0x400000 + len(cod)] = cod
        b[h - 0x400000:h - 0x400000 + 5] = b"\xe9" + struct.pack("<i", cv - (h + 5))
    return bytes(b)


def _campo(mb, clave):
    return next(c for c in EC.campos(mb) if c["clave"] == clave)


def test_de_fabrica_la_casilla_sale_apagada_y_a_x1(exe):
    c = _campo(exe, "disp")
    assert c["valor"] is False and c["fabrica"] is False and "(ahora ×1)" in c["label"]


def test_de_fabrica_sin_marcar_no_toca_la_pantalla(exe):
    n = EC.aplicar(exe, {"ent": 4})
    assert EC._lee(EC.Exe(n))["disp"] is None
    assert n == EC.aplicar(exe, {"ent": 4, "disp": False})
    # solo cambia el float de las entradas (y sus dos punteros)
    dif = [i for i in range(len(exe)) if exe[i] != n[i]]
    assert all(0x82A8F2 <= i + 0x400000 < 0x82B000 or EC._ENT_P1 <= i + 0x400000 < EC._ENT_P1 + 4
               or EC._ENT_P2 <= i + 0x400000 < EC._ENT_P2 + 4 for i in dif)


def test_de_fabrica_sin_cambios_queda_identico(exe):
    assert EC.aplicar(exe, {"ent": 1, "disp": False}) == exe
    assert EC.aplicar(exe, {"ent": 1, "disp": True}) == exe      # ×1: no hace falta desviar nada


def test_de_fabrica_marcada_multiplica_la_pantalla(exe):
    n = EC.aplicar(exe, {"ent": 4, "disp": True})
    r = EC._lee(EC.Exe(n))
    assert r["ent"]["n"] == 4 and r["disp"]["n"] == 4
    assert "(ahora ×4)" in _campo(n, "disp")["label"]
    for a, _reg in r["disp"]["sitios"][1:]:
        for ini, tam in EC._RESERVADOS:
            assert not ini <= a < ini + tam
    # y se puede volver a editar: ahora ya trae la desviación, se cambia el N
    n2 = EC.aplicar(n, {"ent": 6, "disp": True})
    assert EC._lee(EC.Exe(n2))["disp"]["n"] == 6


def test_de_fabrica_con_euromanager_marcada(exe):
    from houdini_engine.formats import pcf7_estructura as E
    b = E.euromanager_rfef(E.rfef_escribe(exe))
    n = EC.aplicar(b, {"ent": 4, "val": 3, "disp": True})
    r = EC._lee(EC.Exe(n))
    assert r["disp"]["n"] == 4 and r["val"]["n"] == 3 and r["ent"]["n"] == 4
    assert n[E.EURO_CUEVA - 0x400000:E.EURO_CUEVA - 0x400000 + E.EURO_CUEVA_TAM] == \
        b[E.EURO_CUEVA - 0x400000:E.EURO_CUEVA - 0x400000 + E.EURO_CUEVA_TAM]
    for a, _reg in r["disp"]["sitios"][1:]:
        for ini, tam in EC._RESERVADOS:
            assert not ini <= a < ini + tam


def test_casilla_apagada_y_con_el_multiplicador_actual(exe):
    mb = _con_pantalla(exe)
    c = _campo(mb, "disp")
    assert c["valor"] is False and c["fabrica"] is False
    assert "(ahora ×3)" in c["label"]
    assert "(ahora ×5)" in _campo(_con_pantalla(exe, 5), "disp")["label"]


def test_sin_marcar_no_toca_la_pantalla(exe):
    mb = _con_pantalla(exe)
    n = EC.aplicar(mb, {"ent": 4})
    assert EC._lee(EC.Exe(n))["ent"]["n"] == 4
    assert EC._lee(EC.Exe(n))["disp"]["n"] == 3


def test_marcada_multiplica_la_pantalla(exe):
    mb = _con_pantalla(exe)
    n = EC.aplicar(mb, {"ent": 4, "disp": True})
    r = EC._lee(EC.Exe(n))
    assert r["ent"]["n"] == 4 and r["disp"]["n"] == 4
    assert "(ahora ×4)" in _campo(n, "disp")["label"]


def test_si_no_queda_aplicado_no_se_guarda(exe, monkeypatch):
    mb = _con_pantalla(exe)
    real = EC.Exe.escribe

    def falla(self, va, datos):          # simula una escritura que no llega a las cuevas del precio
        if va in _CUEVAS:
            return
        return real(self, va, datos)
    monkeypatch.setattr(EC.Exe, "escribe", falla)
    with pytest.raises(ErrorExe, match="no ha quedado aplicado"):
        EC.aplicar(mb, {"ent": 4, "disp": True})


def test_valores_normales_pasan_la_comprobacion(exe):
    n = EC.aplicar(exe, {"tv": 510, "dur": 3, "val": 10, "ent": 2})
    r = EC._lee(EC.Exe(n))
    assert (r["tv"]["k"], r["dur"]["n"], r["val"]["n"], r["ent"]["n"]) == (510, 3, 10, 2)


def test_reservados_coinciden_con_la_estructura():
    from houdini_engine.formats import pcf7_estructura as E
    assert (E.EURO_ANCHO_CUEVA, E.EURO_ANCHO_TAM) in EC._RESERVADOS
    assert (E.EURO_CUEVA, E.EURO_CUEVA_TAM) in EC._RESERVADOS


def test_el_float_de_entradas_no_cae_en_el_bloque_del_euromanager(exe):
    """Con la 1ª RFEF y el Euromanager arreglado, sus textos acaban a mitad de su bloque (0x82AF80, 64 bytes):
    el float de las entradas va detrás del bloque, no pegado a los textos, para que si crecen no lo pisen."""
    from houdini_engine.formats import pcf7_estructura as E
    if not hasattr(E, "rfef_escribe"):
        pytest.skip("sin 1ª RFEF")
    b = E.euromanager_rfef(E.rfef_escribe(exe))
    n = EC.aplicar(b, {"ent": 4})
    c = EC.Exe(n)
    p = c.u32(EC._ENT_P1)
    assert p == c.u32(EC._ENT_P2)
    for ini, tam in EC._RESERVADOS:
        assert not ini <= p < ini + tam, hex(p)
    assert n[E.EURO_CUEVA - 0x400000:E.EURO_CUEVA - 0x400000 + E.EURO_CUEVA_TAM] == \
        b[E.EURO_CUEVA - 0x400000:E.EURO_CUEVA - 0x400000 + E.EURO_CUEVA_TAM]
