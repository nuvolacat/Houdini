"""Pantalla de elegir equipo del Euromanager con la 1.ª RFEF (2.ª B a 2 grupos): arreglo propio de Houdini."""
import os
import struct
import subprocess
import tempfile
from pathlib import Path

import pytest

from houdini_engine.formats import pcf7_estructura as E

_CANDIDATOS = [Path(__file__).resolve().parents[2] / "gamedata" / "FUTBOL7" / "MANAGER.EXE",
               Path(os.environ.get("HOUDINI_GAMEDATA") or "gamedata") / "FUTBOL7" / "MANAGER.EXE"]


@pytest.fixture(scope="module")
def exe():
    for p in _CANDIDATOS:
        if p.exists():
            return p.read_bytes()
    pytest.skip("sin gamedata de PCF7")


def _rotulo(mb, hueco):
    p = struct.unpack_from("<I", mb, E.EURO_ROTULOS - 0x400000 + 4 * hueco)[0] - 0x400000
    return mb[p:mb.index(b"\0", p)]


def test_original(exe):
    assert E.euromanager_estado(exe) == "original"
    assert [_rotulo(exe, h) for h in (8, 9, 10, 11)] == [b"2B I", b"2B II", b"2B III", b"2B IV"]


def test_arreglo(exe):
    n = E.euromanager_rfef(E.rfef_escribe(exe))
    assert E.euromanager_estado(n) == "arreglado"
    assert E.rfef_estado(n) == "modificado"              # no estorba al parche de la 1.ª RFEF
    assert E.euromanager_rfef(n) == n                    # idempotente
    assert [_rotulo(n, h) for h in (8, 9)] == [b"1\xaaRFEF I", b"1\xaaRFEF II"]
    assert [_rotulo(n, h) for h in (10, 11, 12)] == [b"2B III", b"2B IV", b"Premier"]
    # solo cambian el salto, la cueva, los 2 punteros de rótulo y el VirtualSize de .text
    distintos = [i for i in range(len(exe)) if exe[i] != n[i]]
    r = E.rfef_escribe(exe)
    propios = [i for i in distintos if r[i] == exe[i]]
    zonas = [(E.EURO_SALTO - 0x400000, 6), (E.EURO_CUEVA - 0x400000, E.EURO_CUEVA_TAM),
             (E.EURO_ROTULOS - 0x400000 + 32, 8),
             (E.EURO_ANCHO_SALTO - 0x400000, 6), (E.EURO_ANCHO_CUEVA - 0x400000, E.EURO_ANCHO_TAM)]
    zonas += [(va - 0x400000, 4) for va, _, _ in E.EURO_ANCHO_IMM]
    fuera = [i for i in propios if not any(a <= i < a + t for a, t in zonas)]
    assert len(fuera) <= 4 and all(i < 0x400 for i in fuera)   # la cabecera (VirtualSize)


def test_codigo_desensamblado(exe):
    n = E.euromanager_rfef(exe)
    o = E.EURO_SALTO - 0x400000
    assert n[o] == 0xE9 and struct.unpack_from("<i", n, o + 1)[0] == E.EURO_CUEVA - (E.EURO_SALTO + 5)
    c = E.EURO_CUEVA - 0x400000
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(n[c:c + 33])
    try:
        asm = subprocess.run(["objdump", "-D", "-b", "binary", "-m", "i386", "-M", "intel",
                              f"--adjust-vma={E.EURO_CUEVA:#x}", f.name], capture_output=True, text=True).stdout
    except FileNotFoundError:
        pytest.skip("sin objdump")
    if not asm.strip():
        pytest.skip("sin el objdump de GNU binutils")
    for linea in ("cmp    DWORD PTR [ebx+0x2864],0x16", "cmp    eax,0x2", "add    ebp,0x4", "add    ebp,eax",
                  "mov    DWORD PTR [esp+0x10],ecx", "jmp    0x49745c"):
        assert linea in asm


def test_otro_exe_no_se_toca():
    with pytest.raises(ValueError):
        E.euromanager_rfef(b"MZ" + b"\0" * 5000)


