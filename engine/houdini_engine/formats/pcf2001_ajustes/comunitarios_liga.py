"""Comunitarios por liga: países que, SOLO en una liga, no cuentan como extracomunitarios.

Cada competición del juego es una clase con su tabla de métodos (vtable), y el método de la casilla 50 (+200 bytes)
decide si un país es comunitario en ella. De fábrica todas apuntan a la misma función (0x5DB690 = 6141584), que
consulta la lista general. El ajuste escribe, por liga, una función nueva en una cueva (offset 6719683, 1024 bytes):
si el país es uno de los de la excepción devuelve 0 (no es extracomunitario); si no, llama a la consulta general
(0x4C5FB0) y devuelve 1 solo si esta dice que no es comunitario. Todas las clases (divisiones) de una liga apuntan a la misma función; una liga sin excepciones
vuelve a la de fábrica. Cada función empieza alineada a 16 bytes.

Útil, por ejemplo, para que en la liga inglesa los escoceses, galeses e irlandeses del norte no cuenten como
extranjeros, o para la doble nacionalidad de los brasileños en Portugal.

Portado del editor de 2001: mismas comprobaciones, mismas funciones, mismos bytes (`tests/test_pcf2001_ajustes.py`).

CUPO DE EXTRANJEROS (propio de Houdini; la idea, del mod «Ligas del Mundo» de queque): por liga, la casilla
`<LIGA>_extranjeros` hace que cuenten TODOS los jugadores de fuera del país de la liga, comunitarios o no (como en
Argentina), y no solo los extracomunitarios. Va en la misma casilla 50, así que no choca con las excepciones: la
función nueva devuelve 0 para el propio país y para los países de la excepción (p. ej. doble nacionalidad) y 1 para
el resto (`mov eax,1` en vez de la consulta general). Los mods que ya tenían excepciones no cambian: sin la casilla,
la función es la de siempre, byte a byte. El tope sigue siendo el de «Extracomunitarios por liga».
"""
from __future__ import annotations

from ._comun import exige_pe, le32, u32
from ._paises import opciones_paises
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "comunitarios_liga"
TITULO = "Comunitarios por liga"
DESCRIPCION = ("Países que, solo en la liga de un país, no cuentan como extracomunitarios (además de los "
               "comunitarios de siempre). Abajo, por liga, «El cupo cuenta a todos los extranjeros»: entonces cuentan "
               "todos los jugadores de fuera de ese país, comunitarios o no, salvo los de su lista. El tope es el de "
               "«Extracomunitarios por liga», y el aviso del juego dice «extranjeros».")

IMAGE_BASE = 0x400000
CASILLA = 200                     # método 50 de la vtable
ORIGINAL = 6141584
CONSULTA = 5005232
ZONA, ZONA_VA, ZONA_TAM = 6719683, 10913987, 1024
TAM_MIN = 6721536
_PROLOGO = bytes([0x8B, 0x44, 0x24, 0x04, 0x25, 0xFF, 0xFF, 0x00, 0x00])   # mov eax,[esp+4] / and eax,0xFFFF

# país de cada liga (para el cupo de extranjeros)
PAIS = {"ESPANA": 22, "ITALIA": 36, "PORTUGAL": 47, "FRANCIA": 24, "INGLATERRA": 30, "ALEMANIA": 2,
        "BELGICA": 12, "PAISES_BAJOS": 27, "ESCOCIA": 19}
_EXTRANJEROS = bytes([0xB8, 1, 0, 0, 0, 0xC2, 0x04, 0x00])   # mov eax,1 / ret 4: cuenta todo el que no es excepción

# (clave, nombre, vtables de sus clases), en el orden del editor de 2001 (decide dónde va cada función)
LIGAS = [
    ("ESPANA", "España", (10995312, 10996012, 10996704, 10997496, 10994792, 10998288)),
    ("ITALIA", "Italia", (10984876, 10985472, 10986396, 10987164, 10988032, 10998916)),
    ("PORTUGAL", "Portugal", (11007748, 11008872, 11027940, 11028536)),
    ("FRANCIA", "Francia", (11014492, 11015616, 11025708, 11026304)),
    ("INGLATERRA", "Inglaterra", (10974108, 10974736, 10976840, 10977652, 10978564, 10973588, 10999956,
                                  10999436)),
    ("ALEMANIA", "Alemania", (11009996, 11011120, 11012244, 11013368, 11026824, 11027420, 11039532)),
    ("BELGICA", "Bélgica", (11000996, 11002120, 11031292, 11031888)),
    ("PAISES_BAJOS", "Países Bajos", (11003244, 11004368, 11030176, 11030772)),
    ("ESCOCIA", "Escocia", (11005492, 11006620, 11029056, 11029656)),
]


def _casilla(vt: int) -> int:
    return vt + CASILLA - IMAGE_BASE


def _lee_funcion(zona: bytes, i: int, extranjeros: list | None = None) -> set[int] | None:
    """Los países de la excepción. Si se pasa `extranjeros` (lista), se le añade True cuando la función es la del
    cupo de extranjeros (y entonces el propio país, que va el primero, no cuenta como excepción)."""
    if not (0 <= i and i + len(_PROLOGO) <= len(zona)) or zona[i:i + len(_PROLOGO)] != _PROLOGO:
        return None
    ids, orden, j = set(), [], i + len(_PROLOGO)
    while j + 11 <= len(zona) and zona[j] == 0x3D:            # cmp eax, imm32 / je
        if zona[j + 5] != 0x0F or zona[j + 6] != 0x84:
            return None
        v = int.from_bytes(zona[j + 1:j + 5], "little", signed=True)
        ids.add(v)
        orden.append(v)
        j += 11
    if zona[j:j + len(_EXTRANJEROS)] == _EXTRANJEROS:
        if extranjeros is None or not orden:
            return None
        extranjeros.append(True)
        ids.discard(orden[0])
        return ids
    return ids or None


