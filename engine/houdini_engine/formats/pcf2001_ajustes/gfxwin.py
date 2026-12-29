"""Corrección de estabilidad gráfica en gfxwin.dll (la librería gráfica del juego, v1.0.0.1).

Evita cierres inesperados al liberar imágenes: en el offset 423314 la librería hace `mov ecx, [esi+38h]` y llama a
un método de ese objeto (`push eax` / `mov edx, [ecx]` / `call [edx+60h]`) aunque el puntero no sea válido. La
corrección lo desvía (`jmp` + 4 `nop`) a una cueva de 22 bytes en el relleno del final de .text (offset 770304) que
repite esas instrucciones solo si el puntero es una dirección (≥ 0x10000) y vuelve (offset 423323). Quitarla
devuelve los bytes de fábrica y deja la cueva a cero.

No toca el manager.exe: se aplica a la gfxwin.dll que va en la descarga junto a él (`DLL`). Solo si la librería
es la que se conoce (los 9 bytes de fábrica y la cueva vacía, o la corrección ya puesta).

Portado del editor de 2001: mismas comprobaciones, mismos bytes (`tests/test_pcf2001_ajustes.py`).
"""
from __future__ import annotations

from ._comun import exige_pe, le32
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "gfxwin"
TITULO = "Estabilidad gráfica (gfxwin.dll)"
DESCRIPCION = ("Corrige en gfxwin.dll un fallo que cierra el juego de golpe al liberar imágenes. Recomendado; va en "
               "la descarga junto al manager.exe.")
DLL = "gfxwin.dll"

SITIO, VUELTA, CUEVA = 423314, 423323, 770304
TAM_MIN = 774144
ORIGINAL = bytes([0x8B, 0x4E, 0x38, 0x50, 0x8B, 0x11, 0xFF, 0x52, 0x60])


def _cueva() -> bytes:
    c = bytes([0x8B, 0x4E, 0x38,                         # mov ecx, [esi+38h]
               0x81, 0xF9, 0x00, 0x00, 0x01, 0x00,       # cmp ecx, 10000h
               0x72, 0x06,                               # jb vuelta
               0x50, 0x8B, 0x11, 0xFF, 0x52, 0x60,       # push eax / mov edx,[ecx] / call [edx+60h]
               0xE9])                                    # vuelta: jmp
    return c + le32(VUELTA - (CUEVA + len(c) + 4))


def _salto() -> bytes:
    return b"\xE9" + le32(CUEVA - (SITIO + 5)) + b"\x90" * 4


def estado(dll: bytes) -> bool | str:
    """True = corregida, False = de fábrica, o el motivo por el que no se reconoce."""
    if len(dll) < TAM_MIN:
        return "El fichero es demasiado pequeño para ser la gfxwin.dll esperada."
    c = _cueva()
    if dll[SITIO:SITIO + len(ORIGINAL)] == ORIGINAL and not any(dll[CUEVA:CUEVA + len(c)]):
        return False
    if dll[SITIO:SITIO + 9] == _salto() and dll[CUEVA:CUEVA + len(c)] == c:
        return True
    return "Esta versión de gfxwin.dll no es la esperada (v1.0.0.1): no se modifica."


def campos(dll: bytes) -> list[dict] | None:
    exige_pe(dll)
    e = estado(dll)
    if not isinstance(e, bool):
        return None
    return [{"clave": "corregir", "tipo": "bool", "label": "Corregir gfxwin.dll (recomendado)", "valor": e,
             "fabrica": False,
             "help": "Evita cierres inesperados del juego al liberar imágenes. Cambia 9 bytes de la librería y añade "
                     "22 en un hueco libre; nada más."}]


def aplicar(dll: bytes, valores: dict) -> bytes:
    e = estado(dll)
    if not isinstance(e, bool):
        raise ErrorExe("gfxwin.dll: " + e)
    if "corregir" not in valores or bool(valores["corregir"]) == e:
        return dll
    b = bytearray(dll)
    c = _cueva()
    if valores["corregir"]:
        b[CUEVA:CUEVA + len(c)] = c
        b[SITIO:SITIO + 9] = _salto()
    else:
        b[SITIO:SITIO + 9] = ORIGINAL
        b[CUEVA:CUEVA + len(c)] = bytes(len(c))
    return bytes(b)
