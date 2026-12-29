"""Comunitarios: qué nacionalidades cuentan como comunitarias en todo el juego.

De fábrica la lista va escrita en el código: la función que prepara la tabla de comunitarios (offset 808234) carga
la tabla (`mov ecx, [0xBB0C80]`) y pone a 1, país a país, la casilla de cada código (`mov [ecx+código], al`). El
ajuste sustituye esa lista ENTERA: escribe en una cueva (offset 6718659, 1024 bytes) la misma secuencia con los
países elegidos y un `jmp` de vuelta al final de la lista (808407), y pone al principio de la función un `jmp` a la
cueva. Códigos < 128 con `88 41 cc`; mayores, con `88 81 + 4 bytes`.

Estados que reconoce (los mismos que el editor de 2001): de fábrica; con la tabla personalizada; y el parche de la
primera versión del script de la comunidad (un salto al final de la lista que AÑADÍA países). Cualquier otro: no se
toca.

Portado del editor de 2001: mismas comprobaciones, misma cueva, mismos bytes (`tests/test_pcf2001_ajustes.py`).
"""
from __future__ import annotations

from ._comun import destino_salto, exige_pe, le32
from ._paises import opciones_paises
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "comunitarios"
TITULO = "Comunitarios"
DESCRIPCION = ("Elige qué nacionalidades cuentan como comunitarias en todas las competiciones. Los demás jugadores "
               "son extracomunitarios y cuentan para los cupos.")

SITIO, SITIO_VA = 808234, 5002538
ULTIMO = 808398
VUELTA, VUELTA_VA = 808407, 5002711
CUEVA, CUEVA_VA, CUEVA_TAM = 6718659, 10912963, 1024
TAM_MIN = 6721536
_SITIO_ORIG = bytes([139, 13, 128, 12, 187, 0, 176, 1, 136, 65, 2])
_CABEZA = bytes([139, 13, 128, 12, 187, 0])
_ULTIMO_ORIG = bytes([139, 13, 128, 12, 187, 0, 136, 65, 53])
_VUELTA_ORIG = bytes([139, 21, 112, 12, 187, 0])
_CUEVA_CAB = bytes([139, 13, 128, 12, 187, 0, 176, 1])


def _en_linea(code: bytes, fin: int) -> set[int]:
    ids, i = set(), 0
    while i < fin:
        if code[i] == 0xE9:
            i += 5
        elif code[i] == 0x88 and code[i + 1] in (0x41, 0x42):
            ids.add(code[i + 2])
            i += 3
        else:
            i += 1
    return ids


def _de_cueva(cueva: bytes, ini: int) -> set[int] | None:
    ids, i = set(), ini
    while i + 5 <= len(cueva):
        b = cueva[i]
        if b == 0x88 and cueva[i + 1] == 0x41:
            ids.add(cueva[i + 2])
            i += 3
        elif b == 0x88 and cueva[i + 1] == 0x81:
            ids.add(int.from_bytes(cueva[i + 2:i + 6], "little", signed=True))
            i += 6
        elif b == 0xE9:
            return ids if destino_salto(cueva, i, CUEVA_VA + i) == VUELTA_VA else None
        else:
            return None
    return None


def estado(mb: bytes) -> tuple[str, set[int]] | str:
    """('original'|'propia'|'antigua', países) o el motivo por el que no se reconoce."""
    if len(mb) < TAM_MIN:
        return "El fichero es demasiado pequeño para ser el manager.exe de PCF 2001."
    code = mb[SITIO:VUELTA + len(_VUELTA_ORIG)]
    cueva = mb[CUEVA:CUEVA + CUEVA_TAM]
    fin, ult = VUELTA - SITIO, ULTIMO - SITIO
    if code[fin:fin + len(_VUELTA_ORIG)] != _VUELTA_ORIG:
        return "El código del ejecutable no coincide con la versión esperada."
    if code[0] == 0xE9:
        if destino_salto(code, 0, SITIO_VA) == CUEVA_VA and cueva[:len(_CUEVA_CAB)] == _CUEVA_CAB:
            ids = _de_cueva(cueva, len(_CUEVA_CAB))
            if ids is None:
                return "La tabla de comunitarios del ejecutable tiene un formato no reconocido."
            return "propia", ids
        return "La zona de la tabla de comunitarios fue modificada por otra herramienta."
    if code[:len(_SITIO_ORIG)] != _SITIO_ORIG:
        return "El código del ejecutable no coincide con la versión esperada."
    ids = _en_linea(code, fin)
    if code[ult] == 0xE9:
        if destino_salto(code, ult, SITIO_VA + ult) == CUEVA_VA and cueva[:len(_ULTIMO_ORIG)] == _ULTIMO_ORIG:
            extra = _de_cueva(cueva, len(_CABEZA))
            if extra is None:
                return "La tabla de comunitarios del ejecutable tiene un formato no reconocido."
            return "antigua", ids | extra
        return "La zona de la tabla de comunitarios fue modificada por otra herramienta."
    if code[ult:ult + len(_ULTIMO_ORIG)] == _ULTIMO_ORIG:
        if any(cueva):
            return "El hueco libre del ejecutable ya está ocupado por otra herramienta."
        return "original", ids
    return "El código del ejecutable no coincide con la versión esperada."


def lista_interna(mb: bytes) -> list[int]:
    """Los códigos que la función de fábrica marca como comunitarios."""
    return sorted(_en_linea(mb[SITIO:VUELTA], VUELTA - SITIO))


def _cueva(ids: list[int]) -> bytes:
    out = bytearray(_CUEVA_CAB)
    for i in ids:
        out += bytes([0x88, 0x41, i]) if i < 128 else bytes([0x88, 0x81]) + le32(i)
    va = CUEVA_VA + len(out)
    out += b"\xE9" + le32(VUELTA_VA - (va + 5))
    return bytes(out)


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    e = estado(mb)
    if not isinstance(e, tuple):
        return None
    actual = sorted(e[1])
    interna = lista_interna(mb)
    return [{"clave": "paises", "tipo": "paises", "label": "Países comunitarios", "valor": actual,
             "fabrica": interna, "opciones": opciones_paises(set(actual) | set(interna)),
             "presets": {"Lista de fábrica": interna},
             "help": "La lista sustituye entera a la de fábrica. Para cada liga se pueden añadir excepciones (ajuste "
                     "«Comunitarios por liga»)."}]


def aplicar(mb: bytes, valores: dict) -> bytes:
    e = estado(mb)
    if not isinstance(e, tuple):
        raise ErrorExe("Comunitarios: " + e)
    if "paises" not in valores:
        return mb
    try:
        ids = sorted({int(x) for x in valores["paises"]})
    except (TypeError, ValueError):
        raise ErrorExe("Comunitarios: la lista de países tiene que ser de códigos numéricos.")
    if any(i < 0 or i > 0x7FFFFFFF for i in ids):
        raise ErrorExe("Comunitarios: código de país no válido.")
    cueva = _cueva(ids)
    if len(cueva) > CUEVA_TAM:
        raise ErrorExe("Comunitarios: hay demasiados países para el hueco disponible en el ejecutable.")
    b = bytearray(mb)
    b[CUEVA:CUEVA + CUEVA_TAM] = cueva + bytes(CUEVA_TAM - len(cueva))
    if e[0] != "propia":
        b[SITIO:SITIO + 6] = b"\xE9" + le32(CUEVA_VA - (SITIO_VA + 5)) + b"\x90"
    return bytes(b)
