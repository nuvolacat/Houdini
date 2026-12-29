"""Clona una liga de PCF 2001 a partir de una liga del juego (la plantilla), según el plan de
`refdata/pcf2001_plantilla_liga.json` (la genera una herramienta propia a partir del ejecutable).

El exe no tiene clase de liga parametrizable ni tabla de relocalizaciones: el plan dice qué funciones copiar y qué
direcciones corregir en cada copia. Aquí no se desensambla nada:
  1. se añade al exe una sección nueva `.hdnliga` (lectura, escritura y ejecución);
  2. se copian en ella las funciones de la plantilla, una tras otra (alineadas a 16);
  3. se corrigen sus saltos y llamadas relativas que salen de la función y sus direcciones absolutas a otras
     funciones copiadas (o a sus tablas de saltos) y a las globales privadas;
  4. las globales privadas se copian por bloques (con su contenido si son de .data) a la sección nueva;
  5. se escriben vtables nuevas (la de la clase LIGERA, la que el juego crea si el país no está activo, y la de la
     COMPLETA, la jugable): las de la plantilla con sus métodos propios apuntando a las copias;
  6. el CASO del registro de la plantilla (el trozo del `switch` de la fábrica que crea su liga) se copia como un
     bloque más, con el país y las vtables cambiados: es lo que llamará el registro de la liga nueva.
Una llamada de una copia a otra función copiada va a la COPIA (sus globales son las suyas); a todo lo demás, al juego.
Todavía no se registra la liga ni se toca ninguna pantalla: el resultado se comprueba con `verifica`.
"""
from __future__ import annotations

import json
import struct
from dataclasses import dataclass, field
from importlib import resources

SECCION = b".hdnliga"
ALINEA = 16
HUECO_GLOBAL = 0x40      # margen tras la última global de cada bloque (tamaño desconocido)


def plan() -> dict:
    return json.loads(resources.files("houdini_engine.refdata").joinpath("pcf2001_plantilla_liga.json").read_text())


@dataclass
class Clon:
    va: int                                   # inicio de la sección nueva
    funciones: dict[int, int] = field(default_factory=dict)   # va original -> va de la copia
    globales: dict[int, int] = field(default_factory=dict)    # va original -> va nueva
    vtables: dict[int, int] = field(default_factory=dict)     # vtable original -> nueva
    casos: dict[int, int] = field(default_factory=dict)       # liga de la plantilla -> copia de su caso del registro
    ids: dict[int, int] = field(default_factory=dict)         # liga de la plantilla -> ID de la liga nueva
    inicializadores: list[int] = field(default_factory=list)  # copias de los inicializadores (a llamar una vez)
    extra: int = 0                            # hueco libre al final de la sección (para el registro)


def _pe(d: bytearray):
    p = struct.unpack_from("<I", d, 0x3C)[0]
    return p, struct.unpack_from("<H", d, p + 6)[0], struct.unpack_from("<H", d, p + 0x14)[0]


def _off(d: bytes, va: int) -> int | None:
    p, ns, so = _pe(bytearray(d[:0x1000]))
    base = struct.unpack_from("<I", d, p + 0x34)[0]
    for i in range(ns):
        o = p + 24 + so + i * 40
        vs, rva, rs, raw = struct.unpack_from("<IIII", d, o + 8)
        if base + rva <= va < base + rva + rs:
            return raw + va - base - rva
    return None