def test_convive_con_los_ajustes_de_cueva(exe):
    from houdini_engine.formats import pcf7_ajustes as AJ
    base = E.euromanager_rfef(E.rfef_escribe(exe))
    n = AJ.aplicar(base, {"economia": {"val": 3, "ent": 4}})
    c = E.EURO_CUEVA - 0x400000
    assert n[c:c + E.EURO_CUEVA_TAM] == base[c:c + E.EURO_CUEVA_TAM]   # la cueva sigue intacta
    assert E.euromanager_estado(n) == "arreglado"
    assert n != base


def test_botones_anchos(exe):
    """Los dos grupos de la 2.ª B ocupan dos filas enteras, como Primera y Segunda (93 de ancho = fondo ancho)."""
    n = E.euromanager_rfef(E.rfef_escribe(exe))
    imm = lambda mb, va: struct.unpack_from("<I", mb, va - 0x400000)[0]
    assert [imm(exe, va) for va, _, _ in E.EURO_ANCHO_IMM] == [0x101, 0xFD, 0x12D]
    assert [imm(n, va) for va, _, _ in E.EURO_ANCHO_IMM] == [0x12E, 0xD1, 0x12E]
    # hueco 8: (209,104)-(302,129); hueco 9: (209,124)-(302,149); Primera/Segunda miden 302-209 = 93
    assert 0x12E - 0xD1 == 93
    o = E.EURO_ANCHO_SALTO - 0x400000
    assert n[o] == 0xE8 and n[o + 5] == 0x90
    assert struct.unpack_from("<i", n, o + 1)[0] == E.EURO_ANCHO_CUEVA - (E.EURO_ANCHO_SALTO + 5)
    c = E.EURO_ANCHO_CUEVA - 0x400000
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(n[c:c + 21])
    try:
        asm = subprocess.run(["objdump", "-D", "-b", "binary", "-m", "i386", "-M", "intel",
                              f"--adjust-vma={E.EURO_ANCHO_CUEVA:#x}", f.name], capture_output=True, text=True).stdout
    except FileNotFoundError:
        pytest.skip("sin objdump")
    if not asm.strip():
        pytest.skip("sin el objdump de GNU binutils")
    for linea in ("mov    DWORD PTR ds:0x8bf424,0x7c", "mov    DWORD PTR ds:0x8bf42c,0x95", "ret"):
        assert linea in asm


def test_huecos_libres_en_el_original(exe):
    c = E.EURO_ANCHO_CUEVA - 0x400000
    assert not any(exe[c:c + E.EURO_ANCHO_TAM])
    assert exe[E.EURO_ANCHO_SALTO - 0x400000:E.EURO_ANCHO_SALTO - 0x400000 + 6] == E.EURO_ANCHO_SALTO_BYTES


def test_arreglo_viejo_sin_anchos_se_completa(exe):
    """Un MANAGER.EXE con el arreglo de la 1.26.1226.1016 (sin botones anchos) se reconoce y se completa."""
    n = bytearray(E.euromanager_rfef(E.rfef_escribe(exe)))
    o = E.EURO_ANCHO_SALTO - 0x400000
    n[o:o + 6] = E.EURO_ANCHO_SALTO_BYTES
    c = E.EURO_ANCHO_CUEVA - 0x400000
    n[c:c + E.EURO_ANCHO_TAM] = bytes(E.EURO_ANCHO_TAM)
    for va, viejo, _ in E.EURO_ANCHO_IMM:
        struct.pack_into("<I", n, va - 0x400000, viejo)
    assert E.euromanager_estado(bytes(n)) == "sin_ancho"
    m = E.euromanager_rfef(bytes(n))
    assert E.euromanager_estado(m) == "arreglado"
    assert m == E.euromanager_rfef(E.rfef_escribe(exe))


def test_convive_con_todos_los_ajustes_de_cueva(exe):
    from houdini_engine.formats import pcf7_ajustes as AJ
    base = E.euromanager_rfef(E.rfef_escribe(exe))
    n = AJ.aplicar(base, {"economia": {"val": 3, "ent": 4}, "progreso": {}, "retirada": {}})
    c = E.EURO_ANCHO_CUEVA - 0x400000
    assert n[c:c + E.EURO_ANCHO_TAM] == base[c:c + E.EURO_ANCHO_TAM]
    assert E.euromanager_estado(n) == "arreglado"
