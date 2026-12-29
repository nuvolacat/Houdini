"""Día de la semana tras cambiar el año: las dos funciones gemelas (A y B) de Zeller del manager.exe.

· 5.0 / 6.0 y variantes: `formats/manager_dia_semana` (se aplica tras el año).
· PCF 7: `pcf7_ajustes.anio` (casilla «Corregir el día de la semana»), A y B.
· PCF 2001: `pcf2001_ajustes.anio` (A con la cueva del editor de 2001, B en sitio), mismo `k`.

Se comprueba de dos formas que la función reescrita con el año `y` hace lo mismo que la de fábrica con `y + k`:
  1. siempre: interpretando los bytes del ajuste de mes (lo único que cambia) con un intérprete mínimo de x86;
  2. si hay `unicorn`: emulando la función ENTERA (con la de validación a la que llama) para muchas fechas.
"""
import os
import struct
from datetime import date
from pathlib import Path

import pytest

from houdini_engine.formats import manager as MGR
from houdini_engine.formats import manager_dia_semana as MDS
from houdini_engine.formats import manager_text as MTX
from houdini_engine.formats import pcf7_ajustes as A7
from houdini_engine.formats import pcf2001_ajustes as A01
from houdini_engine.formats.pcf2001_ajustes.anio import mejor_desplazamiento, temporadas_cubiertas

_RAIZ = Path(__file__).resolve().parents[2]
_GDS = [Path(os.environ["HOUDINI_GAMEDATA"])] if os.environ.get("HOUDINI_GAMEDATA") else []
_GDS += [_RAIZ / "gamedata"]
EDICIONES_56 = ["pcf5oro", "pcf6oro", "pcf5", "pcf6", "premier6", "calcio6", "apertura97", "apertura98"]
KS = (1, -1, 2, -2, 6, -30, 27, 100, -100)


def _exe(ed: str) -> bytes:
    for gd in _GDS:
        for n in ("manager.exe", "MANAGER.EXE"):
            p = gd / ed / n
            if p.is_file():
                return p.read_bytes()
    pytest.skip(f"sin el manager.exe de {ed}")


def _cambiados(a: bytes, b: bytes) -> set[int]:
    return {i for i in range(len(a)) if a[i] != b[i]}


# --- 1. intérprete mínimo del ajuste de mes de Zeller -----------------------------------------------------------

def _ajuste_mes(d: bytes, o: int, fin: int, y: int, m: int) -> tuple[int, int]:
    """Ejecuta los bytes de `o` a `fin` (movsx r,[r] … inc eax) con eax = mes y [r] = año; devuelve (eax, r)."""
    eax, reg, menor, pc = m, None, None, o
    while pc != fin:
        b = d[pc]
        if d[pc:pc + 2] == b"\x0f\xbf":                      # movsx esi|edi, word [esi|edi]
            reg, pc = y, pc + 3
        elif b == 0x83 and d[pc + 1] == 0xF8:               # cmp eax, imm8
            menor, pc = eax < struct.unpack_from("<b", d, pc + 2)[0], pc + 3
        elif b == 0x3C:                                      # cmp al, imm8
            menor, pc = struct.unpack_from("<b", bytes([eax & 0xFF]))[0] < struct.unpack_from("<b", d, pc + 1)[0], pc + 2
        elif b == 0x83 and d[pc + 1] in (0xC6, 0xC7):       # add esi|edi, imm8
            reg, menor, pc = reg + struct.unpack_from("<b", d, pc + 2)[0], None, pc + 3
        elif b == 0x83 and d[pc + 1] == 0xC0:               # add eax, imm8
            eax, menor, pc = eax + struct.unpack_from("<b", d, pc + 2)[0], None, pc + 3
        elif b in (0x4E, 0x4F):                              # dec esi|edi
            reg, menor, pc = reg - 1, None, pc + 1
        elif b == 0x40:                                      # inc eax
            eax, menor, pc = eax + 1, None, pc + 1
        elif b == 0x7D:                                      # jge rel8 (tras un cmp)
            assert menor is not None
            pc += 2 + (0 if menor else struct.unpack_from("<b", d, pc + 1)[0])
        elif b == 0xEB:                                      # jmp rel8
            pc += 2 + struct.unpack_from("<b", d, pc + 1)[0]
        elif d[pc:pc + 3] == b"\xc7\x44\x24":               # mov dword [esp+x], imm32 (no toca flags)
            pc += 8
        else:
            raise AssertionError(f"instrucción inesperada {d[pc:pc + 4].hex()} en {pc}")
        assert o <= pc <= fin
    return eax, reg


