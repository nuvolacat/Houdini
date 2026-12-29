"""Extracomunitarios: cuántos se pueden tener en la plantilla y alinear a la vez, por competición.

Cada clase de competición del juego tiene una tabla de métodos (vtable) con cuatro huecos para esta
regla, en los índices 31..34 (`tabla + 4·i`):
  · 31: máximo en la plantilla (al fichar) → función `mov eax, N; ret` (65535 = sin límite);
  · 32: texto del aviso al fichar → función `mov eax, offset cadena; ret`;
  · 33: máximo alineable a la vez → función `mov eax, N; ret`;
  · 34: texto del aviso al alinear.
El compilador FUSIONA las funciones idénticas (la `mov eax, 3; ret` de 0x558480 la usan muchas otras
clases para cosas que no tienen nada que ver), así que NUNCA se cambia el N de una función: se cambia
el PUNTERO del hueco de la tabla de esa competición para que apunte a otra función que devuelva el
número elegido. Para cada número:
  1. si es uno de los de fábrica (0, 3, 4, 6, 65535) se usa su función conocida;
  2. si no, se busca en el código una secuencia `B8 nn nn nn nn C3` ya existente y se reutiliza;
  3. si tampoco, se escribe una función nueva `mov eax, N; ret; nop; nop` (8 bytes, alineada a 8) en
     el hueco de ceros del final de .text (0x82A8F2..0x82B000 en PCF7).
El aviso se ajusta al número: «No se permite contratar más de N jugadores extracomunitarios.» (la
cadena se reutiliza si ya existe en .rdata o se escribe en el hueco del final de .rdata,
0x8908DC..0x891000) y su hueco 32/34 apunta a una función `mov eax, cadena; ret` (mismo método que
arriba). Con «sin límite» el texto vuelve al de fábrica (no se enseña nunca). Volver al valor de
fábrica restaura los dos punteros originales. Al final se borran (a ceros) las funciones y cadenas
creadas por el editor que ya no usa ninguna tabla.

Si la tabla de una competición no apunta en 31 y 33 a funciones `mov eax, N; ret` (o `xor eax,eax;
ret`), esa competición no se ofrece; si no se reconoce ninguna, el ajuste entero tampoco.
"""
from __future__ import annotations

import re

from .pe import ErrorExe, Exe, le32

CLAVE = "extracomunitarios"
TITULO = "Extracomunitarios"
DESCRIPCION = ("Máximo de extracomunitarios en la plantilla y que se pueden alinear a la vez, por competición "
               "(ligas, copas y torneos).")

INF, MAXN = 65535, 30
_ZONA_PREF = 0x401000          # dirección para encontrar .text
_RDATA = 0x846000              # dirección para encontrar .rdata
# Funciones `mov eax, N; ret` de fábrica que se reutilizan para cada N.
_CONOCIDAS = {3: 0x558480, 6: 0x558470, INF: 0x5A5DA0, 4: 0x5A5DC0, 0: 0x56A810}

