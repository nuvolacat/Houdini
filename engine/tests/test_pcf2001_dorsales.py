"""Dorsales hasta el 99 (PCF 2001)."""
import subprocess
import tempfile
import os
from pathlib import Path

import pytest

from houdini_engine.formats import pcf2001_ajustes as AJ
from houdini_engine.formats.pcf2001_ajustes import dorsales as D, liga_nueva as LN

EXE = Path(os.environ.get("HOUDINI_GAMEDATA") or Path(__file__).resolve().parents[2] / "gamedata") / "PCF2001" / "manager.exe"
pytestmark = pytest.mark.skipif(not EXE.exists(), reason="sin el manager.exe de PCF 2001")


@pytest.fixture(scope="module")
def exe():
    return EXE.read_bytes()


def _dis(b: bytes, va: int) -> str:
    with tempfile.NamedTemporaryFile(delete=False) as t:
        t.write(b)
    try:
        asm = subprocess.run(["objdump", "-D", "-b", "binary", "-m", "i386", "-M", "intel", f"--adjust-vma={va:#x}",
                              t.name], capture_output=True, text=True).stdout
    except FileNotFoundError:
        pytest.skip("sin objdump")
    if not asm.strip():
        pytest.skip("sin el objdump de GNU binutils")
    return asm


def test_de_fabrica_apagado(exe):
    assert D.estado(exe) == "fabrica"
    (c,) = D.campos(exe)
    assert c["valor"] is False and c["fabrica"] is False
    assert D.aplicar(exe, {}) == exe
    assert D.aplicar(exe, {"activo": False}) == exe


def test_encendido_solo_toca_los_sitios(exe):
    n = D.aplicar(exe, {"activo": True})
    assert len(n) == len(exe) and D.estado(n) == "puesto"
    zonas = [(va - 0x400000, len(b)) for va, _a, b in D.SITIOS]
    m = bytearray(n)
    for o, k in zonas:
        m[o:o + k] = exe[o:o + k]
    assert bytes(m) == exe                       # fuera de los sitios, nada cambia
    assert D.aplicar(n, {"activo": True}) == n   # idempotente
    assert D.aplicar(n, {"activo": False}) == exe
    (c,) = D.campos(n)
    assert c["valor"] is True


def test_instrucciones(exe):
    n = D.aplicar(exe, {"activo": True})
    esperado = {0x431FBC: "push   0x15074", 0x43205A: "push   0x63", 0x43205C: "lea    eax,[esi+0xba68]",
                0x432506: "push   0x63", 0x432508: "lea    ecx,[edi+0xba68]", 0x9E075F: "push   0x63",
                0x9E076C: "add    eax,0xba68", 0x432969: "lea    ebp,[esi+0xba68]", 0x432A20: "cmp    ecx,0x63",
                0x432A4E: "cmp    eax,0x63", 0x432A5B: "mov    eax,DWORD PTR [esi+edx*4+0xbae8]",
                0x432A65: "lea    ecx,[esi+edx*4+0xba68]", 0x432BA2: "lea    ecx,[esi+ecx*4+0xb8e4]",
                0x432C22: "lea    ecx,[esi+edx*4+0xb8e4]", 0x432C6B: "lea    ecx,[esi+ecx*4+0xb8e4]",
                0x432CB9: "cmp    eax,0x63", 0x432CCC: "mov    edx,DWORD PTR [esi+ecx*4+0xbae8]",
                0x432CD3: "lea    ecx,[esi+ecx*4+0xba68]", 0x4BECFC: "cmp    eax,0x63"}
    assert set(esperado) | {0xA6D9B0, 0xA6D9C0} == {va for va, _a, _b in D.SITIOS}
    for va in (0xA6D9B0, 0xA6D9C0):                           # mapa de mensajes: (1|5, 0x12C, último, función)
        o = va - 0x400000
        assert int.from_bytes(n[o:o + 4], "little") == 0x12B + 99 and int.from_bytes(n[o - 4:o], "little") == 0x12C
    for va, txt in esperado.items():
        o = va - 0x400000
        k = next(len(b) for v, _a, b in D.SITIOS if v == va)
        assert txt in _dis(n[o:o + k], va), hex(va)


def test_con_los_demas_ajustes(exe):
    n = AJ.aplicar(exe, {"dorsales": {"activo": True}, "comunitarios_liga": {"ESPANA": [3]},
                         "liga_nueva": {"activa": True, "equipos": list(range(751, 760)) + list(LN.RELLENO)}})
    assert LN.SECCION in n
    assert D.estado(n) == "puesto"
    claves = [m["clave"] for m in AJ.info(n)]
    assert "dorsales" in claves and claves.index("dorsales") < claves.index("liga_nueva")


def test_otro_exe_no_se_toca(exe):
    b = bytearray(exe)
    b[0x4BECFC - 0x400000 + 2] = 0x40
    assert D.estado(bytes(b)) == "incompatible" and D.campos(bytes(b)) is None
    with pytest.raises(AJ.ErrorExe):
        D.aplicar(bytes(b), {"activo": True})