def _comprueba_bloques(orig: bytes, nuevo: bytes, bloques: list[tuple[int, int]], k: int):
    for o, fin in bloques:
        for y in range(1900, 2200, 3):
            for m in range(1, 13):
                assert _ajuste_mes(nuevo, o, fin, y, m) == _ajuste_mes(orig, o, fin, y + k, m), (o, y, m, k)


# --- 2. emulación completa (unicorn) -----------------------------------------------------------------------------

def _off2va(d: bytes, off: int) -> int:
    p = struct.unpack_from("<I", d, 0x3C)[0]
    base = struct.unpack_from("<I", d, p + 0x34)[0]
    ns, so = struct.unpack_from("<H", d, p + 6)[0], struct.unpack_from("<H", d, p + 0x14)[0]
    for i in range(ns):
        va, rs, raw = struct.unpack_from("<III", d, p + 24 + so + i * 40 + 12)
        if raw <= off < raw + rs:
            return base + va + off - raw
    raise AssertionError(off)


def _inicio(d: bytes, o: int) -> int:
    """Principio de la función que contiene el offset `o` (tras el relleno nop/int3/ret de la anterior)."""
    i = o
    while not ((d[i - 1] in (0x90, 0xCC, 0xC3) and d[i - 2] in (0x90, 0xCC, 0xC3))
               or (d[i - 1] == 0xC3 and d[i:i + 3] == b"\x83\xec\x1c")):
        i -= 1
        assert o - i < 120
    return i


class _Emu:
    PILA, FECHA = 0x10000000, 0x10008000

    def __init__(self, d: bytes):
        uc = pytest.importorskip("unicorn")
        from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP
        self.regs = UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP
        p = struct.unpack_from("<I", d, 0x3C)[0]
        base = struct.unpack_from("<I", d, p + 0x34)[0]
        ns, so = struct.unpack_from("<H", d, p + 6)[0], struct.unpack_from("<H", d, p + 0x14)[0]
        self.mu = uc.Uc(uc.UC_ARCH_X86, uc.UC_MODE_32)
        self.mu.mem_map(base, (struct.unpack_from("<I", d, p + 0x50)[0] + 0xFFF) & ~0xFFF)
        self.mu.mem_write(base, d[:0x1000])
        for i in range(ns):
            vs, va, rs, raw = struct.unpack_from("<IIII", d, p + 24 + so + i * 40 + 8)
            self.mu.mem_write(base + va, d[raw:raw + min(rs, max(vs, rs))])
        self.mu.mem_map(self.PILA, 0x10000)

    def dia(self, fva: int, y: int, m: int, dd: int) -> int:
        eax, ecx, esp = self.regs
        self.mu.mem_write(self.FECHA, struct.pack("<hbb", y, dd, m))
        sp = self.PILA + 0xF000
        self.mu.mem_write(sp, struct.pack("<I", self.PILA))
        self.mu.reg_write(esp, sp)
        self.mu.reg_write(ecx, self.FECHA)
        self.mu.emu_start(fva, self.PILA, count=2000)
        return self.mu.reg_read(eax)


_AÑOS = range(1950, 2160)        # fuera de aquí algunas comprueban la fecha antes de calcular
_DIAS = (1, 17, 28)


def _comprueba_emulando(orig: bytes, funciones: list[int], parcheado, ks=KS):
    e0 = _Emu(orig)
    vas = [_off2va(orig, f) for f in funciones]
    ref = [{(y, m, dd): e0.dia(va, y, m, dd) for y in _AÑOS for m in range(1, 13) for dd in _DIAS} for va in vas]
    # la de fábrica da el día de la semana real (cada función con su numeración, pero fija)
    for r in ref:
        por_dia = {}
        for (y, m, dd), v in r.items():
            por_dia.setdefault(date(y, m, dd).weekday(), set()).add(v)
        assert all(len(v) == 1 for v in por_dia.values()) and len(por_dia) == 7
    for k in ks:
        e = _Emu(parcheado(k))
        for i, va in enumerate(vas):
            for y in range(1950, 2160, 3):
                if y + k not in _AÑOS:
                    continue
                for m in range(1, 13):
                    for dd in _DIAS:
                        assert e.dia(va, y, m, dd) == ref[i][(y + k, m, dd)], (hex(va), y, m, dd, k)


