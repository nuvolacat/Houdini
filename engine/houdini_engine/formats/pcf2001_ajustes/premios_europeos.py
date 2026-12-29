"""Premios de las copas europeas (Copa de Europa y UEFA).

Los premios en dinero de la Copa de Europa (partidos de la liguilla, cuartos, semifinales y final) y de la UEFA
(semifinales y final) van escritos en el código como `push imm32` de un `float` (millones de pesetas). Este ajuste
los multiplica por el factor elegido, cada copa por separado: lee el valor actual en cada sitio, comprueba que todos
están al mismo factor respecto a los de fábrica y escribe el nuevo `float` en su sitio (4 bytes por sitio).

Ajuste propio de Houdini: las posiciones y los valores de fábrica salen del ejecutable; la idea, del mod «Ligas del
Mundo» de queque (que los pone al doble).
"""
from __future__ import annotations

import struct

from ._comun import es_2001, exige_pe
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "premios_europeos"
TITULO = "Premios de las copas europeas"
DESCRIPCION = ("Multiplica el dinero que reparten la Copa de Europa (liguilla, cuartos, semifinales y final) y la UEFA "
               "(semifinales y final). 1 = lo de fábrica.")

OPCIONES = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0)

# offset del imm32 (fichero) → premio de fábrica, por copa
_SITIOS = {
    "ce": {0x21B9B0: 530e6, 0x21BA57: 424e6, 0x21BD77: 106e6, 0x21BDD9: 106e6, 0x21BEA5: 79e6, 0x21BED8: 106e6,
           0x21BEE8: 53e6, 0x21BF15: 79e6, 0x21BF27: 106e6, 0x21BF37: 53e6, 0x21C184: 79e6, 0x21C1B7: 106e6,
           0x21C1C7: 53e6, 0x21C1F0: 79e6, 0x21C202: 106e6, 0x21C212: 53e6, 0x21C3F0: 1060e6, 0x21C400: 848e6,
           0x21C42F: 1060e6, 0x21C43F: 848e6},
    "uefa": {0x2285EA: 400e6, 0x22862C: 325e6},
}
_NOMBRES = {"ce": "Copa de Europa", "uefa": "UEFA"}


def _f32(mb: bytes, o: int) -> float:
    return struct.unpack_from("<f", mb, o)[0]


def _factor(mb: bytes, k: str) -> float | None:
    """El factor común de esa copa respecto a fábrica, o None si los sitios no son los conocidos o no cuadran."""
    fs = set()
    for o, fab in _SITIOS[k].items():
        if mb[o - 1] != 0x68:
            return None
        fs.add(round(_f32(mb, o) / fab, 4))
    if len(fs) != 1:
        return None
    return fs.pop()


def detecta(mb: bytes) -> dict | None:
    if not es_2001(mb):
        return None
    d = {k: _factor(mb, k) for k in _SITIOS}
    return None if any(v is None for v in d.values()) else d


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    d = detecta(mb)
    if d is None:
        return None
    out = []
    for k, v in d.items():
        ops = [{"valor": x, "texto": f"×{x:g}".replace(".", ",")} for x in OPCIONES]
        if v not in OPCIONES:
            ops.append({"valor": v, "texto": f"×{v:g}".replace(".", ",")})
        out.append({"clave": k, "tipo": "opcion", "label": _NOMBRES[k], "valor": v, "fabrica": 1.0, "opciones": ops,
                    "help": "Factor sobre los premios de fábrica (×2 = el doble)."})
    return out


def aplicar(mb: bytes, valores: dict) -> bytes:
    d = detecta(mb)
    if d is None:
        raise ErrorExe("Premios europeos: el ejecutable no es el manager.exe de PCF 2001 que se conoce.")
    b = bytearray(mb)
    for k, val in (valores or {}).items():
        if k not in _SITIOS:
            continue
        try:
            x = float(val)
        except (TypeError, ValueError):
            raise ErrorExe("Premios europeos: el factor tiene que ser un número.")
        if x not in OPCIONES and x != d[k]:
            raise ErrorExe("Premios europeos: factor no válido.")
        for o, fab in _SITIOS[k].items():
            struct.pack_into("<f", b, o, float(round(fab * x)))
    return bytes(b)
