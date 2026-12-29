"""Año de comienzo del juego (2000 de fábrica; temporada 2000-2001).

El programa lleva el año escrito en 1.727 sitios (constantes de 2 y 4 bytes: calendario, fechas de partida nueva,
comparaciones de temporada, edades…). Se cambian TODOS a la vez con la misma diferencia; si alguno no cuadra con
los demás, el ejecutable no se reconoce y no se toca nada.

DÍA DE LA SEMANA. El calendario del juego está pensado para la temporada 2000-2001: la liga en fin de semana y las
copas entre semana. Con otro año, las mismas fechas caen en otros días. El editor de 2001 lo corrige en la rutina
que calcula el día de la semana (offset 4281818: `movsx esi, word [esi]` + `cmp eax, 3`): la desvía a una cueva de
14 bytes (offset 6721504) que suma al año un desplazamiento `k` antes de calcular el día, y vuelve. `k` se elige
(`mejor_desplazamiento`) para que, durante 60 temporadas, cada fecha de agosto a junio caiga en el mismo día de la
semana que en el calendario original. Con el año de fábrica no hay cueva.

Esa es la función A. Su gemela B (offset 4281978, 160 bytes después) calcula igual (solo cambia la tabla de
salida) y la usan unas 120 llamadas para decidir en qué día caen los desempates, descensos y promociones (avanzan
hasta miércoles o sábado: comparan el día con 2/5, 3/6, 2/6). El editor de 2001 no la toca; aquí se corrige con el
MISMO `k`, sin cueva, reescribiendo EN SITIO sus 15 bytes del ajuste de mes de Zeller como en PCF 7:
    movsx esi, word [esi] / add esi, k / cmp al, 3 / jge +4 / add eax, 12 / dec esi / inc eax
Comprobado emulando las dos funciones (tests/test_dia_semana_v56.py). Un ejecutable con la A corregida y la B de
fábrica (el del editor de 2001, o uno de Houdini anterior) se sigue reconociendo, y al volver a aplicar el año se
corrige también la B.

Las edades del mod van ligadas a este año: al cambiarlo se mueve el
año de nacimiento de los jugadores para que conserven la edad, y las plantillas que se importan después se adaptan
al año nuevo.

Portado del editor de 2001: mismas comprobaciones, mismos sitios, mismos bytes (`tests/test_pcf2001_ajustes.py`), más
la función B.
"""
from __future__ import annotations

import struct
from datetime import date, timedelta
from functools import lru_cache
from itertools import accumulate

from ._anio_sitios import CODIGOS, DIF, TIPOS
from ._comun import destino_salto, exige_pe, le32
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "anio"
TITULO = "Año de comienzo"
DESCRIPCION = ("Año en que empieza la primera temporada del juego (2000 de fábrica). Se cambian los 1.727 valores de "
               "año del programa y se corrige el día de la semana para que la liga siga jugándose en fin de semana.")

FABRICA, MIN, MAX = 2000, 2000, 2100
SITIOS = [(o, *CODIGOS[t]) for o, t in zip(accumulate(DIF), TIPOS)]     # (offset, ancho, valor en el año 2000)

DIA_SITIO = 4281818                  # movsx esi, word [esi] / cmp eax, 3
DIA_SITIO_VA = 8476122
DIA_VUELTA_VA = 8476128
DIA_ORIGINAL = bytes([0x0F, 0xBF, 0x36, 0x83, 0xF8, 0x03])
DIA_B_SITIO = 4281978                # la función gemela B: se reescribe en sitio (15 bytes)
DIA_B_ORIGINAL = bytes.fromhex("0fbf3683f8037d0683c00d4eeb0140")
DIA_CUEVA = 6721504
DIA_CUEVA_VA = 10915808
DIA_CUEVA_TAM = 32
TAM_MIN = 6721536
TEMPORADAS = 60


def _lee(b, o: int, ancho: int) -> int:
    return (b[o] | b[o + 1] << 8) if ancho == 2 else struct.unpack_from("<i", b, o)[0]


def estado(mb: bytes) -> tuple[int, int] | str:
    """(año, desplazamiento del día de la semana) o el motivo por el que no se reconoce."""
    if len(mb) < TAM_MIN:
        return "El fichero es demasiado pequeño para ser el manager.exe de PCF 2001."
    delta = None
    for o, ancho, base in SITIOS:
        d = _lee(mb, o, ancho) - base
        if delta is None:
            delta = d
        elif d != delta:
            return "Los años del calendario no son coherentes entre sí (parche de otra herramienta)."
    if delta is None or delta < 0 or FABRICA + delta > MAX:
        return "El año del ejecutable no está en el rango reconocido."
    if mb[DIA_SITIO:DIA_SITIO + 6] == DIA_ORIGINAL:
        k = 0
    elif (mb[DIA_SITIO] == 0xE9 and destino_salto(mb, DIA_SITIO, DIA_SITIO_VA) == DIA_CUEVA_VA
          and mb[DIA_CUEVA:DIA_CUEVA + 5] == bytes([0x0F, 0xBF, 0x36, 0x83, 0xC6])
          and mb[DIA_CUEVA + 6:DIA_CUEVA + 10] == bytes([0x83, 0xF8, 0x03, 0xE9])
          and destino_salto(mb, DIA_CUEVA + 9, DIA_CUEVA_VA + 9) == DIA_VUELTA_VA):
        k = struct.unpack_from("<b", mb, DIA_CUEVA + 5)[0]
    else:
        return "La rutina del día de la semana fue modificada por otra herramienta."
    kb = _k_b(mb)
    if kb is None or kb not in (0, k):
        return "La rutina del día de la semana fue modificada por otra herramienta."
    return FABRICA + delta, k