# --- 5.0 / 6.0 ---------------------------------------------------------------------------------------------------

def _con_k(d: bytes, k: int) -> bytes:
    b = bytearray(d)
    assert MDS.aplica_k(b, k)
    return bytes(b)


def _bloques_56(d: bytes) -> list[tuple[int, int]]:
    return [(o, c + 9) for o, c, _r in MDS.sitios(d)]


@pytest.mark.parametrize("ed", EDICIONES_56)
def test_56_dos_funciones_reconocidas_y_reversibles(ed):
    d = _exe(ed)
    ss = MDS.sitios(d)
    assert len(ss) == 2 and MDS.estado(d) == 0
    for k in KS:
        b = _con_k(d, k)
        assert MDS.estado(b) == k and len(MDS.sitios(b)) == 2
        zonas = {i for o, c, _r in ss for i in (*range(o + 3, o + 6), *range(c, c + 9))}
        assert _cambiados(d, b) <= zonas
        assert _con_k(b, 0) == d                                   # k = 0: vuelven los bytes de fábrica
        _comprueba_bloques(d, b, _bloques_56(d), k)


@pytest.mark.parametrize("ed", EDICIONES_56)
def test_56_emulando_la_funcion_entera(ed):
    d = _exe(ed)
    _comprueba_emulando(d, [_inicio(d, o) for o, _c, _r in MDS.sitios(d)], lambda k: _con_k(d, k))


@pytest.mark.parametrize("ed", EDICIONES_56)
def test_56_tras_el_ano_y_sin_pisar_lo_demas(ed):
    """Como al preparar el manager: año + efecto 2000 y luego la corrección; y ninguno de los demás arreglos
    del manager escribe en los bytes de las dos funciones."""
    d = _exe(ed)
    base = MTX.detect_base_year(d)
    y = 2026 if mejor_desplazamiento(2026, base) else 2027        # cada 28 años el calendario se repite (k = 0)
    b = bytearray(d)
    MTX.shift_years(b, y - base, base)
    MTX.patch_birthday_range(b)
    antes = bytes(b)
    k = MDS.corrige(b, y, base)
    assert k == mejor_desplazamiento(y, base) and k != 0
    assert temporadas_cubiertas(y, k, base) == 60
    assert MDS.estado(bytes(b)) == k
    zonas = {i for o, c, _r in MDS.sitios(d) for i in (*range(o, o + 6), *range(c, c + 9))}
    assert _cambiados(antes, bytes(b)) <= zonas
    assert _cambiados(d, antes).isdisjoint(zonas)
    # con el año de fábrica, nada que corregir
    b2 = bytearray(d)
    assert MDS.corrige(b2, base, base) == 0 and bytes(b2) == d

    tocados = {}

    def prueba(nombre, fn):
        x = bytearray(d)
        fn(x)
        tocados[nombre] = _cambiados(d, bytes(x)) & zonas

    r = MGR.restrictions_read(d)
    if r:
        prueba("restrictions", lambda x: MGR.restrictions_write(x, {e["key"]: not e.get("value", False) for e in r}))
    lim = MGR.limits_read(d)
    if lim:
        prueba("limits", lambda x: MGR.limits_write(x, {e["key"]: max(e["min"], min(e["max"], e["value"] + 1 if e["value"] < e["max"] else e["value"] - 1)) for e in lim}))
    eu = MGR.eurocups_read(d)
    if eu:
        prueba("eurocups", lambda x: MGR.eurocups_write(x, {c: [(p + 7) & 0xFFFF for p in v] for c, v in eu.items()}))
    t = MGR.tournament_lists_read(d)
    if t:
        prueba("tournaments", lambda x: MGR.tournament_lists_write(x, {e["key"]: [(p + 3) & 0xFFFF for p in e["pointers"]] for e in t}))
    cs = MGR.country_slots(d)
    if cs:
        prueba("countries", lambda x: MGR.countries_write(x, {g: list(reversed(v)) for g, v in cs.items()}))
    if MGR.SPAIN_MAP.get(len(d)):
        prueba("spain", lambda x: MGR.patch_spain(x, list(range(100, 120)), list(range(200, 222)),
                                                    [list(range(300 + 20 * g, 318 + 20 * g)) for g in range(4)]))
    if MGR.estadio_generico_estado(d) is not None:
        prueba("estadio", lambda x: MGR.estadio_generico_write(x, True))
    for f in MTX.scan(d):
        prueba(f"texto {f.key}/{f.field}", lambda x, f=f: MTX.apply(x, f.key, f.field, "X" * f.max_len))
    assert tocados and all(not v for v in tocados.values()), {n: v for n, v in tocados.items() if v}


