"""Cupos de extracomunitarios por liga: cuántos puede tener un equipo en plantilla y cuántos puede alinear.

Cada competición es una clase con su tabla de métodos (vtable). Desde la casilla 35 (+140 bytes) hay cuatro
punteros: el tope de la plantilla (una función `mov eax, N` + `ret`), la que devuelve el texto del aviso al fichar,
el tope de alineados y el texto del aviso al alinear. Las divisiones sin norma de extracomunitarios devuelven 0
(`xor eax, eax` + `ret`) y no se tocan.

El ajuste escribe las funciones nuevas en una cueva (offset 6720707, 797 bytes; una por valor distinto, alineadas a 8
bytes) y los avisos («No se permite contratar más de N jugadores extracomunitarios.») en otra (offset 7480320, 3072
bytes, en .rdata), y apunta a ellas las casillas de todas las divisiones de la liga. «Sin límite» es 65535 y deja el
aviso de fábrica. Antes de escribir se vuelven a poner las casillas de fábrica de todas las ligas: una liga que no se
pide, o que se pide con su valor de fábrica, queda como el original.

En Argentina el aviso habla de «extranjeros» (allí la norma no va por la UE).

Portado del editor de 2001: mismas comprobaciones, mismas funciones, mismos textos y bytes
(`tests/test_pcf2001_ajustes.py`).
"""
from __future__ import annotations

from ._comun import exige_pe, le32, u32
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "extracomunitarios"
TITULO = "Extracomunitarios por liga"
DESCRIPCION = ("Cuántos extracomunitarios puede tener un equipo en la plantilla y cuántos puede alinear, liga por "
               "liga. El aviso del juego se ajusta al número nuevo.")

SIN_LIMITE = 65535
IMAGE_BASE = 0x400000
CASILLA = 140                     # método 35 de la vtable
CODIGO, CODIGO_VA, CODIGO_TAM = 6720707, 10915011, 797
TEXTOS, TEXTOS_VA, TEXTOS_TAM = 7480320, 11674624, 3072
TAM_MIN = 7483392

# vtable → punteros de fábrica de las casillas 35..38 (tope plantilla, aviso fichar, tope alineados, aviso alinear)
_FABRICA_FILAS = [
    (10995312, 5963920, 6240112, 5504400, 5451328), (10996012, 5963920, 6240112, 5504400, 5451328),
    (10996704, 4247088, 6102704, 5504400, 5451328), (10997496, 4247088, 6141568, 5504400, 5451328),
    (10994792, 5963920, 6240112, 5504400, 5451328), (10998288, 5963920, 6240112, 5504400, 5451328),
    (10984876, 5936000, 6240704, 5504400, 5451328), (10985472, 5936000, 6240704, 5504400, 5451328),
    (10986396, 5936000, 6240704, 5504400, 5451328), (10987164, 4247088, 5902608, 5504400, 5451328),
    (10988032, 5936000, 6240704, 5504400, 5451328), (10998916, 5936000, 6217952, 5504400, 6217968),
    (11007748, 5963920, 6240112, 6102656, 6246560), (11008872, 5936000, 6240704, 6102656, 6246560),
    (11027940, 5936000, 5456064, 6102656, 6246560), (11028536, 5936000, 6240704, 6102656, 6246560),
    (11014492, 5936000, 5456064, 5504400, 5456080), (11015616, 5936000, 5456064, 5504400, 5456080),
    (11025708, 5936000, 5456064, 5504400, 5456080), (11026304, 5936000, 5456064, 5504400, 5456080),
    (10974108, 5504384, 6240704, 5504400, 5451328), (10974736, 5504384, 6240704, 5504400, 5451328),
    (10976840, 5504384, 6240704, 5504400, 5451328), (10977652, 5504384, 6240704, 5504400, 5451328),
    (10978564, 5504384, 6240704, 5504400, 5451328), (10973588, 5504384, 6240704, 5504400, 5451328),
    (10999956, 5504384, 6240704, 5504400, 5451328), (10999436, 5504384, 6240704, 5504400, 5451328),
    (11009996, 5504384, 6718288, 5936000, 6718304), (11011120, 5504384, 6718288, 5936000, 6718304),
    (11012244, 5504384, 6718288, 5936000, 6718304), (11013368, 5504384, 6718288, 5936000, 6718304),
    (11026824, 5504384, 6718288, 5936000, 6718304), (11027420, 5504384, 6718288, 5936000, 6718304),
    (11039532, 5504384, 6718288, 5936000, 6718304),
    (11000996, 5504384, 6718288, 5504384, 6246560), (11002120, 5504384, 6718288, 5504384, 6246560),
    (11031292, 5504384, 6718288, 5504384, 6246560), (11031888, 5504384, 6718288, 5504384, 6718304),
    (11003244, 5504384, 6718288, 5504384, 6246560), (11004368, 5504384, 6718288, 5504384, 6246560),
    (11030176, 5504384, 6718288, 5504384, 6246560), (11030772, 5504384, 6718288, 5504384, 6718304),
    (11005492, 5504384, 6718288, 5504384, 6246560), (11006620, 5504384, 6718288, 5504384, 6246560),
    (11029056, 5504384, 6718288, 5504384, 6246560), (11029656, 5504384, 6718288, 5504384, 6718304),
    (11000476, 6102656, 6746208, 6102656, 6746224), (11018852, 6102656, 6746208, 6102656, 6746224),
    (11019908, 6102656, 6746208, 6102656, 6746224),
]
FABRICA = {f[0]: f[1:] for f in _FABRICA_FILAS}

