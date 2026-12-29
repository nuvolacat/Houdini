"""Fin de temporada antes de la Intertoto: las 16 fechas fijas de la Copa de la Liga.

PCF 2001 juega su Copa de la Liga (la competición que guarda en `actliga\\CLIGA*.CPT`) en 8 rondas de ida y vuelta
con fechas FIJAS de mayo a julio (15/05 a 23/07), así que la temporada se alarga por encima de la Intertoto. Cada
fecha es un objeto global que el programa rellena al arrancar con un inicializador propio:
`mov byte [g],día` · `mov byte [g+1],mes` · `mov word [g-2],año` · `ret` (uno cada 0x30 bytes desde 0x66A200).

Aquí se leen y se cambian solo el DÍA y el MES de esas 16 fechas (2 bytes por fecha). El año no se toca: lo mueve el
ajuste «Año de comienzo». Además se ofrece un calendario propio que acaba el 15 de junio (martes y viernes; o los días que
elijas).

Ajuste propio de Houdini. La idea de adelantar el final de temporada viene del mod «Ligas del Mundo» de queque.
"""
from __future__ import annotations

import datetime as _dt
import struct

from ._comun import es_2001, exige_pe
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "fin_temporada"
TITULO = "Copa de la Liga: fechas de fin de temporada"
DESCRIPCION = ("Las 16 fechas fijas (8 rondas de ida y vuelta) de la Copa de la Liga, que de fábrica van del 15 de mayo "
               "al 23 de julio y alargan la temporada por encima de la Intertoto. Formato día/mes.")

PRIMERO = 0x26A200          # offset del primer inicializador (VA 0x66A200)
PASO = 0x30
N = 16
FABRICA = ((15, 5), (22, 5), (29, 5), (5, 6), (15, 5), (22, 5), (29, 5), (5, 6),
           (12, 6), (19, 6), (29, 6), (3, 7), (10, 7), (17, 7), (19, 7), (23, 7))
# Propuesta propia: todo acabado el 15 de junio, ronda a ronda y sin solapes.
# Las 4 primeras rondas van de dos en dos con las mismas fechas (como de fábrica: dos grupos en paralelo); el resto,
# cada 3 días y, al final, cada 2 (de fábrica también hay un hueco de 2 días: 17/07 → 19/07).
# No empieza antes del 15 de mayo, como la de fábrica: con la primera ronda el 08/05 el juego se para en la jornada 33
# («La aplicación no puede continuar», probado con el exe de Windows); empezando el 15/05 la temporada sigue bien.
ADELANTADO = ((15, 5), (18, 5), (21, 5), (24, 5), (15, 5), (18, 5), (21, 5), (24, 5),
              (27, 5), (30, 5), (2, 6), (5, 6), (8, 6), (11, 6), (13, 6), (15, 6))
# Los calendarios que empezaban el 08/05 (Houdini 1.26.1224.0955): se reconocen para cambiarlos por el bueno.
ADELANTADO_VIEJO = ((8, 5), (11, 5), (15, 5), (18, 5), (8, 5), (11, 5), (15, 5), (18, 5),
                    (22, 5), (25, 5), (29, 5), (1, 6), (5, 6), (8, 6), (12, 6), (15, 6))
PRIMERA_FECHA = (15, 5)    # ninguna fecha antes del 15 de mayo (día, mes)


def _sitio(i: int) -> int:
    return PRIMERO + PASO * i


def _lee(mb: bytes) -> list[tuple[int, int, int]] | None:
    """[(día, mes, año)] de las 16 fechas, o None si los inicializadores no son los que se conocen."""
    if not es_2001(mb):
        return None
    out = []
    for i in range(N):
        o = _sitio(i)
        if mb[o:o + 2] != b"\xc6\x05" or mb[o + 7:o + 9] != b"\xc6\x05" or mb[o + 14:o + 17] != b"\x66\xc7\x05" \
                or mb[o + 23] != 0xC3:
            return None
        g = struct.unpack_from("<I", mb, o + 2)[0]
        if struct.unpack_from("<I", mb, o + 9)[0] != g + 1 or struct.unpack_from("<I", mb, o + 17)[0] != g - 2:
            return None
        out.append((mb[o + 6], mb[o + 13], struct.unpack_from("<H", mb, o + 21)[0]))
    return out


