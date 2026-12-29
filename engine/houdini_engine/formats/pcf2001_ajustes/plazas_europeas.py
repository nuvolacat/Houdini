"""Plazas europeas por país (Copa de Europa, UEFA e Intertoto).

El manager.exe de PCF 2001 rellena al arrancar tres tablas «país → plazas» con una función (0x6003A0) que repite
el mismo bloque por país: `mov eax,N` (las plazas), `mov word [esp+10h],país` y dos llamadas que guardan el par en la
tabla de esa copa. Hay 44 países en la de Copa de Europa, 44 en la UEFA y 31 en la Intertoto (España, Inglaterra,
Italia, Francia y Alemania no están: sus plazas las decide el código de su liga).

Aquí se lee y se escribe solo la N de cada bloque, en su sitio (4 bytes de `mov eax,imm32`); nada más cambia.
Valores de 0 a 4. Algunos países traen de fábrica un valor alto (5 a 10: Bélgica, Holanda, Portugal, Grecia) que no
es un número de plazas sino una regla propia del juego para ese país; se respeta mientras no se cambie, y al cambiarlo
pasa a ser un número de plazas como en los demás. Dos bloques (Liechtenstein y Andorra en la Copa de Europa) llevan
un `xor eax,eax` de 2 bytes en vez de `mov`: no caben otras plazas y no se ofrecen.

Ajuste propio de Houdini (no viene del editor de 2001): las posiciones salen de leer la función del ejecutable; la
idea de tocar estas plazas, del mod «Ligas del Mundo» de queque.
"""
from __future__ import annotations

import unicodedata

from ._comun import es_2001, exige_pe
from ._paises import _base as _nombres_base
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "plazas_europeas"
TITULO = "Plazas europeas por país"
DESCRIPCION = ("Cuántos equipos de cada país juegan la Copa de Europa, la UEFA y la Intertoto. España, Inglaterra, "
               "Italia, Francia y Alemania no están en esta tabla: sus plazas las reparte su liga.")

COPAS = ("Copa de Europa", "UEFA", "Intertoto")
SUFIJOS = ("ce", "uefa", "int")
MAX = 4

# (copa, país, offset del imm32 de `mov eax,N` o None si es `xor eax,eax`, valor de fábrica)
_TABLA = (
    (0, 26, 2098087, 2), (0, 5, 2098165, 2), (0, 50, 2098213, 2), (0, 17, 2098239, 2),
    (0, 18, 2098276, 3), (0, 53, 2098324, 1), (0, 44, 2098357, 2), (0, 48, 2098387, 2),
    (0, 54, 2098435, 1), (0, 46, 2098461, 1), (0, 19, 2098498, 1), (0, 49, 2098546, 1),
    (0, 12, 2098572, 6), (0, 56, 2098618, 1), (0, 15, 2098655, 1), (0, 35, 2098681, 1),
    (0, 29, 2098718, 2), (0, 62, 2098766, 1), (0, 20, 2098792, 1), (0, 112, 2098829, 1),
    (0, 27, 2098875, 6), (0, 47, 2098901, 5), (0, 55, 2098938, 2), (0, 21, 2098986, 1),
    (0, 23, 2099012, 1), (0, 7, 2099049, 1), (0, 33, 2099097, 1), (0, 11, 2099123, 1),
    (0, 39, 2099160, 1), (0, 37, 2099208, 1), (0, 42, 2099234, 1), (0, 32, 2099271, 1),
    (0, 58, 2099319, 2), (0, 90, 2099345, 1), (0, 40, 2099382, 1), (0, 31, 2099430, 2),
    (0, 114, 2099456, 1), (0, 38, 2099493, 1), (0, 34, 2099541, 1), (0, 6, 2099567, 1),
    (0, 77, None, 0), (0, 9, 2099649, 1), (0, 75, None, 0), (0, 1, 2099709, 1),
    (1, 26, 2099755, 7), (1, 47, 2099784, 8), (1, 5, 2099821, 2), (1, 50, 2099869, 2),
    (1, 17, 2099895, 2), (1, 18, 2099932, 2), (1, 53, 2099969, 2), (1, 44, 2100006, 2),
    (1, 48, 2100043, 2), (1, 54, 2100091, 3), (1, 46, 2100117, 3), (1, 19, 2100154, 2),
    (1, 49, 2100202, 2), (1, 12, 2100228, 7), (1, 56, 2100263, 3), (1, 15, 2100311, 2),
    (1, 35, 2100337, 2), (1, 29, 2100374, 3), (1, 62, 2100422, 2), (1, 20, 2100448, 3),
    (1, 112, 2100485, 1), (1, 27, 2100531, 10), (1, 55, 2100557, 2), (1, 21, 2100594, 2),
    (1, 23, 2100642, 1), (1, 7, 2100668, 2), (1, 33, 2100705, 2), (1, 11, 2100753, 2),
    (1, 39, 2100779, 2), (1, 37, 2100816, 2), (1, 42, 2100864, 2), (1, 32, 2100890, 2),
    (1, 58, 2100927, 3), (1, 90, 2100975, 3), (1, 40, 2101001, 2), (1, 31, 2101038, 3),
    (1, 114, 2101086, 2), (1, 38, 2101112, 2), (1, 34, 2101149, 2), (1, 6, 2101197, 2),
    (1, 77, 2101223, 1), (1, 9, 2101260, 2), (1, 75, 2101308, 1), (1, 1, 2101341, 2),
    (2, 26, 2101371, 6), (2, 47, 2101422, 8), (2, 5, 2101448, 2), (2, 50, 2101485, 2),
    (2, 17, 2101533, 2), (2, 18, 2101559, 2), (2, 53, 2101596, 2), (2, 44, 2101644, 2),
    (2, 48, 2101670, 2), (2, 54, 2101707, 3), (2, 46, 2101755, 3), (2, 19, 2101781, 2),
    (2, 49, 2101818, 2), (2, 12, 2101864, 8), (2, 56, 2101890, 3), (2, 15, 2101927, 2),
    (2, 35, 2101975, 2), (2, 29, 2102001, 3), (2, 62, 2102038, 2), (2, 20, 2102086, 3),
    (2, 112, 2102112, 1), (2, 27, 2102158, 7), (2, 55, 2102195, 2), (2, 21, 2102221, 2),
    (2, 23, 2102258, 1), (2, 7, 2102306, 2), (2, 33, 2102332, 2), (2, 11, 2102369, 2),
    (2, 39, 2102417, 2), (2, 37, 2102443, 2), (2, 42, 2102480, 2),
)


