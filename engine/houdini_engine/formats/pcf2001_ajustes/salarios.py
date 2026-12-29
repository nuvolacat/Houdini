"""Multiplicador de salarios y cláusulas.

Un `double` de .rdata (offset 6739512, 1,5 de fábrica) que el programa usa en sus cálculos de salarios y
cláusulas de rescisión. El editor de 2001 ofrece de 1,5 a 4,0 de medio en medio y lo escribe tal cual; aquí igual.
Ojo: el programa lee esa misma constante desde siete sitios (cuatro multiplicaciones y tres comparaciones), así que
el cambio no se limita a una pantalla. Solo se ofrece si el ejecutable es el manager.exe de 2001 que conocemos y el
valor actual es una de las opciones.

Portado del editor de 2001: mismo sitio y mismos bytes (`tests/test_pcf2001_ajustes.py`).
"""
from __future__ import annotations

import struct

from ._comun import es_2001, exige_pe
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "salarios"
TITULO = "Salarios y cláusulas"
DESCRIPCION = "Multiplicador que usa el juego para calcular salarios y cláusulas de rescisión (1,5 de fábrica)."

SITIO = 6739512
FABRICA, MIN, MAX, PASO = 1.5, 1.5, 4.0, 0.5
OPCIONES = [MIN + PASO * i for i in range(int((MAX - MIN) / PASO) + 1)]


def detecta(mb: bytes) -> float | None:
    if not es_2001(mb):
        return None
    v = struct.unpack_from("<d", mb, SITIO)[0]
    return v if v in OPCIONES else None


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    v = detecta(mb)
    if v is None:
        return None
    return [{"clave": "multiplicador", "tipo": "decimal", "label": "Multiplicador", "valor": v, "fabrica": FABRICA,
             "min": MIN, "max": MAX, "paso": PASO,
             "help": "De 1,5 a 4,0, de medio en medio. Cuanto más alto, más altos salen salarios y cláusulas. Es una "
                     "constante que el programa usa en varios cálculos: valida en el juego antes de repartir el mod."}]


def aplicar(mb: bytes, valores: dict) -> bytes:
    if detecta(mb) is None:
        raise ErrorExe("Salarios y cláusulas: el ejecutable no es el manager.exe de PCF 2001 que se conoce.")
    if "multiplicador" not in valores:
        return mb
    try:
        v = float(valores["multiplicador"])
    except (TypeError, ValueError):
        raise ErrorExe("Salarios y cláusulas: el multiplicador tiene que ser un número.")
    if v not in OPCIONES:
        raise ErrorExe("Salarios y cláusulas: de 1,5 a 4,0, de medio en medio.")
    b = bytearray(mb)
    struct.pack_into("<d", b, SITIO, v)
    return bytes(b)
