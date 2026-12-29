"""PCF Selección Española Mundial '98 (Dinamic, 1998) — ficheros FDI de `DBDAT`.

Ficheros: `EQ022022.fdi` (selecciones), `Ju022022.fdi` (jugadores), `en022022.fdi`
(seleccionadores) y `Sedes98.fdi` (sedes/estadios). El parche de datos «Camacho» trae
`EQ/JU/EN022022.FDI` con **el mismo formato** (cambian los datos, no la estructura).

Contenedor (distinto del de PCF7/2000, que usa entradas fijas de 13 B):

    "DMFIv1.0" · 8 B (ceros) · u32 n
    n × { u32 código · u8 largo · nombre latin-1 («0001.DBC» en EQ/Sedes, «00001.DBC» en
          JU/EN) · u32 inicio · u32 largo }
    registros contiguos, en el orden del índice

El juego localiza cada registro por (inicio, largo) del índice, así que al reescribir se
recalculan los dos y los registros pueden crecer o encoger.

Cadenas: u16 LE de longitud + bytes XOR 0x61 (latin-1), como en el resto de la familia.
`suma_largos` (u16 al principio de jugador, equipo y entrenador) = Σ(len+1) de las cadenas
«con nombre»; se recalcula al escribir (comprobado igual en los 3.442 registros).

JUGADOR
    u16 suma_largos (apodo, nombre, lugar_nacimiento, club, internacionalidades)
    u32 código · u32 equipo (código de selección; 9900 = bolsa «Jugadores Españoles»)
    st apodo · st nombre
    u16 nacionalidad · u16 país natal
    u8 día · u8 mes · u16 año
    st lugar_nacimiento · st club · st internacionalidades (texto: «55», «0», «-»)
    u8 dorsal (en la selección) · u8 posicion_alineacion (1-11 = once titular, 12.. banquillo)
    u8 altura (cm) · u8 peso (kg)
    u8 piel (1-3) · u8 pelo (1-6) · u8 puesto (0 POR, 1 DEF, 2 MED, 3 DEL)
    6 × u8 demarcaciones (1-18, 0 = vacía; tabla de DEMARCACIONES)
    10 × u8 medias (orden de MEDIAS)
    4 × st textos: características, palmarés, internacional, anecdotario («x» = vacío)
    u16 n · n × 5 st trayectoria (temporada, club, división, partidos, goles)

EQUIPO (selección)
    u16 suma_largos (nombre, capital, federación, presidente, dirección, nombres de mundiales)
    u32 entrenador (código en en022022.fdi; 0 = sin seleccionador)
    u16 n · n × u32 jugadores (la convocatoria, en orden)
    u16 país · st nombre
    7 B estilo (toque, contragolpe, ataque, entradas, marcaje, despejes, presión — por
        analogía con PCF7, mismos rangos) · 2 B desconocido_1
    174 B desconocido_2 (87 × u16; idéntico en todas las selecciones no jugables:
        probablemente la táctica/colocación por defecto)
    u32 habitantes · u32 superficie (km²)
    st capital · st federación · u16 fundación · u16 afiliación FIFA
    st presidente · st dirección
    u32 clubes · u32 jugadores federados · u32 entrenadores · u32 árbitros
    u16 n · n × (st «Italia '34», u8 resultado: RESULTADOS_MUNDIAL)
    6 × u16 historial en mundiales: PJ, G, E, P, GF, GC
    7 × u16 subcampeonatos · 7 × u16 títulos (orden COMPETICIONES)

ENTRENADOR
    u16 suma_largos (nombre, apellidos) · u32 código · u16 equipo
    st nombre · st apellidos · u8 día · u8 mes · u16 año-1900
    3 × st textos: comentario (sistema de juego), palmarés, perfil
    u16 n · n × 4 st trayectoria (temporada, equipo, división, puesto)

SEDE
    st ciudad · st estadio · 4 B desconocido_1 (siempre 0) · u8 latitud (grados)
    u16 país · u16 año (solo en las sedes francesas) · u32 capacidad
    st descripción · st desconocido_2 («¿?» o vacía)

Las medias se han identificado cruzando con la base de PCF 7 (temporada 98/99), que
trae los mismos valores para los mismos jugadores: Raúl PCF7 VE86 RE87 AG88 CA95 REM85 REG90
PAS85 TIR81 ENT34 POR9 → aquí 90 85 85 81 34 9 86 87 88 95; Hierro y Cañizares igual.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

from .pcf7 import _R, _W, _sumalargos

MAGIC = b"DMFIv1.0"

# orden de las 10 medias en el registro (≠ PCF7: primero las técnicas, luego las físicas)
MEDIAS = ("regate", "remate", "pase", "tiro", "entradas", "portero",
          "velocidad", "resistencia", "agresividad", "calidad")

PUESTOS = ("Portero", "Defensa", "Medio", "Delantero")

# 1-18; nombres de Dbasesel.exe (mismo orden que PCF6), contrastados con la convocatoria
# (Ferrer 2, Sergi 3, Nadal 4, Alkorta 6, Hierro 15, Morientes 9, Etxeberria 12…)
DEMARCACIONES = {
    1: "Portero", 2: "Lateral derecho", 3: "Lateral izquierdo", 4: "Líbero",
    5: "Central izquierdo", 6: "Central derecho", 7: "Centrocampista banda derecha",
    8: "Interior derecho", 9: "Delantero centro", 10: "Medio centro organizador",
    11: "Centrocampista banda izquierda", 12: "Extremo derecho",
    13: "Media punta por el centro", 14: "Extremo izquierdo",
    15: "Medio centro defensivo", 16: "Media punta por la derecha",
    17: "Media punta por la izquierda", 18: "Interior izquierdo",
}

# subcampeonatos[i] / titulos[i] del equipo
COMPETICIONES = ("Mundial", "Eurocopa", "Copa América", "Copa de África", "Copa de Asia",
                 "Copa de la CONCACAF", "Copa Confederaciones")

RESULTADOS_MUNDIAL = {1: "primera fase", 2: "octavos/segunda fase", 3: "cuartos",
                      4: "cuarto puesto", 5: "tercer puesto", 6: "subcampeón", 7: "campeón"}

ESTILO = ("toque", "contragolpe", "ataque", "entradas", "marcaje", "despejes", "presion")

CODIGO_BOLSA = 9900       # «Jugadores Españoles»: los convocables que no están en la lista
CODIGO_ESPANA = 22

_TEXTOS_JUG = ("caracteristicas", "palmares", "internacional", "anecdotario")
_TEXTOS_ENT = ("comentario", "palmares", "perfil")
_ANCHO_DBC = {"EQ": 4, "SED": 4, "JUG": 5, "ENT": 5}


# ------------------------------------------------------------------ modelos
@dataclass
class Jugador:
    code: int
    equipo: int = 0
    apodo: str = ""
    nombre: str = ""
    nacionalidad: int = 0
    pais_natal: int = 0
    dia: int = 1
    mes: int = 1
    anyo: int = 1970
    lugar_nacimiento: str = ""
    club: str = ""
    internacionalidades: str = "0"     # texto tal cual («55», «0», «-»)
    dorsal: int = 0
    posicion_alineacion: int = 0       # 1-11 titular; 12+ banquillo
    altura: int = 0
    peso: int = 0
    piel: int = 1
    pelo: int = 1
    puesto: int = 0                    # 0 POR · 1 DEF · 2 MED · 3 DEL
    demarcaciones: list = field(default_factory=lambda: [0] * 6)
    medias: bytes = b"\x00" * 10       # orden MEDIAS
    caracteristicas: str = "x"
    palmares: str = "x"
    internacional: str = "x"
    anecdotario: str = "x"
    trayectoria: list = field(default_factory=list)   # [[temporada, club, div, pj, goles]]
    dbc: str = ""                      # nombre en el índice («00020.DBC»)
    raw: bytes = b""
    opaque: bool = False

    def media(self, nombre: str) -> int:
        return self.medias[MEDIAS.index(nombre)]

    def set_media(self, nombre: str, valor: int):
        m = bytearray(self.medias)
        m[MEDIAS.index(nombre)] = valor & 0xFF
        self.medias = bytes(m)


@dataclass
class Equipo:
    code: int
    entrenador: int = 0
    jugadores: list = field(default_factory=list)     # códigos u32, orden de la convocatoria
    pais: int = 0
    nombre: str = ""
    estilo: bytes = b"\x00" * 7                        # ver ESTILO (identificación por analogía)
    desconocido_1: bytes = b"\x00" * 2
    desconocido_2: bytes = b"\x00" * 174
    habitantes: int = 0
    superficie: int = 0
    capital: str = "NULL"
    federacion: str = "NULL"
    fundacion: int = 0
    afiliacion_fifa: int = 0
    presidente: str = "NULL"
    direccion: str = "NULL"
    clubes: int = 0
    federados: int = 0
    entrenadores_federados: int = 0
    arbitros: int = 0
    mundiales: list = field(default_factory=list)     # [(«Italia '34», resultado)]
    historial: list = field(default_factory=lambda: [0] * 6)   # PJ G E P GF GC
    subcampeonatos: list = field(default_factory=lambda: [0] * 7)
    titulos: list = field(default_factory=lambda: [0] * 7)
    dbc: str = ""
    raw: bytes = b""
    opaque: bool = False

    def estilo_campos(self) -> dict:
        return dict(zip(ESTILO, self.estilo))


@dataclass
class Entrenador:
    code: int
    equipo: int = 0
    nombre: str = ""
    apellidos: str = ""
    dia: int = 1
    mes: int = 1
    anyo: int = 1900                   # en el fichero va como u16 año-1900
    comentario: str = "-"
    palmares: str = "-"
    perfil: str = "-"
    trayectoria: list = field(default_factory=list)   # [[temporada, equipo, div, puesto]]
    dbc: str = ""
    raw: bytes = b""
    opaque: bool = False


@dataclass
class Sede:
    code: int
    ciudad: str = ""
    estadio: str = ""
    desconocido_1: bytes = b"\x00" * 4
    latitud: int = 0
    pais: int = 0
    anyo: int = 0
    capacidad: int = 0
    descripcion: str = "¿?"
    desconocido_2: str = "¿?"
    dbc: str = ""
    raw: bytes = b""
    opaque: bool = False


@dataclass
class FdiFile:
    kind: str                          # "EQ" | "JUG" | "ENT" | "SED"
    records: list = field(default_factory=list)
    cabecera: bytes = b"\x00" * 8      # bytes 8..16 del contenedor (ceros en los originales)


# ------------------------------------------------------------------ jugador
def _parse_jugador(r: _R, code: int) -> Jugador:
    r.u16()                                           # suma_largos (derivado)
    p = Jugador(code=r.u32())
    p.equipo = r.u32()
    p.apodo = r.st(); p.nombre = r.st()
    p.nacionalidad = r.u16(); p.pais_natal = r.u16()
    p.dia = r.u8(); p.mes = r.u8(); p.anyo = r.u16()
    p.lugar_nacimiento = r.st(); p.club = r.st(); p.internacionalidades = r.st()
    p.dorsal = r.u8(); p.posicion_alineacion = r.u8()
    p.altura = r.u8(); p.peso = r.u8()
    p.piel = r.u8(); p.pelo = r.u8(); p.puesto = r.u8()
    p.demarcaciones = list(r.raw(6))
    p.medias = r.raw(10)
    for nom in _TEXTOS_JUG:
        setattr(p, nom, r.st())
    n = r.u16()
    p.trayectoria = [[r.st() for _ in range(5)] for _ in range(n)]
    return p


def _ser_jugador(p: Jugador) -> bytes:
    if p.opaque and p.raw:
        return p.raw
    w = _W()
    w.u16(_sumalargos(p.apodo, p.nombre, p.lugar_nacimiento, p.club, p.internacionalidades))
    w.u32(p.code); w.u32(p.equipo)
    w.st(p.apodo); w.st(p.nombre)
    w.u16(p.nacionalidad); w.u16(p.pais_natal)
    w.u8(p.dia); w.u8(p.mes); w.u16(p.anyo)
    w.st(p.lugar_nacimiento); w.st(p.club); w.st(p.internacionalidades)
    w.u8(p.dorsal); w.u8(p.posicion_alineacion)
    w.u8(p.altura); w.u8(p.peso)
    w.u8(p.piel); w.u8(p.pelo); w.u8(p.puesto)
    dem = (list(p.demarcaciones) + [0] * 6)[:6]
    w.raw(bytes(v & 0xFF for v in dem))
    w.raw((bytes(p.medias) + b"\x00" * 10)[:10])
    for nom in _TEXTOS_JUG:
        w.st(getattr(p, nom))
    w.u16(len(p.trayectoria))
    for fila in p.trayectoria:
        for s in fila:
            w.st(s)
    return bytes(w.b)


# ------------------------------------------------------------------ equipo
def _parse_equipo(r: _R, code: int) -> Equipo:
    r.u16()                                           # suma_largos (derivado)
    t = Equipo(code=code)
    t.entrenador = r.u32()
    n = r.u16()
    t.jugadores = [r.u32() for _ in range(n)]
    t.pais = r.u16(); t.nombre = r.st()
    t.estilo = r.raw(7); t.desconocido_1 = r.raw(2); t.desconocido_2 = r.raw(174)
    t.habitantes = r.u32(); t.superficie = r.u32()
    t.capital = r.st(); t.federacion = r.st()
    t.fundacion = r.u16(); t.afiliacion_fifa = r.u16()
    t.presidente = r.st(); t.direccion = r.st()
    t.clubes = r.u32(); t.federados = r.u32()
    t.entrenadores_federados = r.u32(); t.arbitros = r.u32()
    n = r.u16()
    t.mundiales = [(r.st(), r.u8()) for _ in range(n)]
    t.historial = [r.u16() for _ in range(6)]
    t.subcampeonatos = [r.u16() for _ in range(7)]
    t.titulos = [r.u16() for _ in range(7)]
    return t


def _ser_equipo(t: Equipo) -> bytes:
    if t.opaque and t.raw:
        return t.raw
    w = _W()
    w.u16(_sumalargos(t.nombre, t.capital, t.federacion, t.presidente, t.direccion,
                      *(m[0] for m in t.mundiales)))
    w.u32(t.entrenador)
    w.u16(len(t.jugadores))
    for c in t.jugadores:
        w.u32(c)
    w.u16(t.pais); w.st(t.nombre)
    w.raw(t.estilo); w.raw(t.desconocido_1); w.raw(t.desconocido_2)
    w.u32(t.habitantes); w.u32(t.superficie)
    w.st(t.capital); w.st(t.federacion)
    w.u16(t.fundacion); w.u16(t.afiliacion_fifa)
    w.st(t.presidente); w.st(t.direccion)
    w.u32(t.clubes); w.u32(t.federados); w.u32(t.entrenadores_federados); w.u32(t.arbitros)
    w.u16(len(t.mundiales))
    for nom, res in t.mundiales:
        w.st(nom); w.u8(res)
    for v in list(t.historial) + list(t.subcampeonatos) + list(t.titulos):
        w.u16(v)
    return bytes(w.b)


# ------------------------------------------------------------------ entrenador
def _parse_entrenador(r: _R, code: int) -> Entrenador:
    r.u16()                                           # suma_largos (derivado)
    c = Entrenador(code=r.u32())
    c.equipo = r.u16()
    c.nombre = r.st(); c.apellidos = r.st()
    c.dia = r.u8(); c.mes = r.u8(); c.anyo = r.u16() + 1900
    for nom in _TEXTOS_ENT:
        setattr(c, nom, r.st())
    n = r.u16()
    c.trayectoria = [[r.st() for _ in range(4)] for _ in range(n)]
    return c


def _ser_entrenador(c: Entrenador) -> bytes:
    if c.opaque and c.raw:
        return c.raw
    w = _W()
    w.u16(_sumalargos(c.nombre, c.apellidos))
    w.u32(c.code); w.u16(c.equipo)
    w.st(c.nombre); w.st(c.apellidos)
    w.u8(c.dia); w.u8(c.mes); w.u16(c.anyo - 1900)
    for nom in _TEXTOS_ENT:
        w.st(getattr(c, nom))
    w.u16(len(c.trayectoria))
    for fila in c.trayectoria:
        for s in fila:
            w.st(s)
    return bytes(w.b)


# ------------------------------------------------------------------ sede
def _parse_sede(r: _R, code: int) -> Sede:
    s = Sede(code=code)
    s.ciudad = r.st(); s.estadio = r.st()
    s.desconocido_1 = r.raw(4); s.latitud = r.u8()
    s.pais = r.u16(); s.anyo = r.u16(); s.capacidad = r.u32()
    s.descripcion = r.st(); s.desconocido_2 = r.st()
    return s


def _ser_sede(s: Sede) -> bytes:
    if s.opaque and s.raw:
        return s.raw
    w = _W()
    w.st(s.ciudad); w.st(s.estadio)
    w.raw(s.desconocido_1); w.u8(s.latitud)
    w.u16(s.pais); w.u16(s.anyo); w.u32(s.capacidad)
    w.st(s.descripcion); w.st(s.desconocido_2)
    return bytes(w.b)


# ------------------------------------------------------------------ contenedor
_PARSE = {"EQ": _parse_equipo, "JUG": _parse_jugador, "ENT": _parse_entrenador,
          "SED": _parse_sede}
_SER = {"EQ": _ser_equipo, "JUG": _ser_jugador, "ENT": _ser_entrenador, "SED": _ser_sede}
_CLS = {"EQ": Equipo, "JUG": Jugador, "ENT": Entrenador, "SED": Sede}


def detect_kind(name: str) -> str:
    u = name.replace("\\", "/").rsplit("/", 1)[-1].upper()
    for pref, kind in (("EQ", "EQ"), ("JU", "JUG"), ("EN", "ENT"), ("SEDE", "SED")):
        if u.startswith(pref):
            return kind
    raise ValueError(f"no sé qué FDI de Mundial '98 es: {name}")


def leer_indice(data: bytes) -> list:
    """[(código, nombre, inicio, largo)] del índice del contenedor."""
    if data[:8] != MAGIC:
        raise ValueError("no es un FDI (falta DMFIv1.0)")
    n = struct.unpack_from("<I", data, 16)[0]
    o, out = 20, []
    for _ in range(n):
        code, ln = struct.unpack_from("<IB", data, o); o += 5
        nombre = data[o:o + ln].decode("latin-1"); o += ln
        ini, largo = struct.unpack_from("<II", data, o); o += 8
        out.append((code, nombre, ini, largo))
    return out


def parse(data: bytes, kind: str) -> FdiFile:
    """Parsea un FDI de Mundial '98 / Camacho. `kind` ∈ {'EQ','JUG','ENT','SED'} o nombre
    de fichero. Un registro que no cuadre (o que no se reescriba idéntico) se guarda crudo
    con `opaque=True`, para no perder el fichero entero."""
    if kind not in _PARSE:
        kind = detect_kind(kind)
    f = FdiFile(kind=kind, cabecera=bytes(data[8:16]))
    for code, nombre, ini, largo in leer_indice(data):
        blob = bytes(data[ini:ini + largo])
        try:
            r = _R(data, ini)
            rec = _PARSE[kind](r, code)
            if r.p != ini + largo:
                raise ValueError(f"{kind} {code}: leídos {r.p - ini} de {largo}")
            if rec.code != code:
                raise ValueError(f"{kind}: código {rec.code} en el registro y {code} en el índice")
            if _SER[kind](rec) != blob:
                raise ValueError(f"{kind} {code}: no se reescribe idéntico")
        except Exception:  # noqa: BLE001 — registro raro: se conserva en crudo
            rec = _CLS[kind](code=code, raw=blob, opaque=True)
        rec.dbc = nombre
        f.records.append(rec)
    return f


def _nombre_dbc(kind: str, rec) -> str:
    """El nombre original si sigue siendo el de su código; si no (registro nuevo o con el
    código cambiado), «NNNN.DBC» con el ancho de su tipo."""
    base = rec.dbc.rsplit(".", 1)[0]
    if rec.dbc and base.isdigit() and int(base) == rec.code:
        return rec.dbc
    return f"{rec.code:0{_ANCHO_DBC[kind]}d}.DBC"


def serialize(f: FdiFile) -> bytes:
    """Reconstruye el FDI: índice con nombres de longitud variable y (inicio, largo)
    recalculados; registros contiguos en el orden de la lista."""
    ser = _SER[f.kind]
    bloques = [ser(rec) for rec in f.records]
    nombres = [_nombre_dbc(f.kind, rec).encode("latin-1") for rec in f.records]
    inicio = 20 + sum(13 + len(nm) for nm in nombres)
    out = bytearray(MAGIC + (bytes(f.cabecera) + b"\x00" * 8)[:8]
                    + struct.pack("<I", len(bloques)))
    for rec, nm, blk in zip(f.records, nombres, bloques):
        out += struct.pack("<IB", rec.code, len(nm)) + nm + struct.pack("<II", inicio, len(blk))
        inicio += len(blk)
    for blk in bloques:
        out += blk
    return bytes(out)


# ------------------------------------------------------------------ utilidades
def convocatoria(eq: FdiFile, jug: FdiFile, codigo_equipo: int = CODIGO_ESPANA) -> list:
    """Jugadores del equipo en el orden de su lista (los que no existan se omiten)."""
    por_codigo = {p.code: p for p in jug.records}
    for t in eq.records:
        if t.code == codigo_equipo:
            return [por_codigo[c] for c in t.jugadores if c in por_codigo]
    return []