def _lee(mb: bytes) -> list[tuple[int, int, int | None, int]] | None:
    """[(copa, país, offset, valor actual)] o None si el ejecutable no tiene esta función tal como se conoce."""
    if not es_2001(mb):
        return None
    out = []
    for copa, pais, off, _fab in _TABLA:
        if off is None:
            out.append((copa, pais, None, 0))
            continue
        if mb[off - 1] != 0xB8 or mb[off + 1:off + 4] != b"\0\0\0":
            return None
        out.append((copa, pais, off, mb[off]))
    return out


def _clave(copa: int, pais: int) -> str:
    return f"{SUFIJOS[copa]}_{pais}"


_FABRICA = {_clave(c, p): v for c, p, _o, v in _TABLA}


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    filas = _lee(mb)
    if filas is None:
        return None
    nombres = _nombres_base()
    fab = {(c, p): v for c, p, _o, v in _TABLA}
    out = []
    def orden(f):
        n = unicodedata.normalize("NFKD", nombres.get(f[1]) or "").encode("ascii", "ignore").decode().lower()
        return n, f[0]

    for copa, pais, off, v in sorted(filas, key=orden):
        if off is None:
            continue
        nombre = nombres.get(pais) or f"País {pais}"
        ops = [{"valor": n, "texto": str(n)} for n in range(MAX + 1)]
        if v > MAX:
            ops.append({"valor": v, "texto": "Regla del juego"})
        f = fab[(copa, pais)]
        out.append({"clave": _clave(copa, pais), "tipo": "opcion", "grupo": nombre, "label": f"{nombre} · {COPAS[copa]}",
                    "columna": copa, "valor": v, "fabrica": f, "opciones": ops,
                    "help": "Plazas de 0 a 4. «Regla del juego» es lo que trae el juego de fábrica para algunos países "
                            "(no es un número de plazas): si la cambias, ese país pasa a tener las plazas que elijas."})
    return out


def aplicar(mb: bytes, valores: dict) -> bytes:
    filas = _lee(mb)
    if filas is None:
        raise ErrorExe("Plazas europeas: el ejecutable no es el manager.exe de PCF 2001 que se conoce.")
    sitios = {_clave(c, p): (o, v) for c, p, o, v in filas if o is not None}
    b = bytearray(mb)
    for k, val in (valores or {}).items():
        if k not in sitios:
            continue
        off, actual = sitios[k]
        try:
            n = int(val)
        except (TypeError, ValueError):
            raise ErrorExe(f"Plazas europeas: «{val}» no es un número de plazas.")
        if n == actual:
            continue
        if not 0 <= n <= MAX and n != _FABRICA.get(k):
            raise ErrorExe("Plazas europeas: de 0 a 4 plazas por país.")
        b[off] = n
    return bytes(b)
