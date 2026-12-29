"""Año de comienzo del juego (1999 de fábrica).

El programa lleva el año escrito en 1.160 constantes de 16 bits: 120 con el año base (1999) y 1.040
con el siguiente (2000): calendario, fechas de partida nueva, comparaciones de temporada, edades… y
también el tope del «efecto 2000» (nacidos hasta el año 2000), que así pasa a ser el año siguiente al
nuevo y los nacidos después de 2000 calculan bien su edad. Se cambian TODAS a la vez; si alguna no
cuadra, el ejecutable no se reconoce y no se toca nada. Solo cambia el byte bajo (07xx), así que el
rango es 1999–2046.

Las edades del mod van ligadas a este año: al cambiarlo se mueve el año
de nacimiento de los jugadores para que conserven la edad, y las plantillas que se importan después se
adaptan al año nuevo.

DÍA DE LA SEMANA (campo `dia_semana`, opcional). El calendario está pensado para la temporada 1999-2000:
con otro año, las mismas fechas caen en otros días de la semana. El programa calcula el día de la semana
con la congruencia de Zeller en dos funciones gemelas; la primera (0x6EB5C0, la que usa la rutina que
coloca las fechas del calendario en su día) es BYTE A BYTE la misma que la que corrige el editor de 2001
en su manager.exe (allí 0x8155C0). Aquí se corrige igual —se suma al año un desplazamiento `k` antes de
calcular, elegido con el mismo criterio (`pcf2001_ajustes.anio.mejor_desplazamiento`, base 1999)— pero sin
cueva: se reescriben EN SITIO los 15 bytes del ajuste de mes de Zeller (offset 3061210):
    movsx esi, word [esi] / add esi, k / cmp al, 3 / jge +4 / add eax, 12 / dec esi / inc eax
que hacen lo mismo que los originales (`cmp eax, 3 / jge / add eax, 13 / dec esi / jmp / inc eax`) más la
suma. La segunda función gemela (0x6EB660, 160 bytes después: offset 3061370) es la que usan unas 120
llamadas para decidir en qué día caen los desempates, descensos y promociones (avanzan hasta miércoles o
sábado: comparan el día con 2/5, 3/6, 2/6); calcula igual (solo cambia la tabla de salida) y se corrige con
el MISMO `k` y los mismos 15 bytes. Comprobado emulando las dos (tests/test_dia_semana_v56.py): con k = 0
dan lo mismo que las originales y con k lo que darían con el año + k. PENDIENTE de validar en el juego: por
eso va aparte y no se aplica sola.
"""
from __future__ import annotations

from collections import Counter
from itertools import accumulate

from ._anio_datos import BASE_DIF, SIG_DIF
from .pe import ErrorExe

CLAVE = "anio"
TITULO = "Año de comienzo"
DESCRIPCION = ("Año en que empieza la primera temporada del juego (1999 de fábrica). Se cambian los 1.160 "
               "valores de año del programa.")

BASE = list(accumulate(BASE_DIF))
SIG = list(accumulate(SIG_DIF))
FABRICA, MIN, MAX = 1999, 1999, 2046


def detecta(mb: bytes) -> int | None:
    """El año del ejecutable si las 1.160 constantes son coherentes; si no, None."""
    if len(mb) <= max(BASE[-1], SIG[-1]) + 1 or mb[:2] != b"MZ":
        return None
    bajo = Counter(mb[i] for i in BASE).most_common(1)[0][0]
    if not (all(mb[i] == bajo and mb[i + 1] == 7 for i in BASE)
            and all(mb[i] == ((bajo + 1) & 0xFF) and mb[i + 1] == 7 for i in SIG)):
        return None
    anio = 0x700 | bajo
    return anio if MIN <= anio <= MAX else None


DIA_SITIO = 3061210                  # función A (0x6EB5C0)
DIA_B_SITIO = 3061370                # función B, la gemela (0x6EB660)
DIA_SITIOS = (DIA_SITIO, DIA_B_SITIO)
DIA_ORIGINAL = bytes.fromhex("0fbf3683f8037d0683c00d4eeb0140")


