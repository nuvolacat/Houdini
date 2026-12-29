"""Límite de plantilla: máximo de jugadores que puede tener el jugador humano (30 de fábrica).

La acción de fichar del jugador (0x44BEB0) cuenta la plantilla (0x4D47B0) y, si hay N o más, enseña
el aviso de plantilla completa. Es el único sitio donde se comprueba ese número; la máquina tiene su
propio tope (ver `mercado`). Probado en el juego hasta 40.
"""
from __future__ import annotations

from .pe import ErrorExe, Exe

CLAVE = "plantilla"
TITULO = "Límite de plantilla"
DESCRIPCION = "Máximo de jugadores que puedes tener en la plantilla."

_CONTAR, _LLAMADA, _IMM = 0x4D47B0, 0x44BEC2, 0x44BEC9
FABRICA, MIN, MAX, PROBADO = 30, 16, 99, 40


def _lee(c: Exe) -> int | None:
    if not (c.llama_a(_LLAMADA, _CONTAR)
            and c.tiene(_LLAMADA + 5, [0x83, 0xF8, None, 0x0F, 0x83, 0xEC, 0x03, 0x00, 0x00])):
        return None
    return c.u8(_IMM)


def campos(mb: bytes) -> list[dict] | None:
    v = _lee(Exe(mb))
    if v is None:
        return None
    return [{"clave": "limite", "tipo": "int", "label": "Jugadores en la plantilla", "valor": v,
             "fabrica": FABRICA, "min": MIN, "max": MAX,
             "help": f"Cuando tu plantilla llega a este número, el juego no te deja fichar a nadie más. La "
                     f"máquina tiene su propio tope (en «Mercado»). Probado en el juego hasta {PROBADO}."}]


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    if _lee(c) is None:
        raise ErrorExe("Límite de plantilla: no se reconoce el código en este ejecutable.")
    if "limite" in valores:
        n = int(valores["limite"])
        if not MIN <= n <= MAX:
            raise ErrorExe(f"Límite de plantilla: valor entre {MIN} y {MAX}.")
        c.escribe(_IMM, [n])
    return c.bytes()