def estado(mb: bytes, modos: dict | None = None) -> dict[str, set[int]] | str:
    """{liga: países de la excepción} o el motivo por el que no se reconoce. Con `modos` (dict), se rellena
    {liga: True} para las ligas con el cupo de extranjeros."""
    if len(mb) < TAM_MIN:
        return "El fichero es demasiado pequeño para ser el manager.exe de PCF 2001."
    zona = mb[ZONA:ZONA + ZONA_TAM]
    out = {}
    for clave, nombre, vts in LIGAS:
        ptrs = {u32(mb, _casilla(vt)) for vt in vts}
        if len(ptrs) != 1:
            return f"Las clases de {nombre} no tienen la misma regla (parche de otra herramienta)."
        p = ptrs.pop()
        if p == ORIGINAL:
            out[clave] = set()
            continue
        if not ZONA_VA <= p < ZONA_VA + ZONA_TAM:
            return f"La regla de {nombre} apunta a una dirección inesperada (versión no soportada)."
        ex: list = []
        ids = _lee_funcion(zona, p - ZONA_VA, ex)
        if ids is None:
            return f"La función de excepciones de {nombre} tiene un formato no reconocido."
        out[clave] = ids
        if ex and modos is not None:
            modos[clave] = True
    return out


def _funcion(va: int, ids: list[int], pais: int | None = None) -> bytes:
    """La función de la casilla 50. Con `pais`, la del cupo de extranjeros: el propio país va el primero."""
    out = bytearray(_PROLOGO)
    arreglos = []
    for i in ([pais] if pais is not None else []) + [x for x in ids if x != pais]:
        out += b"\x3D" + le32(i) + b"\x0F\x84"                 # cmp eax, país / je no_cuenta
        arreglos.append(len(out))
        out += bytes(4)
    if pais is not None:
        out += _EXTRANJEROS                                    # cuenta cualquier otro país
        falso = len(out)
        out += bytes([0x33, 0xC0, 0xC2, 0x04, 0x00])          # no_cuenta: xor eax,eax / ret 4
        for a in arreglos:
            out[a:a + 4] = le32(falso - (a + 4))
        return bytes(out)
    out += b"\x50"                                            # push eax
    llamada = len(out)
    out += b"\xE8" + le32(CONSULTA - (va + llamada + 5))      # call consulta general
    out += bytes([0x83, 0xC4, 0x04])                          # add esp, 4
    out += bytes([0xF6, 0xD8, 0x1B, 0xC0, 0x40])              # 1 = extracomunitario si la consulta dice que no es comunitario
    out += bytes([0xC2, 0x04, 0x00])                          # ret 4
    falso = len(out)
    out += bytes([0x33, 0xC0, 0xC2, 0x04, 0x00])              # no_cuenta: xor eax,eax / ret 4
    for a in arreglos:
        out[a:a + 4] = le32(falso - (a + 4))
    return bytes(out)


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    modos: dict = {}
    e = estado(mb, modos)
    if not isinstance(e, dict):
        return None
    todos = set().union(*e.values())
    ops = opciones_paises(todos)
    out = []
    for clave, nombre, _ in LIGAS:
        out.append({"clave": clave, "tipo": "paises", "label": f"Liga de {nombre}", "valor": sorted(e[clave]),
                    "fabrica": [], "opciones": ops,
                    "help": f"Países que en la liga de {nombre} (todas sus divisiones) cuentan como comunitarios."})
        out.append({"clave": f"{clave}_extranjeros", "tipo": "bool", "grupo": f"Liga de {nombre}",
                    "label": "El cupo cuenta a todos los extranjeros", "valor": bool(modos.get(clave)),
                    "fabrica": False, "help": ""})
    return out


def aplicar(mb: bytes, valores: dict) -> bytes:
    modos: dict = {}
    e = estado(mb, modos)
    if not isinstance(e, dict):
        raise ErrorExe("Comunitarios por liga: " + e)
    if not any(k in valores or f"{k}_extranjeros" in valores for k, _n, _v in LIGAS):
        return mb
    reglas = {k: set(e[k]) for k, _n, _v in LIGAS}
    extranjeros = {k: bool(valores.get(f"{k}_extranjeros", modos.get(k, False))) for k, _n, _v in LIGAS}
    for k, v in valores.items():
        if k in reglas:
            try:
                reglas[k] = {int(x) for x in (v or [])}
            except (TypeError, ValueError):
                raise ErrorExe("Comunitarios por liga: la lista de países tiene que ser de códigos numéricos.")
    zona = bytearray(ZONA_TAM)
    destino, cursor = {}, 0
    for clave, _nombre, _vts in LIGAS:
        ids = sorted(reglas[clave])
        if not ids and not extranjeros[clave]:
            destino[clave] = ORIGINAL
            continue
        if any(i < 0 or i > 0x7FFFFFFF for i in ids):
            raise ErrorExe("Comunitarios por liga: código de país no válido.")
        cod = _funcion(ZONA_VA + cursor, ids, PAIS[clave] if extranjeros[clave] else None)
        if cursor + len(cod) > ZONA_TAM:
            raise ErrorExe("Comunitarios por liga: hay demasiadas excepciones para el hueco disponible.")
        zona[cursor:cursor + len(cod)] = cod
        destino[clave] = ZONA_VA + cursor
        cursor += (len(cod) + 15) & ~15
    b = bytearray(mb)
    b[ZONA:ZONA + ZONA_TAM] = zona
    for clave, _nombre, vts in LIGAS:
        for vt in vts:
            b[_casilla(vt):_casilla(vt) + 4] = le32(destino[clave])
    return bytes(b)
