"""Gradas: duración de la obra y coste de ampliar el aforo del estadio.

En el juego, «Aumentar aforo» (+4.000, +8.000 y +12.000 asientos) es la obra de tipo 1 de la rutina de
precios de las obras (0x4C0720). En el original: precio = semanas × tarifa de la categoría del club × 1.000.000.
Este ajuste (portado del editor HTML de PCF7 v7.6 compartido por la comunidad) separa dos mandos:

  · TIEMPO: las semanas que dura cada opción. Son tres `mov dword [edx], semanas` de la rutina (`_SEM`).
  · DINERO: un divisor del precio. Las tarifas de cada categoría salen de una tabla de saltos (`_TABLA`, 9
    entradas, y la categoría «9 o más» por el `ja` de `_JA`) a bloques `mov dword [eax], tarifa ; jmp FIN`
    que COMPARTEN otras obras. Para no tocarlas, las gradas pasan a usar bloques propios, uno por
    categoría, escritos en huecos de relleno (0xCC) del código (`_CUEVAS`), que saltan a un trocito común
    (`_CH1` → `_CH2`) que multiplica la tarifa por un factor R de cada opción, guardado en `_TAB`:
      - modo «independiente»: R = (semanas originales / divisor) / semanas elegidas, de modo que el precio es
        el original dividido entre el divisor, dure lo que dure la obra;
      - modo «proporcional»: R = 1 / divisor, y el precio sigue siendo proporcional a las semanas.
    Al volver a los valores de fábrica, los huecos se vuelven a llenar de 0xCC y la tabla de saltos y el `ja`
    vuelven a apuntar a los bloques compartidos originales: el ejecutable queda como estaba, byte a byte.

Mismas direcciones, comprobaciones y bytes que el original; las referencias del test lo demuestran.
"""
from __future__ import annotations

import math
import struct

from .pe import ErrorExe, Exe

CLAVE = "gradas"
TITULO = "Gradas"
DESCRIPCION = "Duración de la obra y coste de ampliar las gradas de los estadios."

_TAM, _B = 4939776, 0x400000
_SEM = [0x4C076B, 0x4C0763, 0x4C075B]          # opción 0 (+4.000), 1 (+8.000), 2 (+12.000): mov [edx], semanas
_FUNC, _TABLA, _NC, _JA, _FIN = 0x4C0720, 0x4C0A0C, 9, 0x4C0778, 0x4C09AD
_SIG = bytes([0x8B, 0x4C, 0x24, 0x08, 0x8B, 0x44, 0x24, 0x10, 0x8B, 0x54, 0x24, 0x14, 0x83, 0xEC, 0x08, 0x49])
# bloques de tarifa compartidos originales (categorías 0..8 por la tabla; «9 o más» por el ja)
_ORIG_T = [0x4C07D8, 0x4C07E3, 0x4C07EE, 0x4C07F9, 0x4C0804, 0x4C080F, 0x4C081A, 0x4C08BF, 0x4C083F]
_ORIG_D = 0x4C08CA
F_SEM = [20, 35, 50]
F_TAR = [85, 75, 65, 55, 45, 40, 35, 30, 25, 20]
# huecos de relleno (desplazamientos de archivo): un bloque de tarifa propio por categoría
_CUEVAS = [3683413, 3707042, 4119250, 4119429, 4119461, 4119649, 4119731, 4119813, 4120117, 4120149]
# tres huecos más: CH1 y CH2 (código del factor) y TAB (tabla de los tres factores, float32)
_CH1, _CH2, _TAB = 4120354 + _B, 4120225 + _B, 4120322 + _B
_NCAT = 10
_CH1_COD = bytes([0x8B, 0x4C, 0x24, 0x14, 0xD9, 0x00, 0xE9])   # mov ecx,[esp+14h] (opción) ; fld [eax] ; jmp CH2
_CH2_COD = bytes([0xD8, 0x0C, 0x8D])                             # fmul dword [ecx*4 + TAB]
_CH2_FIN = bytes([0xD9, 0x18, 0xE9])                             # fstp [eax] ; jmp FIN

