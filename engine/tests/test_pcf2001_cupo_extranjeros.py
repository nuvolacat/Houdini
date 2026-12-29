"""Cupo de extranjeros por liga (PCF 2001): «Comunitarios por liga» con la casilla `<LIGA>_extranjeros`."""
import subprocess
import tempfile
import os
from pathlib import Path

import pytest

from houdini_engine.formats import pcf2001_ajustes as AJ
from houdini_engine.formats.pcf2001_ajustes import comunitarios_liga as CL, extracomunitarios as EX

EXE = Path(os.environ.get("HOUDINI_GAMEDATA") or Path(__file__).resolve().parents[2] / "gamedata") / "PCF2001" / "manager.exe"
pytestmark = pytest.mark.skipif(not EXE.exists(), reason="sin el manager.exe de PCF 2001")


@pytest.fixture(scope="module")
def exe():
    return EXE.read_bytes()


def _funcion(mb, clave):
    vt = dict((k, v) for k, _n, v in CL.LIGAS)[clave][0]
    p = int.from_bytes(mb[CL._casilla(vt):CL._casilla(vt) + 4], "little")
    o = p - CL.ZONA_VA + CL.ZONA
    return p, mb[o:o + 64]


def test_de_fabrica_apagado(exe):
    c = {x["clave"]: x for x in CL.campos(exe)}
    assert all(c[f"{k}_extranjeros"]["valor"] is False for k, _n, _v in CL.LIGAS)
    assert CL.aplicar(exe, {"ESPANA_extranjeros": False}) == exe


def test_los_mods_de_antes_no_cambian(exe):
    # una excepción sin la casilla nueva: la función es la de siempre (la consulta general)
    n = CL.aplicar(exe, {"ESPANA": [3]})
    assert CL.estado(n) == {k: ({3} if k == "ESPANA" else set()) for k, _n, _v in CL.LIGAS}
    _p, f = _funcion(n, "ESPANA")
    assert b"\xE8" in f and CL._EXTRANJEROS not in f
    modos = {}
    CL.estado(n, modos)
    assert modos == {}


def test_cupo_de_extranjeros(exe):
    n = CL.aplicar(exe, {"PORTUGAL_extranjeros": True, "PORTUGAL": [10]})   # brasileños con doble nacionalidad
    modos = {}
    e = CL.estado(n, modos)
    assert modos == {"PORTUGAL": True} and e["PORTUGAL"] == {10}
    c = {x["clave"]: x["valor"] for x in CL.campos(n)}
    assert c["PORTUGAL_extranjeros"] is True and c["PORTUGAL"] == [10] and c["ESPANA_extranjeros"] is False
    p, f = _funcion(n, "PORTUGAL")
    with tempfile.NamedTemporaryFile(delete=False) as t:
        t.write(f[:45])
    try:
        asm = subprocess.run(["objdump", "-D", "-b", "binary", "-m", "i386", "-M", "intel", f"--adjust-vma={p:#x}",
                              t.name], capture_output=True, text=True).stdout
    except FileNotFoundError:
        pytest.skip("sin objdump")
    if not asm.strip():
        pytest.skip("sin el objdump de GNU binutils")
    for linea in ("cmp    eax,0x2f", "cmp    eax,0xa", "mov    eax,0x1", "ret    0x4", "xor    eax,eax"):
        assert linea in asm
    # apagarlo vuelve a la regla de siempre con las mismas excepciones
    m = CL.aplicar(n, {"PORTUGAL_extranjeros": False})
    modos = {}
    assert CL.estado(m, modos)["PORTUGAL"] == {10} and modos == {}
    # sin excepciones y sin la casilla, la liga vuelve a la función de fábrica
    assert CL.aplicar(n, {"PORTUGAL_extranjeros": False, "PORTUGAL": []}) == exe


def test_aviso_dice_extranjeros(exe):
    n = AJ.aplicar(exe, {"comunitarios_liga": {"ITALIA_extranjeros": True},
                         "extracomunitarios": {"ITALIA_plantilla": 5, "ESPANA_plantilla": 4}})
    assert b"No se permite contratar m\xe1s de 5 jugadores extranjeros." in n
    assert b"No se permite contratar m\xe1s de 4 jugadores extracomunitarios." in n
    assert EX.estado(n)["ITALIA"][0] == 5
