"""Calendario: fechas de los amistosos de pretemporada y de las 42 jornadas de Segunda División.

Dos cambios independientes sobre el MANAGER.EXE de PCF7 con la extensión, portados del editor HTML de
PCF7 v7.6 compartido por la comunidad (mismas direcciones, comprobaciones y bytes):

1) PRETEMPORADA. Los 5 amistosos tienen su día escrito como inmediato (`mov byte [esp+2], día`) en una
   rutina del ejecutable (VA 0x546B60, archivo 0x146B60). El mes (agosto, `mov cl, 8`) y el año
   (`mov eax, año`) se leen de la propia rutina y no se tocan. Solo se cambian los 5 bytes de los días.

2) SEGUNDA DIVISIÓN. La rutina 0x58A5D0 (archivo 0x18A5D0, 0x3F0 bytes) rellena la tabla de 42 fechas de
   jornada (0x8C55D0, una dword por jornada: día en el byte 2, mes en el 3, año en los 2 bajos). En el
   original Segunda llega a la última jornada de Primera (21 de mayo) en la jornada 40, y el juego cierra
   la temporada y decide ascensos y descensos sin contar las jornadas 41 y 42. El cambio quita esas dos y
   mete dos fechas extra antes, para que las 42 acaben el mismo día que Primera: se reescribe la rutina
   entera con un `lea edx, [eax|esi + día/mes] ; mov [tabla+4*i], edx` por jornada (eax = año base,
   esi = año base + 1) y el resto relleno con 0xCC. Los dos años quedan en las MISMAS posiciones que en
   el original (+4 y +0x1D6), así que lo que cambie el año los sigue encontrando. Volver al original
   restaura la rutina de fábrica byte a byte, con los años que tenga.
"""
from __future__ import annotations

import base64
import datetime
import struct

from .pe import ErrorExe, Exe

CLAVE = "calendario"
TITULO = "Calendario"
DESCRIPCION = "Fechas de los amistosos de pretemporada y de las 42 jornadas de Segunda División."

_TAM = 4939776

# ---------- Pretemporada: rutina de los 5 amistosos (desplazamientos de archivo)
_P_OFF, _P_LEN = 0x146B60, 0x81
_P_DIAS = [0x0C, 0x24, 0x36, 0x54, 0x66]          # inmediato del día de cada amistoso
_P_MES, _P_ANIO = 2, 4                             # mov cl, mes ; mov eax, año
P_FABRICA = [14, 17, 21, 24, 29]
_P_MASCARA = {2, 4, 5, 0x0C, 0x24, 0x36, 0x54, 0x66}
_P_PLANTILLA = bytes.fromhex(
    "51b108b8ea070000c64424020e884c240366894424008b5424008915b83b8c00c644240211884c240366894424008b542400"
    "c6442402158915bc3b8c00884c240366894424008b5424008915c03b8c00c644240218884c240366894424008b542400c644"
    "24021d884c240366894424008b4424008915c43b8c00a3c83b8c0059c3")