def _dia_reescrito(k: int) -> bytes:
    return bytes([0x0F, 0xBF, 0x36, 0x83, 0xC6, k & 0xFF, 0x3C, 0x03, 0x7D, 0x04, 0x83, 0xC0, 0x0C, 0x4E, 0x40])


def _k_en(mb: bytes, sitio: int) -> int | None:
    d = mb[sitio:sitio + 15]
    if d == DIA_ORIGINAL:
        return 0
    r = _dia_reescrito(0)
    if len(d) == 15 and d[:5] == r[:5] and d[6:] == r[6:]:
        return d[5] - 256 if d[5] > 127 else d[5]
    return None


def dia_semana(mb: bytes) -> int | None:
    """El desplazamiento `k` que lleva la rutina del día de la semana (0 = la de fábrica), o None si no se
    reconoce. Manda la función A; la B tiene que ser la de fábrica (un ejecutable corregido antes de que se
    corrigiera también la B) o llevar el mismo `k`."""
    ka, kb = _k_en(mb, DIA_SITIO), _k_en(mb, DIA_B_SITIO)
    if ka is None or kb is None or kb not in (0, ka):
        return None
    return ka


def campos(mb: bytes) -> list[dict] | None:
    if mb[:2] != b"MZ":
        raise ErrorExe("No es un ejecutable de Windows.")
    v = detecta(mb)
    if v is None:
        return None
    k = dia_semana(mb)
    extra = [] if k is None else [{
        "clave": "dia_semana", "tipo": "bool", "label": "Corregir el día de la semana", "valor": k != 0,
        "fabrica": False,
        "help": "Con otro año, las fechas del calendario caen en otros días de la semana que en 1999-2000. Con esto "
                "el juego calcula el día como en el calendario original, para que la liga siga en fin de semana y "
                "las copas, desempates y promociones entre semana (con el mismo criterio que el editor de 2001). "
                "EN PRUEBAS: retoca el código del juego y no se ha probado en partida. Si notas algo raro, desmárcala."}]
    return [{"clave": "anio", "tipo": "int", "label": "Año de comienzo", "valor": v, "fabrica": FABRICA,
             "min": MIN, "max": MAX,
             "help": "La primera temporada empieza en este año. Al cambiarlo, los jugadores del mod conservan "
                     "su edad (se mueve su año de nacimiento) y las plantillas que importes después se adaptan "
                     "al año nuevo: con el año actual, edades reales."}] + extra


def aplicar(mb: bytes, valores: dict) -> bytes:
    if detecta(mb) is None:
        raise ErrorExe("Año de comienzo: los valores de año de este ejecutable no son coherentes.")
    if "anio" not in valores and "dia_semana" not in valores:
        return mb
    # El día de la semana YA NO se corrige solo al cambiar el año (15-dic-2026). Se reescribe el código del juego en
    # sitio, sin probar en el juego, y en 6.0 Oro un retoque así dejaba las pantallas con los colores revueltos
    # (lo reportó la comunidad). Queda la casilla para quien quiera probarlo.
    y = int(valores.get("anio", detecta(mb)))
    if not MIN <= y <= MAX:
        raise ErrorExe(f"Año de comienzo: entre {MIN} y {MAX}.")
    b = bytearray(mb)
    if "anio" in valores:
        for i in BASE:
            b[i] = y & 0xFF
        for i in SIG:
            b[i] = (y + 1) & 0xFF
    if "dia_semana" in valores:
        if dia_semana(mb) is None:
            raise ErrorExe("Año de comienzo: la rutina del día de la semana no es la que se conoce.")
        from ..pcf2001_ajustes.anio import mejor_desplazamiento
        k = mejor_desplazamiento(y, FABRICA) if valores["dia_semana"] else 0
        for sitio in DIA_SITIOS:
            b[sitio:sitio + 15] = _dia_reescrito(k) if k else DIA_ORIGINAL
    return bytes(b)