# [tabla, grupo, nombre, máximo en plantilla de fábrica, máximo alineable de fábrica, y los cuatro
#  punteros de fábrica de los huecos 31..34].
CLASES = [
    ("84f010", "España", "Primera división", 6, 4, 0x558470, 0x58bb50, 0x5a5dc0, 0x58bb60),
    ("84f440", "España", "Segunda división", 6, 4, 0x558470, 0x58bb50, 0x5a5dc0, 0x58bb60),
    ("84f900", "España", "Segunda división B", 0, 3, 0x56a810, 0x58bb50, 0x558480, 0x5946c0),
    ("84ee4c", "España", "Copa del Rey", 6, 4, 0x558470, 0x58bb50, 0x5a5dc0, 0x58bb60),
    ("84fe48", "España", "Supercopa de España", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("849f30", "Inglaterra", "Premier League", INF, 3, 0x5a5da0, 0x4fdf10, 0x558480, 0x4fdf20),
    ("848df0", "Inglaterra", "First Division", INF, 3, 0x5a5da0, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84a3d8", "Inglaterra", "Second Division", INF, 3, 0x5a5da0, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84a998", "Inglaterra", "Third Division", INF, 3, 0x5a5da0, 0x4fdf10, 0x558480, 0x4fdf20),
    ("8502f8", "Inglaterra", "F.A. Cup", INF, 3, 0x5a5da0, 0x4fdf10, 0x558480, 0x4fdf20),
    ("850134", "Inglaterra", "Worthington Cup", INF, 3, 0x5a5da0, 0x4fdf10, 0x558480, 0x4fdf20),
    ("8489fc", "Inglaterra", "Charity Shield", INF, 3, 0x5a5da0, 0x4fdf10, 0x558480, 0x4fdf20),
    ("848bc0", "Inglaterra", "Otra competición inglesa (sin nombre)", INF, 3, 0x5a5da0, 0x4fdf10, 0x558480,
     0x4fdf20),
    ("84d1a8", "Italia", "Serie A", 6, 3, 0x558470, 0x56a820, 0x558480, 0x5946c0),
    ("84d63c", "Italia", "Serie B", 6, 3, 0x558470, 0x56a820, 0x558480, 0x5946c0),
    ("852284", "Italia", "Copa de Italia", 6, 3, 0x558470, 0x5a3930, 0x558480, 0x5a3940),
    ("84e02c", "Italia", "Supercopa de Italia", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84cf9c", "Italia", "Otra competición italiana (sin nombre)", 6, 3, 0x558470, 0x56a820, 0x558480,
     0x5946c0),
    ("84db34", "Italia", "Otra competición italiana 2 (sin nombre)", 0, 0, 0x56a810, 0x56a820, 0x56a810,
     0x5946c0),
    ("850894", "Alemania", "Bundesliga 1", INF, 4, 0x5a5da0, 0x5a5db0, 0x5a5dc0, 0x58bb60),
    ("8504bc", "Alemania", "Bundesliga 2", INF, 4, 0x5a5da0, 0x5a5db0, 0x5a5dc0, 0x58bb60),
    ("852be8", "Alemania", "Copa de Alemania", INF, 4, 0x5a5da0, 0x5a5db0, 0x5a5dc0, 0x58bb60),
    ("855a4c", "Alemania", "Copa de la Liga", INF, 4, 0x5a5da0, 0x5a5db0, 0x5a5dc0, 0x58bb60),
    ("8529dc", "Alemania", "Otra competición alemana (sin nombre)", INF, 4, 0x5a5da0, 0x5a5db0, 0x5a5dc0,
     0x58bb60),
    ("851044", "Francia", "División 1", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("850c6c", "Francia", "División 2", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("852818", "Francia", "Copa de Francia", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("85260c", "Francia", "Otra competición francesa (sin nombre)", 6, 3, 0x558470, 0x4fdf10, 0x558480,
     0x4fdf20),
    ("848838", "Sin identificar", "Competición sin nombre (tabla 0x848838)", 6, 3, 0x558470, 0x4fdf10,
     0x558480, 0x4fdf20),
    ("853d5c", "Europa y otras", "Copa de Europa", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("854b40", "Europa y otras", "Copa de la UEFA", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("854d08", "Europa y otras", "Supercopa de Europa", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84af9c", "Europa y otras", "Copa Intercontinental", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("8553a4", "Europa y otras", "Trofeo de Campeones", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84b160", "Europa y otras", "Desafío América-Europa", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84c764", "Europa y otras", "Pretemporada", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("852f70", "Europa y otras", "Partido amistoso", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("853134", "Europa y otras", "Simulador Mundial", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84e1f0", "Europa y otras", "Trofeo Santiago Bernabéu", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84e3b4", "Europa y otras", "Trofeo Joan Gamper", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84e578", "Europa y otras", "Trofeo Carranza", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84e73c", "Europa y otras", "Trofeo Colombino", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84e900", "Europa y otras", "Trofeo Ciutat de Palma", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84eac4", "Europa y otras", "Trofeo Naranja", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("84ec88", "Europa y otras", "Trofeo Teresa Herrera", 6, 3, 0x558470, 0x4fdf10, 0x558480, 0x4fdf20),
    ("852448", "Europa y otras", "Competición sin nombre (tabla 0x852448)", 6, 3, 0x558470, 0x4fdf10,
     0x558480, 0x4fdf20),
]
_POR_VT = {f[0]: f for f in CLASES}
# Sufijo de la clave de cada campo → (clave interna, hueco del número, hueco del texto, tipo de aviso).
_TIPOS = (("plantilla", "S"), ("alineados", "L"))


def _orden_js(claves: list[str]) -> list[str]:
    """Orden en que el editor original recorre sus filas (`Object.entries`): las claves que son
    índices de array (solo dígitos, p. ej. «848838») van primero en orden numérico y el resto en el
    orden de inserción. Importa: los huecos libres se reparten por orden de llegada."""
    num = [k for k in claves if re.fullmatch(r"0|[1-9]\d*", k) and int(k) < 2 ** 32 - 1]
    return sorted(num, key=int) + [k for k in claves if k not in num]


_ORDEN = _orden_js([f[0] for f in CLASES])


def _lee_fn(c: Exe, f: int):
    """Número que devuelve la función en `f` (`mov eax, N; ret` o `xor eax, eax; ret`), o None."""
    try:
        if c.tiene(f, [0xB8, None, None, None, None, 0xC3]):
            return c.u32(f + 1)
        if c.tiene(f, [0x33, 0xC0, 0xC3]):
            return 0
    except ErrorExe:
        pass
    return None


def _lee(c: Exe) -> dict:
    r = {}
    for vt in _ORDEN:
        base = int(vt, 16)
        s, l = _lee_fn(c, c.u32(base + 31 * 4)), _lee_fn(c, c.u32(base + 33 * 4))
        if s is None or l is None:
            continue
        r[vt] = {"S": s, "L": l}
    return r


def _sec(c: Exe, va: int):
    for s in c.secciones:
        if s["va"] <= va < s["va"] + s["rs"]:
            return s
    return None


def _zona_texto(c: Exe):
    """Hueco al final de .text: del final del código hasta el final de su última página."""
    s = _sec(c, _ZONA_PREF)
    return (s["va"] + s["vs"], s["va"] + min(s["rs"], -(-s["vs"] // 0x1000) * 0x1000)) if s else None


def _zona_rdata(c: Exe):
    s = _sec(c, _RDATA)
    return (s["va"] + s["vs"], s["va"] + s["rs"]) if s else None


def _en(z, a: int) -> bool:
    return bool(z) and z[0] <= a < z[1]


def _buscar(c: Exe, va: int, raw: int, largo: int, pat: bytes, alinear: int):
    """Dirección de la primera aparición de `pat` en [raw, raw+largo) (alineada a `alinear` si no es 0)."""
    fin = raw + largo - len(pat)
    i = c.d.find(pat, raw)
    while i != -1 and i <= fin:
        if not alinear or (va + i - raw) % alinear == 0:
            return va + i - raw
        i = c.d.find(pat, i + 1)
    return None


def _reservar(c: Exe, z, n: int, al: int):
    """Primer hueco de `n` bytes a cero, alineado a `al`, dentro de la zona `z`."""
    a = -(-z[0] // al) * al
    while a + n <= z[1]:
        if not any(c.lee(a, n)):
            return a
        a += al
    return None


def _fn_const(c: Exe, v: int, nuevos: dict) -> int:
    """Dirección de una función `mov eax, v; ret`: conocida, ya existente en el código o creada."""
    k = _CONOCIDAS.get(v)
    if k is not None and _lee_fn(c, k) == v:
        return k
    st, z = _sec(c, _ZONA_PREF), _zona_texto(c)
    pat = b"\xB8" + le32(v) + b"\xC3"
    e = _buscar(c, st["va"], st["raw"], z[0] - st["va"], pat, 0)
    if e is not None:
        return e
    stub = pat + b"\x90\x90"
    e2 = _buscar(c, z[0], st["raw"] + (z[0] - st["va"]), z[1] - z[0], stub, 8)
    if e2 is not None:
        return e2
    a = _reservar(c, z, 8, 8)
    if a is None:
        raise ErrorExe("No queda hueco libre en el código para las reglas de extracomunitarios.")
    c.escribe(a, stub)
    nuevos["stubs"].append(a)
    return a


def _cadena(c: Exe, texto: str, nuevos: dict) -> int:
    """Dirección de una cadena idéntica ya existente en .rdata (empezando tras un cero) o creada al final."""
    b = texto.encode("latin-1") + b"\0"
    s = _sec(c, _RDATA)
    i = c.d.find(b, s["raw"])
    while i != -1 and i < s["raw"] + s["vs"] - len(b):
        if i == s["raw"] or c.d[i - 1] == 0:
            return s["va"] + i - s["raw"]
        i = c.d.find(b, i + 1)
    z = _zona_rdata(c)
    a = _reservar(c, z, len(b) + 1, 4) if z else None
    if a is None:
        raise ErrorExe("No queda sitio libre para el texto del aviso de extracomunitarios.")
    c.escribe(a, b)
    nuevos["cadenas"].append(a)
    return a


def texto_aviso(tipo: str, n: int) -> str:
    q = "contratar" if tipo == "S" else "alinear"
    if n == 0:
        return f"No se permite {q} jugadores extracomunitarios."
    return (f"No se permite {q}{'' if tipo == 'S' else ' a'} más de {n}"
            + (" jugador extracomunitario." if n == 1 else " jugadores extracomunitarios."))


def _referencias(c: Exe):
    """Funciones (en el hueco de .text) y textos (en el hueco de .rdata) que siguen en uso."""
    zt, zr = _zona_texto(c), _zona_rdata(c)
    st, tx = [], []
    for vt in _ORDEN:
        base = int(vt, 16)
        for i in (31, 32, 33, 34):
            try:
                fn = c.u32(base + i * 4)
            except ErrorExe:
                continue
            if _en(zt, fn) and fn not in st:
                st.append(fn)
            if i in (32, 34):
                v = _lee_fn(c, fn)
                if v is not None and _en(zr, v) and v not in tx:
                    tx.append(v)
    return st, tx


def _limpiar(c: Exe, antes, nuevos: dict) -> None:
    """Pone a ceros lo creado por el editor que ya no apunta ninguna tabla."""
    st, tx = _referencias(c)
    for a in dict.fromkeys(antes[0] + nuevos["stubs"]):
        if a not in st:
            c.escribe(a, bytes(8))
    for a in dict.fromkeys(antes[1] + nuevos["cadenas"]):
        if a not in tx:
            n = 0
            while c.u8(a + n) != 0 and n < 200:
                n += 1
            c.escribe(a, bytes(n + 1))


def _txt(n: int) -> str:
    return "Sin límite" if n == INF else str(n)


def campos(mb: bytes) -> list[dict] | None:
    e = _lee(Exe(mb))
    if not e:
        return None
    out = []
    for f in CLASES:
        vt, grupo, nombre = f[0], f[1], f[2]
        if vt not in e:
            continue
        for (suf, k), fab in zip(_TIPOS, (f[3], f[4])):
            v = e[vt][k]
            valores = list(range(MAXN + 1)) + [INF]
            if v not in valores:
                valores.append(v)
            out.append({
                "clave": f"{vt}_{suf}", "tipo": "opcion", "grupo": f"{grupo} · {nombre}",
                "label": f"{nombre} · {'en plantilla' if k == 'S' else 'alineados'}",
                "valor": v, "fabrica": fab, "min": 0, "max": MAXN,
                "opciones": [{"valor": x, "texto": _txt(x)} for x in valores],
                "help": ("Cuántos extracomunitarios puede tener un equipo en su plantilla: el juego no deja "
                         "fichar a más." if k == "S" else
                         "Cuántos extracomunitarios puede alinear un equipo a la vez.")
                        + f" De 0 a {MAXN} o «Sin límite» (desactiva la norma). De fábrica: {_txt(fab)}. "
                          "El aviso del juego se ajusta al número nuevo. Son extracomunitarios los jugadores "
                          "cuya nacionalidad no está en la lista de comunitarios (ajuste «Comunitarios»)."
            })
    return out


def _val(x, t: str) -> int:
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    if isinstance(x, bool) or not isinstance(x, int) or not (x == INF or 0 <= x <= MAXN):
        raise ErrorExe(f"{t}: valor entre 0 y {MAXN} o sin límite.")
    return x


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    e = _lee(c)
    if not e:
        raise ErrorExe("Extracomunitarios: no se reconoce el código en este ejecutable.")
    # Valores → filas {tabla: {S, L}} como las del editor original.
    filas: dict[str, dict] = {}
    for clave, v in (valores or {}).items():
        vt, _, suf = clave.partition("_")
        k = dict(_TIPOS).get(suf)
        if vt not in _POR_VT or k is None:
            raise ErrorExe(f"Extracomunitarios: ajuste desconocido «{clave}».")
        if v is not None:
            filas.setdefault(vt, {})[k] = v
    nuevos, antes = {"stubs": [], "cadenas": []}, _referencias(c)
    for vt in _ORDEN:
        if vt not in filas:
            continue
        f, v = _POR_VT[vt], filas[vt]
        if vt not in e:
            raise ErrorExe(f"{f[2]}: no se reconoce el código de esa competición en este ejecutable.")
        base = int(vt, 16)
        for k, fab, i_v, i_m, p_v, p_m in (("S", f[3], 31, 32, f[5], f[6]), ("L", f[4], 33, 34, f[7], f[8])):
            if k not in v:
                continue
            n = _val(v[k], f[2] + (", máximo en plantilla" if k == "S" else ", máximo alineable"))
            if n == e[vt][k]:
                continue
            if n == fab:            # de fábrica: se restauran los punteros originales
                c.escribe(base + i_v * 4, le32(p_v))
                c.escribe(base + i_m * 4, le32(p_m))
            else:                   # número propio y su aviso (sin límite: el aviso de fábrica)
                c.escribe(base + i_v * 4, le32(_fn_const(c, n, nuevos)))
                c.escribe(base + i_m * 4,
                          le32(p_m if n == INF else _fn_const(c, _cadena(c, texto_aviso(k, n), nuevos), nuevos)))
    _limpiar(c, antes, nuevos)
    return c.bytes()
