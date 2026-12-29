"""Dorsales hasta el 99 (PCF 2001).

De fábrica el juego trabaja con dorsales del 1 al 50, en dos sitios:

* **La regla al incorporar un jugador** (0x4BEC80): si su dorsal ya está ocupado en la plantilla o pasa de 50, le pone
  el primero libre. Aquí el tope pasa de 50 a 99 (`cmp eax,50` → `cmp eax,99`).
* **La pantalla «Dorsales»** (la ventana se crea en 0x431FA0; `ayuda\\dorsales.htm`). Guarda sus 50 botones dentro del
  propio objeto (0x184 bytes cada uno, desde +0x251C). El ajuste agranda el objeto de 0xBA68 a 0xBA68 + 99 × 0x184
  bytes, construye ahí 99 botones y apunta a ese bloque nuevo todos los sitios que usan los botones: constructor,
  destructor, la limpieza si el constructor falla, la maquetación, el pintado y el clic (con sus topes de 50 → 99),
  y el mapa de mensajes de la ventana, que solo pasaba el clic de los controles de los dorsales 1 a 50.
  El bloque viejo queda sin usar; el resto del objeto no se mueve. La rejilla ya es de 10 por fila, así que los 99
  botones ocupan 10 filas en lugar de 5, debajo de las que ya había.

Todo son cambios del mismo tamaño en el código que ya existe (inmediatos y desplazamientos); no hay código nuevo.
Además, la pantalla de fábrica no comprueba que el dorsal de un jugador sea ≤ 50 al pintarlo: un dorsal del 51 al 99
escribía fuera de los 50 botones. Con el ajuste puesto eso ya no pasa.

Ajuste propio de Houdini. La idea de ampliar los dorsales viene del mod «Ligas del Mundo» de queque.
"""
from __future__ import annotations

from ._comun import es_2001, exige_pe
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "dorsales"
TITULO = "Dorsales hasta el 99"
DESCRIPCION = ("De fábrica el juego solo deja dorsales del 1 al 50: al fichar a un jugador con un dorsal mayor le pone "
               "el primero libre, y la pantalla «Dorsales» tiene 50 botones. Con esto se llega al 99.")

IMAGE_BASE = 0x400000
TAM_VIEJO, BOTON, VIEJO = 0xBA68, 0x184, 0x251C
N_VIEJO, N_NUEVO = 50, 99
NUEVO = TAM_VIEJO                      # el bloque nuevo va al final del objeto
TAM_NUEVO = TAM_VIEJO + N_NUEVO * BOTON

# (VA, bytes de fábrica, bytes con el ajuste)
def _d32(v: int) -> bytes:
    return (v & 0xFFFFFFFF).to_bytes(4, "little")


