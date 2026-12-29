"""PCF Selección Española Europa 2000: que el juego respete el dorsal de la ficha (parche de DATOS del manager.exe).

De fábrica el juego tira el dorsal de la ficha (`jug99022.fdi`, el que carga en +0xF0 del jugador) y le pone el puesto
de la alineación: en FUN_00481c00 (0x48209c) y FUN_00484780 (0x48485a) pregunta a la competición del equipo, por su
método virtual +0x9c, si tiene «dorsales fijos»; las de las selecciones dicen que no y el dorsal pasa a ser el puesto.

Las selecciones juegan en la competición 10000, que el juego crea con una de dos clases según DAT_008312f8 (el que
crea las competiciones; comprobado además trazando las llamadas a 0x6A6060 desde 0x48209A y 0x4847AC,
27-dic-2026: la vtable que llega es siempre una de estas dos):
- vtable 0x7A966C: fase de clasificación;
- vtable 0x7A9858: fase final.
En las dos, la entrada +0x9c apunta a 0x6A6060 (`xor al, al; ret`). El parche la cambia por 0x6A13B0
(`mov al, 1; ret`), la que ya usan las dos clases del juego que sí tienen dorsales fijos. Son 8 bytes de datos en
.rdata: no se toca ni una instrucción, así que vale igual en el juego original (Windows, Wine) y en un lanzador, que
traduce el código pero lee las vtables de la memoria del exe.

Con la casilla apagada el exe se queda idéntico al del CD (byte a byte). Lo que trae encender la casilla:
- el juego usa el dorsal de la ficha en alineación, ficha y partido;
- al convocar dentro del juego, FUN_0049f500 reasigna el dorsal si choca o pasa de 50 (como en los clubes);
- según el código (FUN_0040eeb0, que arma el menú del equipo), puede aparecer la opción «DORSALES» (pantalla de 1 a
  50) como en los clubes; no se ha visto en el menú de la alineación.
"""
from __future__ import annotations

import struct

BASE = 0x400000                   # .rdata del exe: offset en fichero = dirección - 0x400000
VTABLES = {0x7A966C: "fase de clasificación", 0x7A9858: "fase final"}
METODO = 0x9C                     # «¿dorsales fijos?»
SIN_DORSALES = 0x6A6060           # xor al, al; ret
CON_DORSALES = 0x6A13B0           # mov al, 1; ret
SITIOS = tuple(vt + METODO - BASE for vt in VTABLES)
TAMANO_EXE = 4_403_200
DORSAL_MIN, DORSAL_MAX = 1, 50    # la pantalla «DORSALES» del juego y FUN_0049f500


def _lee(exe: bytes) -> list[int]:
    return [struct.unpack_from("<I", exe, o)[0] for o in SITIOS]


def estado(exe: bytes) -> str | None:
    """'original' (de fábrica), 'parcheado' o None (no es el manager.exe de Europa 2000 o está tocado ahí)."""
    if len(exe) != TAMANO_EXE:
        return None
    v = _lee(exe)
    if all(x == SIN_DORSALES for x in v):
        return "original"
    if all(x == CON_DORSALES for x in v):
        return "parcheado"
    return None


def aplica(exe: bytes) -> bytes:
    """El exe con dorsales fijos. Solo cambian los 8 bytes de las dos entradas."""
    e = estado(exe)
    if e is None:
        raise ValueError("el manager.exe no es el de Europa 2000: no se le pueden poner dorsales fijos")
    b = bytearray(exe)
    for o in SITIOS:
        struct.pack_into("<I", b, o, CON_DORSALES)
    return bytes(b)


def quita(exe: bytes) -> bytes:
    """El exe como de fábrica en esas dos entradas."""
    if estado(exe) is None:
        raise ValueError("el manager.exe no es el de Europa 2000")
    b = bytearray(exe)
    for o in SITIOS:
        struct.pack_into("<I", b, o, SIN_DORSALES)
    return bytes(b)


ZONAS = tuple((o, o + 4) for o in SITIOS)


def solo_parche(antes: bytes, despues: bytes) -> bool:
    """¿Lo único que cambia son las dos entradas? (la comprobación byte a byte de antes de guardar)"""
    if len(antes) != len(despues):
        return False
    for i, (x, y) in enumerate(zip(antes, despues)):
        if x != y and not any(a <= i < z for a, z in ZONAS):
            return False
    return True