_OPCIONES = ["+4.000 asientos", "+8.000 asientos", "+12.000 asientos"]
_CATEGORIAS = [f"Categoría {i}" for i in range(9)] + ["Categoría 9 o más"]
_MODOS = [{"valor": "independiente", "texto": "El precio no depende de las semanas (original ÷ divisor)"},
          {"valor": "proporcional", "texto": "El precio es proporcional a las semanas (más corta, más barata)"}]


# ---------- utilidades (como las del original: desplazamiento de archivo = VA − 0x400000)

def _u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def _i32(b, o):
    return struct.unpack_from("<i", b, o)[0]


def _p32(b, o, v):
    struct.pack_into("<I", b, o, v & 0xFFFFFFFF)


def _pi32(b, o, v):
    struct.pack_into("<i", b, o, v)


def _f2b(x: float) -> int:
    """Bits del float32 más cercano (como `DataView.setFloat32`)."""
    return struct.unpack("<I", struct.pack("<f", x))[0]


def _b2f(v: int) -> float:
    return struct.unpack("<f", struct.pack("<I", v))[0]


def _fr(x: float) -> float:
    """`Math.fround`."""
    return struct.unpack("<f", struct.pack("<f", x))[0]


def _compartido(t: int) -> bool:
    """¿El bloque de tarifa está dentro de la rutina original (compartido con otras obras)?"""
    return _FUNC <= t < _TABLA


def _igual(b, o, arr) -> bool:
    return 0 <= o and o + len(arr) <= len(b) and all(b[o + i] == x for i, x in enumerate(arr))


def _libre(b, o, n) -> bool:
    return all(x == 0xCC for x in b[o:o + n])


def _num(v: float) -> float:
    """Redondeo a 4 decimales con que el original rellena las casillas (`Math.round(v*1e4)/1e4`)."""
    return math.floor(v * 10000 + 0.5) / 10000


def _bloque(b, t):
    """`mov dword [eax], imm32 ; jmp destino` en t → (imm, destino), o None."""
    o = t - _B
    if o < 0 or o + 11 > len(b) or b[o] != 0xC7 or b[o + 1] != 0x00:
        return None
    if b[o + 6] == 0xE9:
        return _u32(b, o + 2), t + 11 + _i32(b, o + 7)
    return None


def _destinos(b):
    """Dirección del bloque de tarifa de cada categoría (0..8 por la tabla y «9 o más» por el ja)."""
    t = [_u32(b, _TABLA - _B + 4 * c) for c in range(_NC)]
    j = _JA - _B
    if b[j] != 0x0F or b[j + 1] != 0x87:
        return None
    t.append(_JA + 6 + _i32(b, j + 2))
    return t


def _modelo(semanas, R):
    """Qué divisor y qué modo representan las semanas y los factores guardados."""
    def cerca(a, c):
        return abs(a - c) <= 1e-4 * max(abs(a), abs(c))

    def div(a, c):
        try:
            return a / c
        except ZeroDivisionError:
            return math.inf if a else math.nan

    ni = [div(F_SEM[i], w * R[i]) for i, w in enumerate(semanas)]      # precio independiente de las semanas
    if all(math.isfinite(x) and cerca(x, ni[0]) for x in ni):
        return ni[0], True, False
    nc = [div(1, x) for x in R]                                           # precio proporcional a las semanas
    if all(math.isfinite(x) and cerca(x, nc[0]) for x in nc):
        return nc[0], False, False
    return 1, True, True


def _leer(b) -> dict | None:
    """Estado de la obra de gradas, o None si el ejecutable no es el que se conoce."""
    if len(b) != _TAM or b[0] != 0x4D or b[1] != 0x5A:
        return None
    if not _igual(b, _FUNC - _B, _SIG):
        return None
    semanas = []
    for va in _SEM:
        o = va - _B
        if b[o] != 0xC7 or b[o + 1] != 0x02:
            return None
        semanas.append(_u32(b, o + 2))
    t = _destinos(b)
    if not t:
        return None
    tarifas, usa_ch = [], False
    for c in range(_NCAT):
        bl = _bloque(b, t[c])
        if not bl:
            return None
        if not _compartido(t[c]) and _CUEVAS[c] + _B != t[c]:
            return None                                   # apunta a una zona desconocida del ejecutable
        if bl[1] == _CH1:
            if _compartido(t[c]):
                return None
            usa_ch = True
        elif bl[1] != _FIN:
            return None
        tarifas.append(_b2f(bl[0]))
    R = [1, 1, 1]
    if usa_ch:
        o1, o2 = _CH1 - _B, _CH2 - _B
        if not (_igual(b, o1, _CH1_COD) and _CH1 + 11 + _i32(b, o1 + 7) == _CH2 and _igual(b, o2, _CH2_COD)
                and _u32(b, o2 + 3) == _TAB and _igual(b, o2 + 7, _CH2_FIN)
                and _CH2 + 14 + _i32(b, o2 + 10) == _FIN):
            return None                                   # el código del factor no tiene el aspecto esperado
        R = [_b2f(_u32(b, _TAB - _B + 4 * i)) for i in range(3)]
    divisor, indep, personalizado = _modelo(semanas, R)
    return {"semanas": semanas, "tarifas": tarifas, "R": R, "usa_ch": usa_ch, "divisor": divisor,
            "indep": indep, "personalizado": personalizado}