# (clave, nombre, vtables), en el orden del editor de 2001 (decide dónde va cada función y cada texto)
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
    ("ARGENTINA", "Argentina", (11000476, 11018852, 11019908)),
]
_TIPOS = (("plantilla", 0, "en plantilla"), ("alineados", 1, "alineados"))


def _casilla(vt: int) -> int:
    return vt + CASILLA - IMAGE_BASE


def _punteros(mb: bytes, vt: int) -> tuple[int, int, int, int]:
    o = _casilla(vt)
    return tuple(u32(mb, o + 4 * i) for i in range(4))


def _valor(mb: bytes, va: int) -> int | None:
    """El número que devuelve la función en `va` (`mov eax, N` + `ret`; `xor eax, eax` + `ret` = 0)."""
    o = va - IMAGE_BASE
    if not (0 <= o and o + 6 <= len(mb)):
        return None
    b = mb[o:o + 6]
    if b[0] == 0xB8 and b[5] == 0xC3:
        return int.from_bytes(b[1:5], "little", signed=True)
    if b[:3] == b"\x33\xC0\xC3":
        return 0
    return None


def _aviso_ok(actual: int, fab: int) -> bool:
    """El aviso es el de fábrica o una función de la cueva de los cupos."""
    return actual == fab or CODIGO_VA <= actual < CODIGO_VA + CODIGO_TAM


def original(mb: bytes, vts) -> tuple[int, int] | None:
    """El cupo de fábrica de una liga (igual en todas sus divisiones con norma), o None."""
    res = None
    for vt in vts:
        base = FABRICA[vt]
        s, a = _valor(mb, base[0]), _valor(mb, base[2])
        if s is None or a is None:
            return None
        if s != 0:
            if res is None:
                res = (s, a)
            elif res != (s, a):
                return None
    return res


def vista(mb: bytes, vts) -> tuple[int, int] | None:
    """El cupo que se enseña como «de fábrica»: el de la liga, o, si sus divisiones no coinciden (Portugal: 5 en
    Primera y 6 en el resto), el de la primera división que tiene la norma."""
    o = original(mb, vts)
    if o is not None:
        return o
    for vt in vts:
        base = FABRICA[vt]
        s, a = _valor(mb, base[0]), _valor(mb, base[2])
        if s and a is not None:
            return s, a
    return None


def estado(mb: bytes) -> dict[str, tuple[int, int]] | str:
    """{liga: (plantilla, alineados)} de las ligas cambiadas, o el motivo por el que no se reconoce."""
    if len(mb) < TAM_MIN:
        return "El fichero es demasiado pequeño para ser el manager.exe de PCF 2001."
    out = {}
    for clave, nombre, vts in LIGAS:
        vals, normales = [], 0
        for vt in vts:
            base = FABRICA[vt]
            cur = _punteros(mb, vt)
            tocada = cur != base
            s0 = _valor(mb, base[0])
            if s0 == 0:
                if tocada:
                    return f"Una división de {nombre} sin extracomunitarios fue modificada por otra herramienta."
                continue
            normales += 1
            if tocada:
                s, a = _valor(mb, cur[0]), _valor(mb, cur[2])
                if s is None or a is None or not _aviso_ok(cur[1], base[1]) or not _aviso_ok(cur[3], base[3]):
                    return f"El cupo de {nombre} tiene un formato no reconocido (parche de otra herramienta)."
                vals.append((s, a))
        if vals:
            if len(vals) != normales or any(v != vals[0] for v in vals):
                return f"Las clases de {nombre} no tienen el mismo cupo (parche de otra herramienta)."
            out[clave] = vals[0]
    return out


def aviso(clave: str, alinear: bool, n: int, extranjeros: bool = False) -> str:
    nombre = "extranjero" if clave == "ARGENTINA" or extranjeros else "extracomunitario"
    jug = f"jugador {nombre}" if n == 1 else f"jugadores {nombre}s"
    return (f"No se permite alinear a más de {n} {jug}." if alinear
            else f"No se permite contratar más de {n} {jug}.")