def _añade_seccion(d: bytearray, tam: int) -> int:
    p, ns, so = _pe(d)
    base, sal, fal = struct.unpack_from("<III", d, p + 0x34)
    tab = p + 24 + so
    primera_raw = min(struct.unpack_from("<I", d, tab + i * 40 + 20)[0] for i in range(ns))
    if tab + (ns + 1) * 40 > primera_raw:
        raise ValueError("No cabe otra cabecera de sección en el exe.")
    for i in range(ns):
        if d[tab + i * 40:tab + i * 40 + 8].rstrip(b"\0") == SECCION:
            raise ValueError("El exe ya tiene una liga clonada.")
    ult = tab + (ns - 1) * 40
    vs, rva, _rs, _raw = struct.unpack_from("<IIII", d, ult + 8)
    nrva = -(-(rva + vs) // sal) * sal
    traw = -(-tam // fal) * fal
    nraw = -(-len(d) // fal) * fal
    d.extend(b"\0" * (nraw + traw - len(d)))
    o = tab + ns * 40
    d[o:o + 40] = SECCION.ljust(8, b"\0") + struct.pack("<IIIIIIHHI", tam, nrva, traw, nraw, 0, 0, 0, 0, 0xE0000060)
    struct.pack_into("<H", d, p + 6, ns + 1)
    struct.pack_into("<I", d, p + 24 + 56, -(-(nrva + tam) // sal) * sal)    # SizeOfImage
    return base + nrva


EXTRA = 0x400


def calendario_plantilla(exe: bytes, t: dict) -> list[list[int]]:
    """Las direcciones (va) de los códigos de club del CALENDARIO COMPILADO de una división de la plantilla, por plaza
    de su tabla de equipos. Las ligas extranjeras del 2001 no sortean su calendario: una función copiada (de las del
    plan) escribe cada partido con `mov word […], <club>`. El mapa es el mismo que usa el editor al cambiar los
    equipos de una división (`refdata/pcf2001_calendario.json`, claves = offset de la tabla en el fichero)."""
    from ..pcf7_manager import _calendario
    o = _off(exe, t["va"])
    plazas = _calendario().get(o) if o is not None else None
    if not plazas or len(plazas) != t["equipos"]:
        raise ValueError(f"No conozco el calendario de {t.get('nombre', hex(t['va']))}.")
    delta = t["va"] - o                                  # el mapa va en offsets del fichero
    return [[x + delta for x in plaza] for plaza in plazas]


def _calendario_copia(exe: bytes, d: bytearray, t: dict, cods: list[int], en_copia) -> None:
    """Pone en el calendario de la COPIA los clubes nuevos, plaza por plaza (sin esto la liga nueva avanza de jornada
    pero sus partidos son los de la plantilla: se juegan entre clubes que no están en su tabla y nadie puntúa)."""
    tabla = struct.unpack_from(f"<{t['equipos']}H", exe, _off(exe, t["va"]))
    for i, plaza in enumerate(calendario_plantilla(exe, t)):
        for va in plaza:
            if struct.unpack_from("<H", exe, _off(exe, va))[0] != tabla[i]:
                raise ValueError(f"El calendario de la plantilla no cuadra con su tabla (0x{va:x}).")
            struct.pack_into("<H", d, en_copia(va), int(cods[i]))


def clona(exe: bytes, pl: dict | None = None, pais: int | None = None,
          ids: dict[int, int] | None = None, equipos: dict[int, list[int]] | None = None,
          nombres: dict[int, str] | None = None) -> tuple[bytes, Clon]:
    """Copia la plantilla (un país entero: sus ligas, con sus dos clases cada una). `pais`: código del país nuevo;
    `ids`: {liga de la plantilla: ID de la liga nueva}; `equipos`: {liga de la plantilla: códigos de los equipos de
    la nueva, tantos como en la plantilla}; `nombres`: {liga de la plantilla: nombre corto de la nueva (hasta 7
    letras, p. ej. «RUSIA1»)}. Lo que no se da queda como en la plantilla (copia idéntica)."""
    pl = pl or plan()
    pais = pl["pais"] if pais is None else pais
    ids = {k: k for k in pl["plantilla"]} | {int(k): v for k, v in (ids or {}).items()}
    if not 0 < pais < 0x80:
        raise ValueError("Código de país fuera de rango.")
    d = bytearray(exe)
    funcs = [(f, a, b) for f, a, b in pl["funciones"]]
    # disposición: funciones, globales, vtable
    pos = 0
    sitio_f = {}
    for f, a, b in funcs:
        sitio_f[f] = pos
        pos = -(-(pos + b - a) // ALINEA) * ALINEA
    tablas = pl.get("tablas_equipos", [])
    # bloques de datos propios: las tablas de equipos (enteras) y las globales privadas, juntando las que están cerca
    # (con el margen detrás: de una global solo se sabe dónde empieza)
    trozos = sorted([(t["va"], t["fin"]) for t in tablas] + [(g, g + 4) for g in pl["globales_privadas"]])
    bloques = []
    for a, b in trozos:
        if bloques and a - bloques[-1][1] <= HUECO_GLOBAL:
            bloques[-1][1] = max(bloques[-1][1], b)
        else:
            bloques.append([a, b])
    sitio_g = []
    for a, b in bloques:
        sitio_g.append(pos)
        pos = -(-(pos + b - a + HUECO_GLOBAL) // ALINEA) * ALINEA
    sitio_vt = {}
    for v in pl["vtables"]:
        sitio_vt[v["va"]] = pos
        pos += 4 * v["entradas"]
    sitio_extra = pos
    pos += EXTRA
    va0 = _añade_seccion(d, pos)
    sec = _off(bytes(d), va0)
    clon = Clon(va0)

    def nueva(x: int) -> int:
        for f, a, b in funcs:
            if a <= x < b:
                return va0 + sitio_f[f] + x - a
        for (a, b), s in zip(bloques, sitio_g):
            if a <= x < b + HUECO_GLOBAL:
                return va0 + s + x - a
        raise ValueError(f"0x{x:x} no está en la plantilla")

    def clon_de(x: int) -> int:
        """Destino de un salto o llamada: el principio de una función copiada → su copia; el resto, el juego."""
        try:
            return nueva(x)
        except ValueError:
            return x

    for f, a, b in funcs:
        o = _off(exe, a)
        d[sec + sitio_f[f]:sec + sitio_f[f] + b - a] = exe[o:o + b - a]
        clon.funciones[f] = va0 + sitio_f[f]
    for (a, b), s in zip(bloques, sitio_g):
        o = _off(exe, a)
        if o is not None:                              # .data inicializada: se copia su contenido
            n = b - a + HUECO_GLOBAL
            d[sec + s:sec + s + n] = exe[o:o + n]
        for g in pl["globales_privadas"]:
            if a <= g < b:
                clon.globales[g] = va0 + s + g - a
    for c in pl["correcciones"]:
        en = nueva(c["en"])
        o = sec + en - va0
        if c["tipo"] == "rel":
            destino = clon_de(c["a"])
            struct.pack_into("<i", d, o, destino - (en + 4))
        else:
            struct.pack_into("<I", d, o, nueva(c["a"]))
    for v in pl["vtables"]:
        ovt, nvt = _off(exe, v["va"]), sec + sitio_vt[v["va"]]
        d[nvt:nvt + 4 * v["entradas"]] = exe[ovt:ovt + 4 * v["entradas"]]
        for i, x in v["propias"]:
            struct.pack_into("<I", d, nvt + 4 * i, clon.funciones[x])
        clon.vtables[v["va"]] = va0 + sitio_vt[v["va"]]
    for c in pl["casos"]:
        clon.casos[c["liga"]] = clon.funciones[c["inicio"]]
    for x in pl["vtable_en"]:
        struct.pack_into("<I", d, sec + nueva(x["en"]) - va0, clon.vtables[x["vtable"]])
    for x in pl["inmediatos"]:
        valor = pais if x["tipo"] == "pais" else ids[x["valor"]]
        if valor >= 1 << (8 * x["ancho"] - (1 if x["ancho"] == 1 else 0)):
            raise ValueError(f"{valor} no cabe en {x['ins']}")
        d[sec + nueva(x["en"]) - va0:sec + nueva(x["en"]) - va0 + x["ancho"]] = valor.to_bytes(x["ancho"], "little")
    for k, t in zip(pl["plantilla"], tablas):
        o = sec + nueva(t["va"]) - va0
        cods = (equipos or {}).get(k)
        if cods is not None:
            if len(cods) != t["equipos"] or not all(0 < int(x) < 0x10000 for x in cods):
                raise ValueError(f"La liga {k} lleva {t['equipos']} equipos.")
            d[o:o + 2 * len(cods)] = b"".join(struct.pack("<H", int(x)) for x in cods)
            _calendario_copia(exe, d, t, cods, lambda x: sec + nueva(x) - va0)
        nom = (nombres or {}).get(k)
        if nom is not None:
            b = nom.encode("ascii")
            if not (0 < len(b) <= 7 and b.isalnum()):
                raise ValueError("El nombre corto de la liga va con 1 a 7 letras o números.")
            on = sec + nueva(t["nombre_en"]) - va0
            d[on:on + 8] = b.ljust(8, b"\0")
    clon.ids = ids
    clon.inicializadores = [clon.funciones[f] for f in pl["inicializadores"]]
    clon.extra = va0 + sitio_extra
    return bytes(d), clon


def _a_copia(clon: Clon, pl: dict, x: int) -> int:
    for f, a, b in pl["funciones"]:
        if a <= x < b:
            return clon.funciones[f] + x - a
    return x


def verifica(exe: bytes, nuevo: bytes, clon: Clon, pl: dict | None = None) -> list[str]:
    """Comprueba la copia sin desensamblar: fuera de los sitios corregidos, cada función copiada es idéntica a la
    original; cada `rel` de la copia apunta al MISMO destino que el original; cada `abs` apunta a la copia
    correspondiente. Devuelve la lista de fallos (vacía = bien)."""
    pl = pl or plan()
    fallos = []
    corr = {c["en"]: c for c in pl["correcciones"]}
    for x in pl["inmediatos"]:
        corr.setdefault(x["en"], {"tipo": "num", "ancho": x["ancho"]})
    for x in pl["vtable_en"]:
        corr.setdefault(x["en"], {"tipo": "vtable", "a": x["vtable"]})
    for t in pl.get("tablas_equipos", []):          # códigos de club del calendario (los nuevos, si se dieron)
        try:
            plazas = calendario_plantilla(exe, t)
        except ValueError:
            continue
        for plaza in plazas:
            for va in plaza:
                corr.setdefault(va, {"tipo": "num", "ancho": 2})
    for f, a, b in pl["funciones"]:
        n = clon.funciones[f]
        oo, on = _off(exe, a), _off(nuevo, n)
        tocados = set()
        for en, c in corr.items():
            if a <= en < b:
                if c["tipo"] == "num":
                    tocados.update(range(en, en + c["ancho"]))
                    continue
                tocados.update(range(en, en + 4))
                if c["tipo"] == "vtable":
                    if struct.unpack_from("<I", nuevo, on + en - a)[0] != clon.vtables[c["a"]]:
                        fallos.append(f"vtable sin cambiar en 0x{en:x}")
                    continue
                vn = n + en - a
                v = struct.unpack_from("<i" if c["tipo"] == "rel" else "<I", nuevo, on + en - a)[0]
                destino = vn + 4 + v if c["tipo"] == "rel" else v
                if c["tipo"] == "rel":
                    ok = destino & 0xFFFFFFFF == _a_copia(clon, pl, c["a"])
                else:
                    ok = destino != c["a"] and destino >= clon.va
                if not ok:
                    fallos.append(f"corrección mal en 0x{en:x} ({c['tipo']})")
        for k in range(b - a):
            if a + k not in tocados and exe[oo + k] != nuevo[on + k]:
                fallos.append(f"byte distinto en 0x{a + k:x}")
                break
    return fallos