# ---------- Segunda: rutina que rellena la tabla de 42 fechas
_S_OFF, _S_LEN, _S_REL_ESI, _S_TABLA, _S_N = 0x18A5D0, 0x3F0, 0x1D5, 0x8C55D0, 42
_S_ANIO_A, _S_ANIO_B = 4, 0x1D6                    # año base y año base + 1 dentro de la rutina
_S_MASCARA = {4, 5, 0x1D6, 0x1D7}
# la rutina original tal cual la guarda el editor (los bytes de los años no cuentan: van en la máscara)
_S_ORIG = base64.b64decode(
    "UbEIuOoHAADGRCQCFohMJANmiUQkAItUJABTxkQkBh2ITCQHZolEJASLTCQEuwkAAACJFdBVjADGRCQGBYhcJAdmiUQkBItU"
    "JASJDdRVjACJFdhVjACyDIhUJAaIXCQHZolEJASLTCQEiQ3cVYwAxkQkBhOIXCQHZolEJASLTCQExkQkBhqJDeBVjACIXCQH"
    "ZolEJASLTCQEiQ3kVYwAsQpWxkQkCgOITCQLZolEJAiLdCQIiEwkCok16FWMAIhMJAtmiUQkCIt0JAiJNexVjADGRCQKDYhM"
    "JAtmiUQkCIt0JAjGRCQKEYk18FWMAIhMJAtmiUQkCIt0JAiJNfRVjADGRCQKGIhMJAtmiUQkCIt0JAjGRCQKH4hMJAtmiUQk"
    "CItMJAiJNfhVjACJDfxVjACxC8ZEJAoHiEwkC2aJRCQIi3QkCIk1AFaMAMZEJAoOiEwkC2aJRCQIi3QkCMZEJAoViTUEVowA"
    "iEwkC2aJRCQIi3QkCMZEJAociEwkC2aJRCQIi0wkCMZEJAoFiQ0MVowAiFQkC2aJRCQIi0wkCIkNEFaMAIhUJAqIVCQLZolE"
    "JAiLTCQIxkQkChOIVCQLZolEJAiLRCQIiTUIVowAoxhWjACwAb7rBwAAiQ0UVowAxkQkCgWIRCQLZol0JAiLTCQIiQ0cVowA"
    "iFwkCohEJAtmiXQkCItMJAjGRCQKEIkNIFaMAIhEJAtmiXQkCItMJAiJDSRWjADGRCQKF4hEJAtmiXQkCItMJAjGRCQKHohE"
    "JAtmiXQkCItEJAiJDShWjADGRCQKBsZEJAsCZol0JAiLTCQIoyxWjADGRCQKDcZEJAsCZol0JAiLRCQIiQ0wVowAxkQkChTG"
    "RCQLAmaJdCQIi0wkCKM0VowAxkQkChvGRCQLAmaJdCQIi0QkCIkNOFaMAMZEJAoFxkQkCwNmiXQkCItMJAiIVCQKxkQkCwNm"
    "iXQkCItUJAhWozxWjACJDUBWjACJFURWjABqA2oTjUwkFOhpAfj/iwBWagNqGo1MJBSjSFaMAOhUAfj/iwhWiQ1MVowAagRq"
    "Ao1MJBToPgH4/4sQVmoEU41MJBSJFVBWjADoKQH4/4sAVmoEahCNTCQUo1RWjADoFAH4/4sIVokNWFaMAGoEaheNTCQU6P4A"
    "+P+LEFZqBGoejUwkFIkVXFaMAOjoAPj/iwBWagVqB41MJBSjYFaMAOjTAPj/iwhWiQ1kVowAagVqDo1MJBTovQD4/4sQVmoF"
    "ahWNTCQUiRVoVowA6KcA+P+LAFZqBWocjUwkFKNsVowA6JIA+P+LCFaJDXBWjABqBmoEjUwkFOh8APj/ixBeiRV0VowAW1nD"
)
# fechas originales [mes, día] de las 42 jornadas
_S_FECHAS = [(8, 22), (8, 29), (9, 5), (9, 12), (9, 19), (9, 26), (10, 3), (10, 10), (10, 13), (10, 17), (10, 24),
             (10, 31), (11, 7), (11, 14), (11, 21), (11, 28), (12, 5), (12, 12), (12, 19), (1, 5), (1, 9), (1, 16),
             (1, 23), (1, 30), (2, 6), (2, 13), (2, 20), (2, 27), (3, 5), (3, 12), (3, 19), (3, 26), (4, 2), (4, 9),
             (4, 16), (4, 23), (4, 30), (5, 7), (5, 14), (5, 21), (5, 28), (6, 4)]
_NO_SEG = 40          # las 40 primeras fechas originales llegan hasta la última de Primera; las 2 últimas sobran
_EXTRAS_DEF = [(12, 22), (5, 12)]   # las que propone el original cuando el calendario está sin tocar

_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
        "noviembre", "diciembre"]
_MODOS = [{"valor": "original", "texto": "Original (Segunda acaba en junio; las 2 últimas jornadas no cuentan)"},
          {"valor": "ajustado", "texto": "Ajustado (2 fechas extra: Segunda acaba el mismo día que Primera)"}]

Fecha = tuple  # (año, mes, día)


def _u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def _u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def _igual_masc(b, off, ref, mascara) -> bool:
    return all(i in mascara or b[off + i] == x for i, x in enumerate(ref))


def _clave(f: Fecha) -> int:
    return f[0] * 10000 + f[1] * 100 + f[2]


def _valida(f) -> bool:
    try:
        datetime.date(*f)
        return True
    except (TypeError, ValueError):
        return False