class _Hueco:
    """Reparte funciones y textos en las dos cuevas, sin repetir: como el editor de 2001."""

    def __init__(self):
        self.codigo = bytearray(CODIGO_TAM)
        self.textos = bytearray(TEXTOS_TAM)
        self.pc = self.pt = 0
        self.funciones: dict[int, int] = {}
        self.avisos: dict[str, int] = {}

    def _constante(self, v: int) -> int:
        if self.pc + 6 > CODIGO_TAM:
            raise ErrorExe("Extracomunitarios: no hay hueco suficiente en el ejecutable para los cupos.")
        va = CODIGO_VA + self.pc
        self.codigo[self.pc:self.pc + 6] = b"\xB8" + le32(v) + b"\xC3"
        self.pc = (self.pc + 6 + 7) & ~7
        return va

    def funcion(self, v: int) -> int:
        if v not in self.funciones:
            self.funciones[v] = self._constante(v)
        return self.funciones[v]

    def aviso(self, texto: str) -> int:
        if texto not in self.avisos:
            b = texto.encode("latin-1")
            if self.pt + len(b) + 1 > TEXTOS_TAM:
                raise ErrorExe("Extracomunitarios: no hay hueco suficiente en el ejecutable para los avisos.")
            va = TEXTOS_VA + self.pt
            self.textos[self.pt:self.pt + len(b)] = b
            self.pt = (self.pt + len(b) + 1 + 3) & ~3
            self.avisos[texto] = self._constante(va)
        return self.avisos[texto]


def _txt(n: int) -> str:
    return "Sin límite" if n == SIN_LIMITE else str(n)


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    e = estado(mb)
    if not isinstance(e, dict):
        return None
    out = []
    for clave, nombre, vts in LIGAS:
        fab = vista(mb, vts)
        if fab is None:
            continue
        distinto = original(mb, vts) is None
        act = e.get(clave, fab)
        for suf, i, texto in _TIPOS:
            valores = list(range(1, 100)) + [SIN_LIMITE]
            if act[i] not in valores:
                valores.append(act[i])
            out.append({
                "clave": f"{clave}_{suf}", "tipo": "opcion", "grupo": nombre, "label": f"{nombre} · {texto}",
                "valor": act[i], "fabrica": fab[i], "min": 1, "max": 99,
                "opciones": [{"valor": x, "texto": _txt(x)} for x in valores],
                "help": ("Cuántos extracomunitarios puede tener un equipo en su plantilla: el juego no deja fichar a "
                         "más." if i == 0 else "Cuántos extracomunitarios puede alinear un equipo a la vez.")
                        + f" De 1 a 99 o «Sin límite». De fábrica: {_txt(fab[i])}"
                        + (" en Primera (las demás divisiones traen otro)" if distinto else "")
                        + ". Vale para todas las divisiones de la liga que tienen la norma. Son extracomunitarios los jugadores cuya nacionalidad no es "
                          "comunitaria (ajustes «Comunitarios» y «Comunitarios por liga»)."})
    return out


def _val(x) -> int:
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    if isinstance(x, bool) or not isinstance(x, int) or not (x == SIN_LIMITE or 1 <= x <= 99):
        raise ErrorExe("Extracomunitarios: cupo entre 1 y 99, o sin límite.")
    return x


def aplicar(mb: bytes, valores: dict) -> bytes:
    e = estado(mb)
    if not isinstance(e, dict):
        raise ErrorExe("Extracomunitarios: " + e)
    claves = {f"{c}_{s}" for c, _n, _v in LIGAS for s, _i, _t in _TIPOS}
    if not any(k in claves for k in valores):
        return mb
    hueco, destinos = _Hueco(), {}
    # ligas con el cupo de EXTRANJEROS («Comunitarios por liga», que se aplica antes): el aviso dice «extranjeros»
    from . import comunitarios_liga as _CL
    modos: dict = {}
    _CL.estado(mb, modos)
    for clave, _nombre, vts in LIGAS:
        fab = original(mb, vts)
        act = e.get(clave) or vista(mb, vts)
        pedido = [valores.get(f"{clave}_{s}") for s, _i, _t in _TIPOS]
        if all(p is None for p in pedido) and clave not in e:
            continue
        if act is None and any(p is None for p in pedido):
            continue
        q = tuple(_val(p) if p is not None else act[i] for i, p in enumerate(pedido))
        if fab is not None and q == fab:
            continue
        for vt in vts:
            base = FABRICA[vt]
            s0 = _valor(mb, base[0])
            if s0 is None or s0 != 0:
                p35 = hueco.funcion(q[0])
                p37 = hueco.funcion(q[1])
                ex = bool(modos.get(clave))
                p36 = base[1] if q[0] == SIN_LIMITE else hueco.aviso(aviso(clave, False, q[0], ex))
                p38 = base[3] if q[1] == SIN_LIMITE else hueco.aviso(aviso(clave, True, q[1], ex))
                destinos[vt] = (p35, p36, p37, p38)
    b = bytearray(mb)
    for vt, base in FABRICA.items():
        b[_casilla(vt):_casilla(vt) + 16] = b"".join(le32(p) for p in base)
    b[CODIGO:CODIGO + CODIGO_TAM] = hueco.codigo
    b[TEXTOS:TEXTOS + TEXTOS_TAM] = hueco.textos
    for vt, ps in destinos.items():
        b[_casilla(vt):_casilla(vt) + 16] = b"".join(le32(p) for p in ps)
    return bytes(b)
