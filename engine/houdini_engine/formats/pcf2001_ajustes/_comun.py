"""Base común de los ajustes de `pcf2001_ajustes`.

El manager.exe de PCF 2001 tiene las secciones alineadas igual en el fichero y en memoria (offset = dirección
virtual − 0x400000), así que, como el editor de 2001, aquí se trabaja con OFFSETS del fichero. Antes de escribir,
cada ajuste comprueba los bytes que espera encontrar: si el ejecutable no es el que se conoce, no se ofrece ni se
toca.

Huecos (cuevas) que usan los ajustes, todos en el relleno del final de .text y .rdata, sin solaparse:
  · comunitarios           6718659 – 6719683 (1024 bytes)
  · comunitarios por liga  6719683 – 6720707 (1024 bytes)
  · cupos (código)         6720707 – 6721504 (797 bytes)
  · día de la semana       6721504 – 6721536 (32 bytes)
  · cupos (textos)         7480320 – 7483392 (3072 bytes, .rdata)
(La función gemela del día de la semana, en 4281978, se reescribe en sitio: no usa cueva.)
"""
from __future__ import annotations

import struct

from ..pcf7_ajustes.pe import ErrorExe

IMAGE_BASE = 0x400000
TAM_MIN = 7483392                 # el ajuste que más lejos escribe (textos de los cupos) acaba aquí

# Dos firmas que identifican el código del manager.exe de 2001: la vuelta de la función de comunitarios y el
# cálculo del día de la semana (original o con la corrección de año puesta).
_FIRMA_COM = (808407, bytes([0x8B, 0x15, 0x70, 0x0C, 0xBB, 0x00]))
_FIRMA_DIA = 4281818


def es_2001(mb: bytes) -> bool:
    """¿Es el manager.exe de PCF 2001 que conocemos? (tamaño suficiente, MZ/PE y dos firmas de código)."""
    if not mb or len(mb) < TAM_MIN or mb[:2] != b"MZ":
        return False
    o, f = _FIRMA_COM
    if mb[o:o + len(f)] != f:
        return False
    d = mb[_FIRMA_DIA:_FIRMA_DIA + 6]
    return d == bytes([0x0F, 0xBF, 0x36, 0x83, 0xF8, 0x03]) or (d[0] == 0xE9 and d[5] == 0x90)


def exige_pe(mb: bytes) -> None:
    if not mb or len(mb) < 0x400 or mb[:2] != b"MZ":
        raise ErrorExe("No es un ejecutable de Windows.")


def le32(v: int) -> bytes:
    return struct.pack("<i", v) if v < 0 else struct.pack("<I", v & 0xFFFFFFFF)


def i32(b, o: int) -> int:
    return struct.unpack_from("<i", b, o)[0]


def u32(b, o: int) -> int:
    return struct.unpack_from("<I", b, o)[0]


def destino_salto(b, o: int, va: int) -> int:
    """Destino de un `jmp rel32` (E9) que está en el offset `o` y en la dirección `va`."""
    return va + 5 + i32(b, o + 1)
