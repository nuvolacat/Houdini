"""Día de la semana tras cambiar el año en el manager.exe de PCF 5.0 / 6.0 (y sus variantes).

El calendario del juego son fechas fijas (día/mes) de la temporada de fábrica (96/97 en 5.0, 97/98 en 6.0).
Al desplazar el año (`manager_text.shift_years`) las mismas fechas caen en otro día de la semana, y el juego decide
con ese día cuándo se juega cada cosa: hay dos funciones gemelas que calculan el día de la semana con la congruencia
de Zeller —A (nombre del día, realinear al sumar 4 años) y B (desempates, descensos, promoción de 2ªB, pantalla del
calendario: avanza hasta miércoles/sábado…)—. Las dos leen el año de la fecha con

    movsx esi|edi, word [esi|edi]                    0F BF 36 | 0F BF 3F
    cmp eax, 3                                       83 F8 03
    [en unas compilaciones: 7 × mov dword [esp+x], n — 56 bytes que no tocan flags, eax ni esi/edi]
    jge +6 / add eax, 13 / dec r / jmp +1 / inc eax  7D 06 83 C0 0D 4E|4F EB 01 40

y se reescriben EN SITIO (sin cueva), como en PCF 7, para que sumen `k` al año antes de calcular:

    movsx r, word [r] / add r, k / […] / cmp al, 3 / jge +4 / add eax, 12 / dec r / inc eax

que es lo mismo que el original (el mes, 1-12, cabe en `al`) más la suma. `k` se elige con el criterio del editor de
2001 (`pcf2001_ajustes.anio.mejor_desplazamiento`, con base = año de fábrica del ejecutable): durante 60 temporadas
cada fecha de agosto a junio cae en el mismo día de la semana que en el calendario original. Con k = 0 vuelven los
bytes de fábrica.

Los sitios se localizan por BYTES (no por offset fijo): tienen que salir exactamente dos funciones, cada una original
o ya reescrita, y las dos con el mismo `k`; si no, no se toca nada. Comprobado emulando (tests/test_dia_semana_v56.py)
en todas las ediciones de 5.0/6.0 que hay: la función reescrita con el año y da lo mismo que la original con y + k,
y no pisa ningún byte de lo demás que escribe el manager (año, efecto 2000, divisiones, copas, límites…).
"""
from __future__ import annotations

import re

_COLA = {0x36: bytes.fromhex("7d0683c00d4eeb0140"), 0x3F: bytes.fromhex("7d0683c00d4feb0140")}
_TABLA = re.compile(rb"(?:\xc7\x44\x24.[\x00-\x06]\x00\x00\x00){7}", re.DOTALL)
_INICIO = re.compile(rb"\x0f\xbf(\x36|\x3f)\x83(\xf8\x03|[\xc6\xc7].)", re.DOTALL)


def _cola_nueva(r: int) -> bytes:
    return bytes([0x3C, 0x03, 0x7D, 0x04, 0x83, 0xC0, 0x0C, 0x4E if r == 0x36 else 0x4F, 0x40])


def _add(r: int, k: int) -> bytes:
    return bytes([0x83, 0xC6 if r == 0x36 else 0xC7, k & 0xFF])


def sitios(data) -> list[tuple[int, int, int]]:
    """[(offset del movsx, offset de la cola de 9 bytes, registro 0x36=esi | 0x3F=edi)] de las funciones del día de
    la semana que se reconocen, originales o ya reescritas."""
    d = bytes(data)
    out = []
    for m in _INICIO.finditer(d):
        o, r = m.start(), d[m.start() + 2]
        if d[o + 4] != 0xF8 and d[o + 4] != (0xC6 if r == 0x36 else 0xC7):
            continue
        original = d[o + 4] == 0xF8
        for c in (o + 6, o + 62):
            if d[c:c + 9] != (_COLA[r] if original else _cola_nueva(r)):
                continue
            if c == o + 62 and not _TABLA.fullmatch(d[o + 6:o + 62]):
                continue
            out.append((o, c, r))
            break
    return out


def _k(data, o: int) -> int:
    if data[o + 3:o + 6] == b"\x83\xf8\x03":
        return 0
    v = data[o + 5]
    return v - 256 if v > 127 else v


def estado(data) -> int | None:
    """El `k` que llevan las dos funciones (0 = de fábrica), o None si no se reconocen las dos con el mismo."""
    ss = sitios(data)
    if len(ss) != 2:
        return None
    ks = {_k(data, o) for o, _c, _r in ss}
    return ks.pop() if len(ks) == 1 else None


def aplica_k(data: bytearray, k: int) -> bool:
    """Reescribe las dos funciones con el desplazamiento `k` (0 = bytes de fábrica). Si no se reconocen las dos, no
    toca nada y devuelve False."""
    if not -128 <= k <= 127 or estado(data) is None:
        return False
    for o, c, r in sitios(data):
        if k == 0:
            data[o + 3:o + 6] = b"\x83\xf8\x03"
            data[c:c + 9] = _COLA[r]
        else:
            data[o + 3:o + 6] = _add(r, k)
            data[c:c + 9] = _cola_nueva(r)
    return True


def desplazamiento(anio: int, base: int) -> int:
    """El `k` para jugar con la primera temporada en `anio` un ejecutable cuyo calendario es de `base`/`base+1`."""
    from .pcf2001_ajustes.anio import mejor_desplazamiento
    return mejor_desplazamiento(anio, base)


def corrige(data: bytearray, anio: int, base: int) -> int | None:
    """Pone la corrección para el año `anio` (base = año de fábrica del ejecutable). Devuelve el `k` escrito o None si
    las funciones no se reconocen (entonces no se toca nada)."""
    k = desplazamiento(anio, base)
    return k if aplica_k(data, k) else None