def _fmt(f: Fecha) -> str:
    return f"{f[2]} de {_MES[f[1] - 1]} de {f[0]}"


def _anio_de(m, y0, y1):
    """De agosto a diciembre, año base; de enero a julio, año base + 1."""
    return y0 if m >= 8 else y1


def _fechas_orig(y0, y1) -> list[Fecha]:
    return [(_anio_de(m, y0, y1), m, d) for m, d in _S_FECHAS]


def _valido(b) -> bool:
    return len(b) == _TAM and b[0] == 0x4D and b[1] == 0x5A


# ---------- Pretemporada

def _pret_analizar(b):
    if not _valido(b) or not _igual_masc(b, _P_OFF, _P_PLANTILLA, _P_MASCARA):
        return None
    dias = [b[_P_OFF + r] for r in _P_DIAS]
    return {"estado": "original" if dias == P_FABRICA else "cambiada", "dias": dias,
            "mes": b[_P_OFF + _P_MES], "anio": _u16(b, _P_OFF + _P_ANIO)}


def _pret_errores(dias) -> list[str]:
    if len(dias) != 5 or any(not _entero(d) or d < 1 or d > 31 for d in dias):
        return ["Los cinco días tienen que ser números entre 1 y 31."]
    if any(dias[i] <= dias[i - 1] for i in range(1, 5)):
        return ["Las fechas tienen que ir en orden creciente, sin repetir ninguna."]
    return []


