"""PCF Selección Española Europa 2000: quién juega la clasificación y en qué grupo (tablas de datos de manager.exe).

El molde del juego (no se cambia: el código lo da por hecho):
- 51 selecciones: 2 anfitriones, que van directos a la fase final, y 49 en 9 grupos de clasificación de tamaños fijos
  5, 6, 5, 6, 5, 5, 6, 5 y 6.
- Fase final de 16 en 4 grupos. Con la opción «Clasificación real» el juego usa la fase final de 1999-2000 tal cual
  (`FINAL`).

Las tablas (comprobadas en el manager.exe del CD, 4.403.200 bytes; cada valor es el código de país, que en Houdini es
también el id de la selección):
- `TABLA_A` (u32 ×51 y un 0 detrás): los 2 anfitriones y después los 49 de los grupos, en orden.
- `TABLA_B` (u16): los 9 grupos, cada uno cerrado con un 0 (49 + 9 = 58 valores).
- `FINAL` (u16 ×16): la fase final real, 4 grupos de 4.
No hay más copias en el exe (buscadas byte a byte). Cambiar países es cambiar números del mismo tamaño en su sitio:
el exe no crece ni se toca código.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

TABLA_A = 0x3AFDA0
TABLA_B = 0x423D7C
FINAL = 0x423DF0
TAMANO_EXE = 4_403_200
TAMANOS = (5, 6, 5, 6, 5, 5, 6, 5, 6)
N_GRUPOS = len(TAMANOS)
N_CLASIFICACION = sum(TAMANOS)              # 49
N_FINAL = 16
ESPANA = 22
# Las tablas tal como vienen en el CD (para reconocer el exe y para «volver al original»)
ANFITRIONES_CD = (12, 27)
GRUPOS_CD = ((36, 18, 54, 45, 7), (44, 21, 26, 112, 1, 62), (2, 55, 23, 32, 42), (24, 56, 50, 33, 114, 75),
             (53, 30, 46, 11, 38), (22, 35, 5, 15, 187), (49, 47, 20, 29, 6, 77), (58, 31, 17, 39, 40),
             (48, 19, 9, 37, 90, 34))
FINAL_CD = (2, 49, 47, 30, 12, 53, 55, 36, 22, 44, 58, 21, 24, 18, 27, 48)


@dataclass
class Grupos:
    anfitriones: list[int]
    grupos: list[list[int]]
    final: list[int] = field(default_factory=list)

    def todas(self) -> list[int]:
        return list(self.anfitriones) + [c for g in self.grupos for c in g]

    def copia(self) -> "Grupos":
        return Grupos(list(self.anfitriones), [list(g) for g in self.grupos], list(self.final))


def del_cd() -> Grupos:
    return Grupos(list(ANFITRIONES_CD), [list(g) for g in GRUPOS_CD], list(FINAL_CD))


def es_el_del_cd(exe: bytes) -> bool:
    """¿Es el manager.exe de Europa 2000 con las tablas en su sitio? (aunque Houdini ya las haya cambiado)"""
    if len(exe) != TAMANO_EXE:
        return False
    try:
        lee(exe)
    except ValueError:
        return False
    return True


def lee(exe: bytes) -> Grupos:
    a = struct.unpack_from(f"<{2 + N_CLASIFICACION + 1}I", exe, TABLA_A)
    b = struct.unpack_from(f"<{N_CLASIFICACION + N_GRUPOS}H", exe, TABLA_B)
    fin = list(struct.unpack_from(f"<{N_FINAL}H", exe, FINAL))
    grupos, actual = [], []
    for x in b:
        if x == 0:
            grupos.append(actual)
            actual = []
        else:
            actual.append(x)
    if a[-1] != 0 or actual or tuple(len(g) for g in grupos) != TAMANOS:
        raise ValueError("manager.exe no es el de Europa 2000 del CD: las tablas de grupos no están donde deben")
    g = Grupos(list(a[:2]), grupos, fin)
    if list(a[2:-1]) != [c for gr in grupos for c in gr]:
        raise ValueError("las dos tablas de grupos de manager.exe no coinciden")
    return g


def comprueba(g: Grupos, existentes: set[int] | None = None) -> None:
    """Las reglas del molde. `existentes`: los códigos con selección en la base (si se pasan, todos deben estar)."""
    if len(g.anfitriones) != 2:
        raise ValueError("tiene que haber 2 anfitriones")
    if tuple(len(x) for x in g.grupos) != TAMANOS:
        raise ValueError("los grupos tienen que ser de " + ", ".join(map(str, TAMANOS)) + " selecciones")
    todas = g.todas()
    if len(set(todas)) != len(todas):
        raise ValueError("una selección está dos veces")
    if any(not 0 < c < 65536 for c in todas):
        raise ValueError("código de país fuera de rango")
    if ESPANA not in todas:
        raise ValueError("España tiene que jugar")
    if existentes is not None and not set(todas) <= existentes:
        falta = sorted(set(todas) - existentes)
        raise ValueError(f"no hay selección en la base para los códigos {falta}")
    if g.final:
        if len(g.final) != N_FINAL or len(set(g.final)) != N_FINAL or not set(g.final) <= set(todas):
            raise ValueError("la fase final real tiene que ser 16 selecciones distintas de las que juegan")


def escribe(exe: bytes, g: Grupos) -> bytes:
    """El exe con las tablas de `g`. Solo cambian los bytes de las tablas."""
    comprueba(g)
    lee(exe)                        # que sea el exe esperado
    b = bytearray(exe)
    todas = g.todas()
    struct.pack_into(f"<{len(todas) + 1}I", b, TABLA_A, *todas, 0)
    plano = [x for gr in g.grupos for x in (*gr, 0)]
    struct.pack_into(f"<{len(plano)}H", b, TABLA_B, *plano)
    if g.final:
        struct.pack_into(f"<{N_FINAL}H", b, FINAL, *g.final)
    return bytes(b)


def bytes_cambiados(antes: bytes, despues: bytes) -> list[int]:
    """Posiciones distintas: tienen que caer todas dentro de las tablas."""
    return [i for i in range(len(antes)) if antes[i] != despues[i]] if len(antes) == len(despues) else [-1]


ZONAS = ((TABLA_A, TABLA_A + 4 * (2 + N_CLASIFICACION + 1)), (TABLA_B, TABLA_B + 2 * (N_CLASIFICACION + N_GRUPOS)),
         (FINAL, FINAL + 2 * N_FINAL))


def solo_tablas(antes: bytes, despues: bytes) -> bool:
    """¿Lo único que cambia son las tablas? (la comprobación byte a byte de antes de guardar)"""
    if len(antes) != len(despues):
        return False
    for i, (x, y) in enumerate(zip(antes, despues)):
        if x != y and not any(a <= i < z for a, z in ZONAS):
            return False
    return True


def sustituye(g: Grupos, cambios: dict[int, int]) -> Grupos:
    """Cada `sale → entra` en el mismo sitio (anfitrión, grupo y fase final real)."""
    n = g.copia()
    f = lambda c: cambios.get(c, c)  # noqa: E731
    n.anfitriones = [f(c) for c in n.anfitriones]
    n.grupos = [[f(c) for c in gr] for gr in n.grupos]
    n.final = [f(c) for c in n.final]
    return n