def _factores(semanas, divisor, indep):
    return [_fr((F_SEM[i] / divisor) / w if indep else 1 / divisor) for i, w in enumerate(semanas)]


def _errores(semanas, tarifas, divisor) -> list[str]:
    e = []
    if len(semanas) != 3 or any(not _entero(x) or x < 1 or x > 260 for x in semanas):
        e.append("Las semanas tienen que ser números enteros entre 1 y 260.")
    if not (math.isfinite(divisor) and 0.01 <= divisor <= 1000):
        e.append("El divisor tiene que estar entre 0,01 y 1000.")
    if len(tarifas) != _NCAT or any(not (math.isfinite(x) and 0 < x <= 100000) for x in tarifas):
        e.append("Las tarifas tienen que ser números mayores que 0 (millones de pesetas por semana).")
    return e


def _entero(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and float(x).is_integer()


def _fabrica(b, r) -> None:
    """Deja la obra como de fábrica: semanas originales, huecos a 0xCC y saltos a los bloques compartidos."""
    t = _destinos(b)
    for i, w in enumerate(F_SEM):
        _p32(b, _SEM[i] - _B + 2, w)
    for c in range(_NCAT):
        if _compartido(t[c]):
            continue
        o = t[c] - _B
        b[o:o + 11] = b"\xCC" * 11
        if c < _NC:
            _p32(b, _TABLA - _B + 4 * c, _ORIG_T[c])
        else:
            _pi32(b, _JA - _B + 2, _ORIG_D - (_JA + 6))
    if r["usa_ch"]:
        for va, n in ((_CH1, 11), (_CH2, 14), (_TAB, 12)):
            b[va - _B:va - _B + n] = b"\xCC" * n


def _escribir(b, r, semanas, divisor, indep, tarifas) -> None:
    er = _errores(semanas, tarifas, divisor)
    if er:
        raise ErrorExe(f"Gradas: {er[0]}")
    semanas = [int(x) for x in semanas]
    R = _factores(semanas, divisor, indep)
    if any(not (x > 0 and math.isfinite(x)) for x in R):
        raise ErrorExe("Gradas: con esas semanas y ese divisor el factor de coste no es válido.")
    if semanas == F_SEM and all(x == 1 for x in R) and all(_fr(x) == _fr(F_TAR[i]) for i, x in enumerate(tarifas)):
        _fabrica(b, r)
        return
    # 1) TIEMPO: semanas de cada opción
    for i, w in enumerate(semanas):
        _p32(b, _SEM[i] - _B + 2, w)
    # 2) código del factor (CH1, CH2) y tabla de factores (TAB), en huecos de relleno
    o1, o2, ot = _CH1 - _B, _CH2 - _B, _TAB - _B
    mio1, mio2 = _igual(b, o1, _CH1_COD), _igual(b, o2, _CH2_COD)
    if not (mio1 or _libre(b, o1, 11)) or not (mio2 or _libre(b, o2, 14)) or not (r["usa_ch"] or _libre(b, ot, 12)):
        raise ErrorExe("Gradas: los huecos de relleno que hacen falta para el factor de coste no están libres.")
    b[o1:o1 + 7] = _CH1_COD
    _pi32(b, o1 + 7, _CH2 - (_CH1 + 11))
    b[o2:o2 + 3] = _CH2_COD
    _p32(b, o2 + 3, _TAB)
    b[o2 + 7:o2 + 10] = _CH2_FIN
    _pi32(b, o2 + 10, _FIN - (_CH2 + 14))
    for i, x in enumerate(R):
        _p32(b, ot + 4 * i, _f2b(x))
    # 3) DINERO: bloque de tarifa propio por categoría, que salta a CH1; la tabla de saltos (o el ja) a él
    for c in range(_NCAT):
        t = _destinos(b)[c]
        o = _CUEVAS[c]
        va = o + _B
        if _compartido(t) and not _libre(b, o, 11):
            raise ErrorExe(f"Gradas: el hueco de relleno de la categoría {c} no está libre.")
        b[o], b[o + 1] = 0xC7, 0x00
        _p32(b, o + 2, _f2b(tarifas[c]))
        b[o + 6] = 0xE9
        _pi32(b, o + 7, _CH1 - (va + 11))
        if _compartido(t):
            if c < _NC:
                _p32(b, _TABLA - _B + 4 * c, va)
            else:
                _pi32(b, _JA - _B + 2, va - (_JA + 6))


def campos(mb: bytes) -> list[dict] | None:
    c = Exe(mb)
    r = _leer(c.d)
    if r is None:
        return None
    pers = (" El ejecutable lleva ahora unos precios que no encajan con un divisor simple; al aplicar se "
            "sustituyen por el divisor que pongas." if r["personalizado"] else "")
    out = []
    for i, o in enumerate(_OPCIONES):
        out.append({"clave": f"semanas{i + 1}", "tipo": "int", "grupo": "Tiempo: duración de la obra",
                    "label": f"Semanas para {o}", "valor": r["semanas"][i], "fabrica": F_SEM[i], "min": 1, "max": 260,
                    "help": "Semanas que tarda la ampliación. Es independiente del dinero."})
    out.append({"clave": "divisor", "tipo": "decimal", "grupo": "Dinero: coste de la obra",
                "label": "Dividir el coste entre", "valor": _num(r["divisor"]), "fabrica": 1,
                "min": 0.01, "max": 1000, "paso": 0.1,
                "help": "El precio que calcula el juego se divide entre este número: con 1 pagas el precio "
                        "original, con 2 la mitad, con 10 la décima parte y con 0,5 el doble." + pers})
    out.append({"clave": "modo", "tipo": "opcion", "grupo": "Dinero: coste de la obra",
                "label": "Precio y semanas", "valor": "independiente" if r["indep"] else "proporcional",
                "fabrica": "independiente", "opciones": _MODOS,
                "help": "Independiente: el precio se calcula como en el original (con 20, 35 y 50 semanas) y "
                        "luego se divide. Proporcional: una obra más corta sale más barata."})
    for i, cat in enumerate(_CATEGORIAS):
        out.append({"clave": f"tarifa{i}", "tipo": "decimal", "grupo": "Ajuste fino: tarifa por categoría de club",
                    "label": f"{cat} (millones por semana)", "valor": _num(r["tarifas"][i]), "fabrica": F_TAR[i],
                    "min": 0.1, "max": 100000, "paso": 0.5,
                    "help": "Tarifa que el juego multiplica por las semanas según la categoría del club. "
                            "Normalmente no hace falta tocarla. Las zonas, el equipamiento y los servicios "
                            "no se tocan."})
    return out


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    b = c.d
    r = _leer(b)
    if r is None:
        raise ErrorExe("Gradas: no se reconoce la rutina de precios de las obras en este ejecutable.")
    claves = {f"semanas{i + 1}" for i in range(3)} | {"divisor", "modo"} | {f"tarifa{i}" for i in range(_NCAT)}
    if not claves & set(valores):
        return c.bytes()
    # lo que no viene en `valores` se queda como está (como lo rellena el original en sus casillas)
    semanas = [valores.get(f"semanas{i + 1}", r["semanas"][i]) for i in range(3)]
    divisor = float(valores.get("divisor", _num(r["divisor"])))
    modo = valores.get("modo", "independiente" if r["indep"] else "proporcional")
    if modo not in ("independiente", "proporcional"):
        raise ErrorExe("Gradas: modo desconocido.")
    tarifas = [float(valores.get(f"tarifa{i}", _num(r["tarifas"][i]))) for i in range(_NCAT)]
    _escribir(b, r, semanas, divisor, modo == "independiente", tarifas)
    return c.bytes()
