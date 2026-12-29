"""Cambios por partido: cuántas sustituciones puede hacer cada equipo (3 de fábrica).

Cada partido guarda los cambios disponibles de cada equipo en [ficha+0x20] y [ficha+0x28]:
  · `_DEF`: valor inicial al crear el partido (`mov ecx, 3`);
  · `_SA`/`_SB`: lectura de esos dos campos al cargar una partida. Para otro número se cambian por
    un `call` a un trocito de código que pone el número elegido; los trocitos (`_CA`, `_CB`) van
    en huecos de relleno de 8 NOPs del propio código. Con el valor de fábrica todo vuelve a como
    estaba, byte a byte.
"""
from __future__ import annotations

from .pe import ErrorExe, Exe, rel32

CLAVE = "cambios"
TITULO = "Cambios por partido"
DESCRIPCION = "Cuántos cambios puede hacer cada equipo en un partido."

_DEF, _SA, _SB, _CA, _CB = 0x5B6F8C, 0x5B6AC3, 0x5B6AEB, 0x5B74F1, 0x5B59A7
FABRICA, MAX = 3, 11
_ORIG_A = bytes([0x8B, 0x02, 0x89, 0x43, 0x20])
_ORIG_B = bytes([0x8B, 0x08, 0x89, 0x4B, 0x28])
_NOPS = bytes([0x90] * 8)


def _sitio(c: Exe, s: int, orig: bytes, cueva: int, campo: int):
    if c.tiene(s, orig) and c.tiene(cueva, _NOPS):
        return ("orig", None)
    if c.llama_a(s, cueva) and c.tiene(cueva, [0xC7, 0x43, campo, None, 0, 0, 0, 0xC3]):
        return ("parche", c.u8(cueva + 3))
    return None


def _lee(c: Exe):
    if not c.tiene(_DEF - 1, [0xB9, None, 0, 0, 0]):
        return None
    a, b = _sitio(c, _SA, _ORIG_A, _CA, 0x20), _sitio(c, _SB, _ORIG_B, _CB, 0x28)
    if not a or not b:
        return None
    return c.u8(_DEF)


def campos(mb: bytes) -> list[dict] | None:
    v = _lee(Exe(mb))
    if v is None:
        return None
    return [{"clave": "n", "tipo": "int", "label": "Cambios por partido", "valor": v,
             "fabrica": FABRICA, "min": 1, "max": MAX,
             "help": "Sustituciones que puede hacer cada equipo en un partido."}]


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    if _lee(c) is None:
        raise ErrorExe("Cambios por partido: no se reconoce el código en este ejecutable.")
    if "n" not in valores:
        return c.bytes()
    n = int(round(valores["n"]))
    if not 1 <= n <= MAX:
        raise ErrorExe(f"Cambios por partido: valor entre 1 y {MAX}.")
    if n == FABRICA:
        c.escribe(_DEF, [FABRICA])
        c.escribe(_SA, _ORIG_A)
        c.escribe(_SB, _ORIG_B)
        c.escribe(_CA, _NOPS)
        c.escribe(_CB, _NOPS)
    else:
        c.escribe(_DEF, [n])
        c.escribe(_CA, [0xC7, 0x43, 0x20, n, 0, 0, 0, 0xC3])
        c.escribe(_CB, [0xC7, 0x43, 0x28, n, 0, 0, 0, 0xC3])
        c.escribe(_SA, b"\xE8" + rel32(_SA, _CA))
        c.escribe(_SB, b"\xE8" + rel32(_SB, _CB))
    return c.bytes()