def _entero(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and float(x).is_integer()


def _pret_aplicar(b, dias) -> None:
    er = _pret_errores(dias)
    if er:
        raise ErrorExe(f"Calendario: {er[0]}")
    for r, d in zip(_P_DIAS, dias):
        b[_P_OFF + r] = int(d)


# ---------- Segunda

def _generar_seg(fechas: list[Fecha], y0: int, y1: int) -> bytearray:
    """Rutina nueva: una jornada por `lea edx,[reg+día/mes] ; mov [tabla+4*i],edx`, en orden cronológico."""
    u = bytearray(b"\xCC" * _S_LEN)
    p = 0

    def pon(bs):
        nonlocal p
        u[p:p + len(bs)] = bs
        p += len(bs)

    pon(b"\x56\x90\x90")                               # push esi ; nop ; nop
    pon(b"\xB8" + struct.pack("<I", y0))               # mov eax, año base (misma posición que en el original)

    def emit(f, i, reg):
        pon(bytes([0x8D, reg]) + struct.pack("<I", ((f[2] << 16) | (f[1] << 24)) & 0xFFFFFFFF))  # lea edx,[reg+día/mes]
        pon(b"\x89\x15" + struct.pack("<I", _S_TABLA + 4 * i))                                     # mov [tabla+4*i], edx

    i = 0
    while i < len(fechas) and fechas[i][1] >= 8:
        emit(fechas[i], i, 0x90)                       # eax = año base
        i += 1
    if p > _S_REL_ESI:
        raise ErrorExe("Calendario: demasiadas fechas antes de enero.")
    while p < _S_REL_ESI:
        pon(b"\x90")
    pon(b"\xBE" + struct.pack("<I", y1))               # mov esi, año base + 1 (misma posición que en el original)
    while i < len(fechas):
        if fechas[i][1] >= 8:
            raise ErrorExe("Calendario: las fechas no están en orden.")
        emit(fechas[i], i, 0x96)                       # esi = año base + 1
        i += 1
    pon(b"\x5E\xC3")                                   # pop esi ; ret
    if p > _S_LEN:
        raise ErrorExe("Calendario: la rutina nueva no cabe.")
    return u


def _decodificar_seg(s):
    """Rutina ya cambiada por este ajuste → (año base, año base + 1, fechas), o None."""
    if s[0] != 0x56 or s[1] != 0x90 or s[2] != 0x90 or s[3] != 0xB8:
        return None
    y0 = _u32(s, 4)
    p, i, y1, f = 8, 0, None, []
    while p < len(s):
        c = s[p]
        if c == 0x8D and p + 1 < len(s) and s[p + 1] in (0x90, 0x96):
            if p + 12 > len(s) or s[p + 6] != 0x89 or s[p + 7] != 0x15 or _u32(s, p + 8) != _S_TABLA + 4 * i:
                return None
            imm, usa_esi = _u32(s, p + 2), s[p + 1] == 0x96
            if usa_esi and y1 is None:
                return None
            f.append((y1 if usa_esi else y0, imm >> 24, (imm >> 16) & 255))
            i += 1
            p += 12
        elif c == 0x90:
            p += 1
        elif c == 0xBE and p == _S_REL_ESI:
            y1 = _u32(s, p + 1)
            p += 5
        elif c == 0x5E and p + 1 < len(s) and s[p + 1] == 0xC3:
            p += 2
            break
        else:
            return None
    if i != _S_N or y1 is None:
        return None
    if any(x != 0xCC for x in s[p:]):
        return None
    return y0, y1, f


def _seg_analizar(b):
    if not _valido(b):
        return None
    s = bytes(b[_S_OFF:_S_OFF + _S_LEN])
    if _igual_masc(b, _S_OFF, _S_ORIG, _S_MASCARA):
        y0, y1 = _u32(s, _S_ANIO_A), _u32(s, _S_ANIO_B)
        if y1 != y0 + 1:
            return None                                # los años de la tabla no son consecutivos
        return {"estado": "original", "Y0": y0, "Y1": y1, "fechas": _fechas_orig(y0, y1)}
    d = _decodificar_seg(s)
    if d and d[1] == d[0] + 1:
        return {"estado": "cambiada", "Y0": d[0], "Y1": d[1], "fechas": d[2]}
    return None


def _seg_tabla(y0, y1, extras) -> list[Fecha]:
    """Las 40 primeras fechas originales + las 2 extra, en orden."""
    return sorted(_fechas_orig(y0, y1)[:_NO_SEG] + list(extras), key=_clave)


def _seg_errores(y0, y1, extras) -> list[str]:
    base = _fechas_orig(y0, y1)[:_NO_SEG]
    ks = {_clave(f) for f in base}
    primera, ultima = base[0], base[_NO_SEG - 1]
    if len(extras) != 2 or any(not x or not _valida(x) for x in extras):
        return ["Elige las dos fechas extra."]
    e = []
    if _clave(extras[0]) == _clave(extras[1]):
        e.append("Las dos fechas extra tienen que ser distintas.")
    for x in extras:
        if _clave(x) < _clave(primera) or _clave(x) > _clave(ultima):
            e.append(f"Cada fecha extra tiene que estar entre el {_fmt(primera)} y el {_fmt(ultima)} "
                     f"(la última jornada de Primera).")
        if _clave(x) in ks:
            e.append(f"El {_fmt(x)} ya es una jornada de Segunda.")
    return list(dict.fromkeys(e))


def _seg_aplicar(b, a, extras) -> None:
    er = _seg_errores(a["Y0"], a["Y1"], extras)
    if er:
        raise ErrorExe(f"Calendario: {er[0]}")
    b[_S_OFF:_S_OFF + _S_LEN] = _generar_seg(_seg_tabla(a["Y0"], a["Y1"], extras), a["Y0"], a["Y1"])


def _seg_quitar(b, a) -> None:
    """Rutina original de fábrica, conservando los dos años que tenga."""
    nueva = bytearray(_S_ORIG)
    struct.pack_into("<I", nueva, _S_ANIO_A, a["Y0"] & 0xFFFFFFFF)
    struct.pack_into("<I", nueva, _S_ANIO_B, a["Y1"] & 0xFFFFFFFF)
    b[_S_OFF:_S_OFF + _S_LEN] = nueva


def _extras_detectados(a) -> list[Fecha]:
    """Las 2 fechas extra que lleva el ejecutable (o las que propone el original si está sin tocar)."""
    y0, y1 = a["Y0"], a["Y1"]
    if a["estado"] == "cambiada":
        ks = {_clave(f) for f in _fechas_orig(y0, y1)[:_NO_SEG]}
        ex = [f for f in a["fechas"] if _clave(f) not in ks]
        if len(ex) == 2:
            return ex
    return [(_anio_de(m, y0, y1), m, d) for m, d in _EXTRAS_DEF]


def _a_texto(f: Fecha) -> str:
    return f"{f[2]:02d}-{f[1]:02d}"


def _de_texto(v, y0, y1):
    """«DD-MM» → (año, mes, día): de agosto a diciembre es el año base y de enero a julio el siguiente."""
    try:
        d, m = (int(x) for x in str(v).strip().split("-"))
    except ValueError:
        return None
    return (_anio_de(m, y0, y1), m, d)


# ---------- interfaz común

def campos(mb: bytes) -> list[dict] | None:
    c = Exe(mb)
    p, s = _pret_analizar(c.d), _seg_analizar(c.d)
    if p is None and s is None:
        return None
    out = []
    if p is not None:
        mes = _MES[p["mes"] - 1] if 1 <= p["mes"] <= 12 else f"mes {p['mes']}"
        for i in range(5):
            out.append({"clave": f"amistoso{i + 1}", "tipo": "int", "grupo": "Pretemporada",
                        "label": f"{i + 1}.º amistoso (día de {mes})", "valor": p["dias"][i],
                        "fabrica": P_FABRICA[i], "min": 1, "max": 31,
                        "help": f"Día de {mes} de {p['anio']} en que se juega el amistoso. Los cinco tienen que ir "
                                "en orden creciente. Si alguno cae el día de la primera jornada de liga o "
                                "después, se cruzan."})
    if s is not None:
        base = _fechas_orig(s["Y0"], s["Y1"])
        ultima_p = base[_NO_SEG - 1]
        ex = _extras_detectados(s)
        out.append({"clave": "segunda", "tipo": "opcion", "grupo": "Segunda División (42 jornadas)",
                    "label": "Calendario de Segunda", "valor": "original" if s["estado"] == "original" else "ajustado",
                    "fabrica": "original", "opciones": _MODOS,
                    "help": f"Primera juega su última jornada el {_fmt(ultima_p)}. En el original, Segunda llega a esa "
                            f"fecha en la jornada 40 y el juego cierra la temporada y decide ascensos y descensos "
                            f"sin contar las jornadas 41 y 42 (el {_fmt(base[40])} y el {_fmt(base[41])}). El ajuste "
                            "quita esas dos y añade dos fechas extra antes, para que Segunda acabe el mismo día "
                            "que Primera."})
        for i in range(2):
            out.append({"clave": f"extra{i + 1}", "tipo": "fecha", "grupo": "Segunda División (42 jornadas)",
                        "label": f"Fecha extra {i + 1}", "valor": _a_texto(ex[i]),
                        "fabrica": _a_texto((0,) + _EXTRAS_DEF[i]),
                        "min": _a_texto(base[0]), "max": _a_texto(ultima_p),
                        "help": f"Solo cuenta con el calendario «ajustado». Entre el {_fmt(base[0])} y el "
                                f"{_fmt(ultima_p)}, sin repetir una jornada que ya exista. De agosto a diciembre es "
                                f"{s['Y0']} y de enero a julio, {s['Y1']}."})
    return out


def aplicar(mb: bytes, valores: dict) -> bytes:
    """Pretemporada: cambia los días que vengan (el resto, como están). Segunda: `segunda`="original" vuelve
    a la rutina de fábrica; "ajustado" (o si vienen `extra1`/`extra2`) escribe la rutina con las 2 fechas
    extra (las que no vengan, como están)."""
    c = Exe(mb)
    b = c.d
    p, s = _pret_analizar(b), _seg_analizar(b)
    if p is None and s is None:
        raise ErrorExe("Calendario: no se reconoce el código en este ejecutable.")
    claves_p = [f"amistoso{i + 1}" for i in range(5)]
    if any(k in valores for k in claves_p):
        if p is None:
            raise ErrorExe("Calendario: la rutina de la pretemporada no tiene el aspecto esperado.")
        _pret_aplicar(b, [valores.get(k, p["dias"][i]) for i, k in enumerate(claves_p)])
    modo = valores.get("segunda") or ("ajustado" if "extra1" in valores or "extra2" in valores else None)
    if modo is not None:
        if s is None:
            raise ErrorExe("Calendario: la rutina del calendario de Segunda no tiene el aspecto esperado.")
        if modo == "original":
            _seg_quitar(b, s)
        elif modo == "ajustado":
            ex = _extras_detectados(s)
            extras = [_de_texto(valores[f"extra{i + 1}"], s["Y0"], s["Y1"]) if f"extra{i + 1}" in valores else ex[i]
                      for i in range(2)]
            _seg_aplicar(b, s, extras)
        else:
            raise ErrorExe("Calendario: modo de Segunda desconocido.")
    return c.bytes()