DERIVADO = True        # la casilla cambia las 16 fechas: `info` enseña lo que quedaría escrito


def normaliza(fijado: dict, pedido: dict) -> dict:
    """Tras un cambio: marcar o quitar la casilla descarta las fechas sueltas (empieza de cero desde el calendario
    elegido); una fecha suelta se guarda siempre (aunque coincida con la de fábrica, si la casilla está puesta) y en
    formato dd/mm."""
    out = dict(fijado)
    if "adelantar" in pedido:
        out = {k: v for k, v in out.items() if not k.startswith("r")}
    for k, v in pedido.items():
        if k.startswith("r") and k in _CLAVES:
            d, m = _parsea(v, 2000)                      # 2000: bisiesto, para que el 29/02 no se rechace aquí
            out[k] = _texto(d, m)
            if not out.get("adelantar") and (d, m) == FABRICA[_CLAVES.index(k)]:
                out.pop(k)
    return out


def _clave(i: int) -> str:
    return f"r{i // 2 + 1}_{'ida' if i % 2 == 0 else 'vuelta'}"


def _texto(d: int, m: int) -> str:
    return f"{d:02d}/{m:02d}"


_CLAVES = [_clave(i) for i in range(N)]


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    f = _lee(mb)
    if f is None:
        return None
    out = [{"clave": "adelantar", "tipo": "bool", "label": "Acabar el 15 de junio (calendario de Houdini)",
            "valor": tuple((d, m) for d, m, _a in f) in (ADELANTADO, ADELANTADO_VIEJO), "fabrica": False,
            "help": "Pone las 16 fechas de un calendario que termina el 15 de junio, antes de la Intertoto. Quitándolo "
                    "vuelven las de fábrica."}]
    for i, (d, m, _a) in enumerate(f):
        ronda = f"Ronda {i // 2 + 1}"
        out.append({"clave": _clave(i), "tipo": "texto", "grupo": ronda,
                    "label": f"{ronda} · {'ida' if i % 2 == 0 else 'vuelta'}", "valor": _texto(d, m),
                    "fabrica": _texto(*FABRICA[i]), "help": "Día/mes (por ejemplo 05/06). No antes del 15/05."})
    return out


def _parsea(txt, anio: int) -> tuple[int, int]:
    try:
        d, m = (int(x) for x in str(txt).strip().split("/")[:2])
        _dt.date(anio, m, d)
    except (TypeError, ValueError):
        raise ErrorExe(f"Copa de la Liga: «{txt}» no es una fecha válida (día/mes).")
    if (m, d) < PRIMERA_FECHA[::-1]:
        raise ErrorExe(f"Copa de la Liga: «{txt}» es demasiado pronto. Ninguna fecha puede ir antes del 15/05: "
                       "empezándola antes, el juego se para a final de temporada.")
    return d, m


def aplicar(mb: bytes, valores: dict) -> bytes:
    f = _lee(mb)
    if f is None:
        raise ErrorExe("Copa de la Liga: el ejecutable no es el manager.exe de PCF 2001 que se conoce.")
    nuevas = [(d, m) for d, m, _a in f]
    valores = valores or {}
    if "adelantar" in valores:
        nuevas = list(ADELANTADO if valores["adelantar"] else FABRICA)
    for i in range(N):
        k = _clave(i)
        if k in valores:
            nuevas[i] = _parsea(valores[k], f[i][2] or 2001)
    b = bytearray(mb)
    for i, (d, m) in enumerate(nuevas):
        o = _sitio(i)
        b[o + 6], b[o + 13] = d, m
    return bytes(b)