def test_56_desconocido_no_se_toca():
    d = bytearray(_exe("pcf5oro"))
    o, _c, _r = MDS.sitios(d)[0]
    d[o + 6] ^= 0xFF                                               # una función que no es la que se conoce
    antes = bytes(d)
    assert MDS.estado(antes) is None
    assert MDS.corrige(d, 2026, 1996) is None and bytes(d) == antes
    # las dos con distinto k tampoco
    b = bytearray(_con_k(_exe("pcf5oro"), 3))
    o2, _c2, _r2 = MDS.sitios(b)[1]
    b[o2 + 5] = 4
    assert MDS.estado(bytes(b)) is None and not MDS.aplica_k(b, 1)


# --- PCF 7 y PCF 2001 ---------------------------------------------------------------------------------------------

def _exe_de(ruta: str) -> bytes:
    for gd in _GDS:
        p = gd / ruta
        if p.is_file():
            return p.read_bytes()
    pytest.skip(f"sin {ruta}")


def test_pcf7_las_dos_funciones():
    an = A7.MODULOS["anio"]
    mb = _exe_de("FUTBOL7/MANAGER.EXE")
    assert an.DIA_B_SITIO == an.DIA_SITIO + 160
    # la B es la misma rutina: el mismo ajuste de mes y el mismo cálculo (salvo la constante y la tabla de salida)
    a, b = an.DIA_SITIO - 26, an.DIA_B_SITIO - 26
    assert mb[a:a + 3] == mb[b:b + 3] == b"\x56\x8b\xf1"
    assert mb[an.DIA_SITIO:an.DIA_SITIO + 15] == mb[an.DIA_B_SITIO:an.DIA_B_SITIO + 15] == an.DIA_ORIGINAL

    def con(k):
        x = bytearray(mb)
        for s in an.DIA_SITIOS:
            x[s:s + 15] = an._dia_reescrito(k) if k else an.DIA_ORIGINAL
        return bytes(x)

    _comprueba_bloques(mb, con(5), [(s, s + 15) for s in an.DIA_SITIOS], 5)
    _comprueba_emulando(mb, [a, b], con, ks=(1, -1, 6, -28, 27))
    # lo que escribe el ajuste: las dos con el k del año
    x = an.aplicar(mb, {"anio": 2026, "dia_semana": True})
    k = mejor_desplazamiento(2026, 1999)
    assert all(x[s:s + 15] == an._dia_reescrito(k) for s in an.DIA_SITIOS)


def test_pcf2001_la_b_se_queda_de_fabrica():
    """La gemela B ya no se reescribe (15-dic-2026): sin validar en el juego, y en 6.0 Oro tocar
    estas funciones dejaba las pantallas con los colores revueltos. La A sigue por cueva, como el editor de 2001."""
    an = A01.anio
    mb = _exe_de("PCF2001/manager.exe")
    assert an.DIA_B_SITIO == an.DIA_SITIO + 160
    assert mb[an.DIA_B_SITIO:an.DIA_B_SITIO + 15] == an.DIA_B_ORIGINAL
    for y in (2001, 2026, 2077):
        x = an.aplicar(mb, {"anio": y})
        anio, k = an.estado(x)
        assert anio == y and k == mejor_desplazamiento(y) and k != 0
        assert x[an.DIA_B_SITIO:an.DIA_B_SITIO + 15] == an.DIA_B_ORIGINAL
        assert an.aplicar(x, {"anio": 2000}) == mb
    # un manager hecho con la versión del 12-dic (la B corregida con el mismo k) se reconoce, y al volver a aplicar el
    # año la B vuelve a la de fábrica
    k = mejor_desplazamiento(2026)
    x = bytearray(an.aplicar(mb, {"anio": 2026}))
    x[an.DIA_B_SITIO:an.DIA_B_SITIO + 15] = an._dia_b(k)
    assert an.estado(bytes(x)) == (2026, k)
    assert an.aplicar(bytes(x), {"anio": 2026}) == an.aplicar(mb, {"anio": 2026})
    # la B con otro k: no se reconoce
    x[an.DIA_B_SITIO + 5] ^= 1
    assert isinstance(an.estado(bytes(x)), str)