def _dia_b(k: int) -> bytes:
    if k == 0:
        return DIA_B_ORIGINAL
    return bytes([0x0F, 0xBF, 0x36, 0x83, 0xC6, k & 0xFF, 0x3C, 0x03, 0x7D, 0x04, 0x83, 0xC0, 0x0C, 0x4E, 0x40])


def _k_b(mb: bytes) -> int | None:
    """El `k` de la función B (0 = la de fábrica) o None si no se reconoce."""
    d = mb[DIA_B_SITIO:DIA_B_SITIO + 15]
    if d == DIA_B_ORIGINAL:
        return 0
    r = _dia_b(1)
    if len(d) == 15 and d[:5] == r[:5] and d[6:] == r[6:]:
        return struct.unpack_from("<b", d, 5)[0]
    return None


def detecta(mb: bytes) -> int | None:
    e = estado(mb)
    return e[0] if isinstance(e, tuple) else None


def _fecha(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


@lru_cache(maxsize=1024)
def temporadas_cubiertas(anio: int, k: int, base: int = FABRICA) -> int:
    """Cuántas temporadas seguidas (de 60), desde `anio`, caen en los mismos días de la semana que el calendario
    original (`base`-`base+1`, …: 2000-2001 en PCF 2001, 1999-2000 en PCF7) si el juego calcula el día con el año +
    `k`. De agosto a junio."""
    un_dia = timedelta(days=1)
    for t in range(TEMPORADAS):
        dia, fin = date(anio + t, 8, 1), date(anio + t + 1, 6, 30)
        while dia <= fin:
            m = dia.month
            calc = _fecha(dia.year + k, m, dia.day)
            orig = _fecha(base + t + (1 if m <= 6 else 0), m, dia.day)
            if calc is not None and orig is not None and calc.weekday() != orig.weekday():
                return t
            dia += un_dia
    return TEMPORADAS


@lru_cache(maxsize=256)
def mejor_desplazamiento(anio: int, base: int = FABRICA) -> int:
    """El `k` (de −100 a 100; antes el positivo, y el más pequeño) que cubre las 60 temporadas; si ninguno, el
    que más cubre. `base` = año de fábrica del juego (también lo usa `pcf7_ajustes.anio`, con 1999)."""
    if anio == base:
        return 0
    mejor, mejor_n = 0, -1
    for a in range(101):
        for signo in (1, -1):
            if a == 0 and signo == -1:
                continue
            k = signo * a
            n = temporadas_cubiertas(anio, k, base)
            if n >= TEMPORADAS:
                return k
            if n > mejor_n:
                mejor_n, mejor = n, k
    return mejor


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    e = estado(mb)
    if not isinstance(e, tuple):
        return None
    return [{"clave": "anio", "tipo": "int", "label": "Año de comienzo", "valor": e[0], "fabrica": FABRICA,
             "min": MIN, "max": MAX,
             "help": "La primera temporada empieza en este año. Al cambiarlo, los jugadores del mod conservan su edad "
                     "(se mueve su año de nacimiento) y las plantillas que importes después se adaptan al año nuevo: "
                     "con el año actual, edades reales. El calendario se ajusta para que la liga se juegue en fin de "
                     "semana y las copas, desempates y promociones entre semana, como en el original. Empieza una "
                     "partida nueva: las guardadas con otro año no son compatibles."}]


def aplicar(mb: bytes, valores: dict) -> bytes:
    e = estado(mb)
    if not isinstance(e, tuple):
        raise ErrorExe("Año de comienzo: " + e)
    if "anio" not in valores:
        return mb
    y = int(valores["anio"])
    if not MIN <= y <= MAX:
        raise ErrorExe(f"Año de comienzo: entre {MIN} y {MAX}.")
    delta, k = y - FABRICA, mejor_desplazamiento(y)
    b = bytearray(mb)
    for o, ancho, base in SITIOS:
        b[o:o + ancho] = le32(base + delta)[:ancho]
    if k == 0:
        b[DIA_CUEVA:DIA_CUEVA + DIA_CUEVA_TAM] = bytes(DIA_CUEVA_TAM)
        b[DIA_SITIO:DIA_SITIO + 6] = DIA_ORIGINAL
    else:
        cueva = bytes([0x0F, 0xBF, 0x36, 0x83, 0xC6, k & 0xFF, 0x83, 0xF8, 0x03, 0xE9]) \
            + le32(DIA_VUELTA_VA - (DIA_CUEVA_VA + 9 + 5))
        b[DIA_CUEVA:DIA_CUEVA + len(cueva)] = cueva
        b[DIA_SITIO:DIA_SITIO + 6] = b"\xE9" + le32(DIA_CUEVA_VA - (DIA_SITIO_VA + 5)) + b"\x90"
    # la función B se deja de FÁBRICA (15-dic-2026): reescribirla en sitio no está validado en el juego, y en 6.0 Oro
    # tocar el código de esas funciones dejaba las pantallas con los colores revueltos (lo reportó la comunidad). La A va
    # por cueva, como en el editor de 2001, que es lo que la comunidad lleva años usando.
    b[DIA_B_SITIO:DIA_B_SITIO + 15] = DIA_B_ORIGINAL
    return bytes(b)