SITIOS = [
    (0x431FBC, b"\x68" + _d32(TAM_VIEJO), b"\x68" + _d32(TAM_NUEVO)),          # new(tamaño del objeto)
    (0x43205A, bytes([0x6A, N_VIEJO]), bytes([0x6A, N_NUEVO])),                # constructor: cuántos botones
    (0x43205C, b"\x8D\x86" + _d32(VIEJO), b"\x8D\x86" + _d32(NUEVO)),          #   ... y dónde
    (0x432506, bytes([0x6A, N_VIEJO]), bytes([0x6A, N_NUEVO])),                # destructor
    (0x432508, b"\x8D\x8F" + _d32(VIEJO), b"\x8D\x8F" + _d32(NUEVO)),
    (0x9E075F, bytes([0x6A, N_VIEJO]), bytes([0x6A, N_NUEVO])),                # limpieza si falla el constructor
    (0x9E076C, b"\x05" + _d32(VIEJO), b"\x05" + _d32(NUEVO)),
    (0x432969, b"\x8D\xAE" + _d32(VIEJO), b"\x8D\xAE" + _d32(NUEVO)),          # maquetación de la rejilla
    (0x432A20, bytes([0x83, 0xF9, N_VIEJO]), bytes([0x83, 0xF9, N_NUEVO])),
    (0x432A4E, bytes([0x83, 0xF8, N_VIEJO]), bytes([0x83, 0xF8, N_NUEVO])),    # marcar los dorsales ocupados
    (0x432A5B, b"\x8B\x84\x96" + _d32(VIEJO + 0x80), b"\x8B\x84\x96" + _d32(NUEVO + 0x80)),
    (0x432A65, b"\x8D\x8C\x96" + _d32(VIEJO), b"\x8D\x8C\x96" + _d32(NUEVO)),
    (0x432BA2, b"\x8D\x8C\x8E" + _d32(VIEJO - BOTON), b"\x8D\x8C\x8E" + _d32(NUEVO - BOTON)),   # botón del dorsal
    (0x432C22, b"\x8D\x8C\x96" + _d32(VIEJO - BOTON), b"\x8D\x8C\x96" + _d32(NUEVO - BOTON)),   # (índice = dorsal)
    (0x432C6B, b"\x8D\x8C\x8E" + _d32(VIEJO - BOTON), b"\x8D\x8C\x8E" + _d32(NUEVO - BOTON)),
    (0x432CB9, bytes([0x83, 0xF8, N_VIEJO]), bytes([0x83, 0xF8, N_NUEVO])),    # clic en un dorsal
    (0x432CCC, b"\x8B\x94\x8E" + _d32(VIEJO + 0x80), b"\x8B\x94\x8E" + _d32(NUEVO + 0x80)),
    (0x432CD3, b"\x8D\x8C\x8E" + _d32(VIEJO), b"\x8D\x8C\x8E" + _d32(NUEVO)),
    (0x4BECFC, bytes([0x83, 0xF8, N_VIEJO]), bytes([0x83, 0xF8, N_NUEVO])),    # regla al incorporar un jugador
    # mapa de mensajes de la ventana (0xA6D9A8: código, primer id, último id, función): los botones son los
    # controles 0x12C.. (0x12B + dorsal); el clic y el paso del ratón solo llegaban hasta el 0x15D (dorsal 50)
    (0xA6D9B0, _d32(0x12B + N_VIEJO), _d32(0x12B + N_NUEVO)),                  # clic
    (0xA6D9C0, _d32(0x12B + N_VIEJO), _d32(0x12B + N_NUEVO)),                  # paso del ratón
]


def _o(va: int) -> int:
    return va - IMAGE_BASE


def estado(mb: bytes) -> str:
    """'fabrica', 'puesto' o 'incompatible'."""
    if not es_2001(mb):
        return "incompatible"
    fab = all(mb[_o(va):_o(va) + len(a)] == a for va, a, _b in SITIOS)
    if fab:
        return "fabrica"
    if all(mb[_o(va):_o(va) + len(b)] == b for va, _a, b in SITIOS):
        return "puesto"
    return "incompatible"


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    e = estado(mb)
    if e == "incompatible":
        return None
    return [{"clave": "activo", "tipo": "bool", "label": "Dorsales del 1 al 99", "valor": e == "puesto",
             "fabrica": False,
             "help": "Apagado por defecto. La pantalla «Dorsales» pasa a tener 99 botones (10 filas) y el juego "
                     "respeta los dorsales hasta el 99 al fichar. Vale para partidas empezadas."}]


def aplicar(mb: bytes, valores: dict) -> bytes:
    if "activo" not in valores:
        return mb
    e = estado(mb)
    if e == "incompatible":
        raise ErrorExe("Dorsales hasta el 99: el manager.exe no es el de fábrica en esta parte (parche de otra "
                       "herramienta o versión no soportada).")
    b = bytearray(mb)
    poner = bool(valores.get("activo"))
    for va, a, n in SITIOS:
        nuevo = n if poner else a
        b[_o(va):_o(va) + len(nuevo)] = nuevo
    return bytes(b)
