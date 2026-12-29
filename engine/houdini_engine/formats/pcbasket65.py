"""PC Basket 6.5 (Dinamic, 1998; el CD pone «PC Basket 6.0»): la base de equipos DBDAT/EQ022022.PKF.

La estructura de los equipos y de los jugadores está sacada del editor de PC Basket de Mou
(editorpcbasket, GPL v3), con permiso de su autor (ver THIRD_PARTY_LICENSES.md). El editor de Mou escribe sus
propios DBC simplificados; los del CD llevan mucho más (historia, palmarés, listas de anotadores, siete textos por
jugador y sus estadísticas por temporada), así que este módulo es una implementación propia de Houdini comprobada
contra los 177 equipos del CD: cada equipo se recorre entero hasta su último byte.

Contenedor: EQ022022.PKF es el PKF de Dinamic de siempre (ver `imagenes_pkf.py`), con un DBC por equipo
(EQBAnnnn.DBC). Houdini solo cambia los DBC que se editan y, si el nuevo no cabe en su sitio, lo añade al final y
repunta su entrada; sin cambios el PKF sale idéntico byte a byte.

DBC (todo seguido, sin índice; cadenas = u16 de longitud + texto Latin-1 con XOR 0x61):
- 36 bytes «Copyright (c)1997 Dinamic Multimedia» + 6 bytes.
- Equipo: nombre corto, pabellón, u8 país, u16 aforo, 2 bytes, nombre largo, apodo, razón social, dirección,
  u16 año de fundación. Los 21 equipos de la ACB siguen con 4 bytes, presidente, u32 presupuesto (millones),
  u32, patrocinador, marca de ropa, historia y mucho más hasta los entrenadores; el resto (Europa, selecciones,
  libres) lleva 60 bytes y su entrenador (u8 2, u16 número, nombre).
- Entrenadores de la ACB (1.º y, casi siempre, 2.º; van justo antes del primer jugador): u8 2, u16 número (el
  de su foto, ENTnnnnn en los PKF de fotos), nombre corto, nombre completo y 5
  textos: perfil, palmarés, historial (una línea por temporada), anecdotario y última temporada (los de la ficha
  del entrenador en la base de datos del juego).
- Jugadores, cada uno empieza por 0x01: u16 puntero (el de sus fotos), u8 dorsal, nombre corto, nombre largo,
  u16 orden en la plantilla, u8 demarcación (1 base … 5 pívot), 8 bytes de táctica, u8 país, u8 piel, 4 bytes
  (pelo, barba, ?, demarcación − 1), u8 día, u8 mes, u16 año de nacimiento, u8 altura (cm), u8 peso (kg).
  Ficha completa (ACB): u8 procedencia, ciudad, club de procedencia, nacionalidad, 7 textos, u16 n y (n + 1) × 2
  temporadas de 62 bytes (u16 año + 30 × u16). Las dos fichas acaban con las 11 medias (0-99).
- Un 0x00 cierra el equipo (es el último byte del DBC).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

from . import imagenes_pkf

XOR = 0x61
COD = "latin-1"
FICHERO = "EQ022022.PKF"
CABECERA = 42
POSICIONES = ("Base", "Escolta", "Alero", "Ala-pívot", "Pívot")
MEDIAS = ("Velocidad", "Resistencia", "Agresividad", "Salto", "Oculta", "Defensa", "Tiro de 2", "Tiro de 3",
          "Tiros libres", "Rebotes", "Asistencias")
FABRICA = {"equipos": 177, "jugadores": 1986, "completos": 21}
# topes de longitud: los más largos del CD con algo de margen (el juego reserva poco sitio en las listas)
TOPES = {"corto": 20, "largo": 40, "pabellon": 40, "direccion": 80, "presidente": 50, "patrocinador": 40,
         "equipador": 40, "nombre_equipo": 40}
TEXTOS_JUGADOR = 7
TEMPORADA = 62
TEXTOS_ENTRENADOR = ("Perfil", "Palmarés", "Historial", "Anecdotario", "Última temporada")
TOPE_TEXTO = 60000             # u16 de longitud


class ErrorPCB65(ValueError):
    pass


def _cad(b: bytes) -> str:
    return bytes(x ^ XOR for x in b).decode(COD)


def _bytes_cad(s: str, campo: str, tope: int) -> bytes:
    try:
        e = s.encode(COD)
    except UnicodeEncodeError as ex:
        raise ErrorPCB65(f"{campo}: el carácter «{s[ex.start]}» no existe en el juego") from None
    if len(e) > tope:
        raise ErrorPCB65(f"{campo}: más de {tope} caracteres")
    return struct.pack("<H", len(e)) + bytes(x ^ XOR for x in e)


class _L:
    def __init__(self, d: bytes, p: int = 0):
        self.d, self.p = d, p

    def u8(self) -> int:
        if self.p >= len(self.d):
            raise EOFError
        self.p += 1
        return self.d[self.p - 1]

    def u16(self) -> int:
        v = struct.unpack_from("<H", self.d, self.p)[0]
        self.p += 2
        return v

    def u32(self) -> int:
        v = struct.unpack_from("<I", self.d, self.p)[0]
        self.p += 4
        return v

    def st(self) -> tuple[int, str]:
        p = self.p
        n = self.u16()
        b = self.d[self.p:self.p + n]
        if len(b) != n:
            raise EOFError
        self.p += n
        return p, _cad(b)


# ------------------------------------------------------------------ registros
@dataclass
class Jugador:
    puntero: int
    dorsal: int
    corto: str
    largo: str
    demarcacion: int             # 1 base … 5 pívot
    pais: int
    piel: int
    dia: int
    mes: int
    anyo: int
    altura: int
    peso: int
    medias: list[int]
    completo: bool
    off: int = 0                 # dónde empieza (el 0x01)
    campos: dict = field(default_factory=dict, repr=False)   # nombre -> posición en el DBC

    @property
    def posicion(self) -> str:
        return POSICIONES[self.demarcacion - 1] if 1 <= self.demarcacion <= 5 else "?"


@dataclass
class Entrenador:
    numero: int                  # el de su foto (ENTnnnnn)
    corto: str
    largo: str | None            # None en los equipos sin ficha ACB (solo llevan un nombre)
    textos: list[str]            # TEXTOS_ENTRENADOR (vacía en los equipos sin ficha ACB)
    off: int = 0                 # dónde empieza (el 0x02)
    campos: dict = field(default_factory=dict, repr=False)   # corto, largo, texto0… -> posición de la cadena


@dataclass
class Equipo:
    fichero: str                 # EQBA0001.DBC
    numero: int
    completo: bool               # ficha ACB (con historia y textos)
    corto: str
    pabellon: str
    pais: int
    aforo: int
    largo: str
    direccion: str
    fundacion: int
    presidente: str | None
    presupuesto: int | None
    patrocinador: str | None
    equipador: str | None
    entrenador: str | None       # solo en los equipos sin ficha ACB
    jugadores: list[Jugador]
    campos: dict = field(default_factory=dict, repr=False)
    entrenadores: list[Entrenador] = field(default_factory=list)


# ------------------------------------------------------------------ lectura de un DBC
def _cabeza_jugador(t: _L, j: dict) -> None:
    j["puntero"] = t.u16()
    j["c_dorsal"] = t.p
    j["dorsal"] = t.u8()
    j["c_corto"], j["corto"] = t.st()
    j["c_largo"], j["largo"] = t.st()
    t.u16()                                   # orden en la plantilla
    j["c_demarcacion"] = t.p
    j["demarcacion"] = t.u8()
    t.p += 8                                  # táctica
    j["c_pais"] = t.p
    j["pais"] = t.u8()
    j["piel"] = t.u8()
    j["c_bis"] = t.p + 3
    t.p += 4
    j["c_dia"] = t.p
    j["dia"], j["mes"], j["anyo"] = t.u8(), t.u8(), t.u16()
    j["altura"], j["peso"] = t.u8(), t.u8()


def _cola_completa(d: bytes, p: int) -> int | None:
    """Tras los textos: u16 n, (n + 1) × 2 temporadas y 11 medias. Devuelve dónde van las medias."""
    if p + 2 > len(d):
        return None
    n = struct.unpack_from("<H", d, p)[0]
    if n > 60:
        return None
    q = p + 2 + (n + 1) * 2 * TEMPORADA
    if q + 12 > len(d):
        return None
    return q


def _jugadores_desde(d: bytes, p0: int, completo: bool) -> list[Jugador] | None:
    """Los jugadores desde p0 si la cadena entera llega justo al 0x00 final; si no, None."""
    t, out = _L(d, p0), []
    try:
        while True:
            ini = t.p
            b = t.u8()
            if b != 1:
                return out if (b == 0 and t.p == len(d)) else None
            j: dict = {}
            _cabeza_jugador(t, j)
            if not 1 <= j["demarcacion"] <= 5:
                return None
            if completo:
                t.u8()
                for _ in range(3 + TEXTOS_JUGADOR):
                    t.st()
                q = _cola_completa(d, t.p)
                if q is None:
                    return None
                t.p = q
            c_medias = t.p
            medias = list(d[t.p:t.p + 11])
            t.p += 11
            if len(medias) != 11 or max(medias) > 99:
                return None
            campos = {k[2:]: v for k, v in j.items() if k.startswith("c_")}
            campos["medias"] = c_medias
            out.append(Jugador(puntero=j["puntero"], dorsal=j["dorsal"], corto=j["corto"], largo=j["largo"],
                               demarcacion=j["demarcacion"], pais=j["pais"], piel=j["piel"], dia=j["dia"],
                               mes=j["mes"], anyo=j["anyo"], altura=j["altura"], peso=j["peso"],
                               medias=medias, completo=completo, off=ini, campos=campos))
    except (EOFError, struct.error, UnicodeDecodeError):
        return None


def _primer_jugador(d: bytes, desde: int, completo: bool) -> tuple[int, list[Jugador]] | None:
    p = desde
    while True:
        p = d.find(b"\x01", p)
        if p < 0:
            # equipo sin jugadores: el 0x00 final
            return (len(d) - 1, []) if d[-1:] == b"\x00" else None
        r = _jugadores_desde(d, p, completo)
        if r is not None:
            return p, r
        p += 1


def _fin_entrenador(d: bytes, p: int) -> int | None:
    """Dónde acaba un entrenador ACB que empieza en p (0x02, u16, 2 nombres y sus textos), o None."""
    if p < 0 or p + 3 > len(d) or d[p] != 2:
        return None
    i = p + 3
    for _ in range(2 + len(TEXTOS_ENTRENADOR)):
        if i + 2 > len(d):
            return None
        i += 2 + struct.unpack_from("<H", d, i)[0]
    return i if i <= len(d) else None


def _entrenadores_acb(d: bytes, desde: int, hasta: int) -> list[Entrenador]:
    """Los entrenadores que acaban justo en `hasta` (el primer jugador), encadenados hacia atrás."""
    starts, fin = [], hasta
    minimo = 3 + 2 * (2 + len(TEXTOS_ENTRENADOR))
    while len(starts) < 3:
        p = next((p for p in range(fin - minimo, desde - 1, -1) if d[p] == 2 and _fin_entrenador(d, p) == fin),
                 None)
        if p is None:
            break
        starts.append(p)
        fin = p
    out = []
    for p in reversed(starts):
        t = _L(d, p + 3)
        c = {}
        num = struct.unpack_from("<H", d, p + 1)[0]
        c["corto"], corto = t.st()
        c["largo"], largo = t.st()
        textos = []
        for i in range(len(TEXTOS_ENTRENADOR)):
            c[f"texto{i}"], x = t.st()
            textos.append(x)
        out.append(Entrenador(numero=num, corto=corto, largo=largo, textos=textos, off=p, campos=c))
    return out


def lee_dbc(nombre: str, d: bytes) -> Equipo:
    if not d.startswith(b"Copyright (c)1997 Dinamic Multimedia") or len(d) < CABECERA + 8:
        raise ErrorPCB65(f"{nombre}: no es un equipo de PC Basket 6")
    t, c = _L(d, CABECERA), {}
    c["corto"], corto = t.st()
    c["pabellon"], pabellon = t.st()
    c["pais"] = t.p
    pais = t.u8()
    c["aforo"] = t.p
    aforo = t.u16()
    t.p += 2
    c["largo"], largo = t.st()
    t.st()                                    # apodo
    t.st()                                    # razón social
    c["direccion"], direccion = t.st()
    c["fundacion"] = t.p
    fundacion = t.u16()
    fin_fijo = t.p
    # ¿ficha ACB? lo decide el recorrido de los jugadores, que solo cuadra con su formato
    pres = presu = patro = equip = entrenador = None
    completo = False
    try:
        t2 = _L(d, t.p + 4)
        cp, pres_ = t2.st()
        cpr = t2.p
        presu_ = t2.u32()
        t2.u32()
        cpa, patro_ = t2.st()
        ceq, equip_ = t2.st()
        r = _primer_jugador(d, t2.p, True)
    except (EOFError, struct.error):
        r = None
    if r is not None and r[1]:
        completo = True
        c.update(presidente=cp, presupuesto=cpr, patrocinador=cpa, equipador=ceq)
        pres, presu, patro, equip = pres_, presu_, patro_, equip_
        _p0, jug = r
        ents = _entrenadores_acb(d, t2.p, _p0)
    else:
        t3 = _L(d, fin_fijo + 60)
        if t3.u8() == 2:
            num = t3.u16()
            c["entrenador"], entrenador = t3.st()
            ents = [Entrenador(numero=num, corto=entrenador, largo=None, textos=[], off=fin_fijo + 60,
                               campos={"corto": c["entrenador"]})]
            r = _primer_jugador(d, t3.p, False)
        else:
            r = None
        if r is None:
            raise ErrorPCB65(f"{nombre}: no se entiende la plantilla")
        _p0, jug = r
    try:
        numero = int(nombre[4:8])
    except ValueError:
        numero = 0
    return Equipo(fichero=nombre, numero=numero, completo=completo, corto=corto, pabellon=pabellon, pais=pais,
                  aforo=aforo, largo=largo, direccion=direccion, fundacion=fundacion, presidente=pres,
                  presupuesto=presu, patrocinador=patro, equipador=equip, entrenador=entrenador, jugadores=jug,
                  campos=c, entrenadores=ents)


# ------------------------------------------------------------------ edición de un DBC
_CAD_EQUIPO = ("corto", "pabellon", "largo", "direccion", "presidente", "patrocinador", "equipador", "entrenador")
_CAD_JUGADOR = ("corto", "largo")


def _empalma(d: bytes, pos: int, nuevo: bytes) -> bytes:
    n = struct.unpack_from("<H", d, pos)[0]
    return d[:pos] + nuevo + d[pos + 2 + n:]


def edita_equipo(nombre: str, d: bytes, **cambios) -> bytes:
    """Devuelve el DBC con esos campos del equipo cambiados (los que no cambian quedan igual)."""
    e = lee_dbc(nombre, d)
    b = bytes(d)
    # primero los numéricos (no mueven nada), luego las cadenas de atrás adelante
    for k, v in cambios.items():
        if k in _CAD_EQUIPO:
            continue
        if k not in e.campos:
            raise ErrorPCB65(f"{nombre}: el campo «{k}» no existe en este equipo")
        v = int(v)
        if k == "pais":
            _rango(k, v, 1, 255)
            b = b[:e.campos[k]] + bytes([v]) + b[e.campos[k] + 1:]
        elif k in ("aforo", "fundacion"):
            _rango(k, v, 0, 65535)
            b = b[:e.campos[k]] + struct.pack("<H", v) + b[e.campos[k] + 2:]
        elif k == "presupuesto":
            _rango(k, v, 0, 0xFFFFFFFF)
            b = b[:e.campos[k]] + struct.pack("<I", v) + b[e.campos[k] + 4:]
        else:
            raise ErrorPCB65(f"campo desconocido: {k}")
    for k in cambios:
        if k in _CAD_EQUIPO and k not in e.campos:
            raise ErrorPCB65(f"{nombre}: el campo «{k}» no existe en este equipo")
    cads = [(e.campos[k], k, v) for k, v in cambios.items() if k in _CAD_EQUIPO]
    for pos, k, v in sorted(cads, reverse=True):
        tope = TOPES["corto" if k == "corto" else "nombre_equipo" if k in ("largo", "entrenador") else k]
        b = _empalma(b, pos, _bytes_cad(str(v), k, tope))
    lee_dbc(nombre, b)                        # que siga siendo un equipo entero
    return b


def edita_entrenador(nombre: str, d: bytes, indice: int, **cambios) -> bytes:
    """Devuelve el DBC con el entrenador nº `indice` (0 = el primero) cambiado: `corto`, `largo` y `texto0`…`texto4`
    (ver TEXTOS_ENTRENADOR). En los equipos sin ficha ACB solo hay `corto` (el nombre)."""
    e = lee_dbc(nombre, d)
    if not 0 <= indice < len(e.entrenadores):
        raise ErrorPCB65(f"{nombre}: no hay entrenador {indice + 1}")
    en = e.entrenadores[indice]
    cads = []
    for k, v in cambios.items():
        if k not in en.campos:
            raise ErrorPCB65(f"{nombre}: el entrenador no tiene «{k}»")
        if k.startswith("texto"):
            etiqueta, tope = TEXTOS_ENTRENADOR[int(k[5:])], TOPE_TEXTO
        else:
            etiqueta, tope = ("nombre corto" if k == "corto" else "nombre completo"), TOPES["nombre_equipo"]
        cads.append((en.campos[k], _bytes_cad(str(v), etiqueta, tope)))
    b = bytes(d)
    for pos, nuevo in sorted(cads, reverse=True):
        b = _empalma(b, pos, nuevo)
    e2 = lee_dbc(nombre, b)                   # que siga siendo un equipo entero, con los mismos entrenadores
    if len(e2.entrenadores) != len(e.entrenadores):
        raise ErrorPCB65(f"{nombre}: el cambio del entrenador no cuadra")
    return b


def _rango(campo: str, v: int, lo: int, hi: int) -> None:
    if not lo <= v <= hi:
        raise ErrorPCB65(f"{campo}: {v} fuera de rango ({lo}-{hi})")


def edita_jugador(nombre: str, d: bytes, indice: int, **cambios) -> bytes:
    """Devuelve el DBC con esos campos del jugador nº `indice` (0 = el primero) cambiados."""
    e = lee_dbc(nombre, d)
    if not 0 <= indice < len(e.jugadores):
        raise ErrorPCB65(f"{nombre}: no hay jugador {indice}")
    j = e.jugadores[indice]
    c = j.campos
    b = bytearray(d)
    for k, v in cambios.items():
        if k in _CAD_JUGADOR:
            continue
        if k == "medias":
            v = [int(x) for x in v]
            if len(v) != 11 or not all(0 <= x <= 99 for x in v):
                raise ErrorPCB65("medias: 11 valores de 0 a 99")
            b[c["medias"]:c["medias"] + 11] = bytes(v)
            continue
        v = int(v)
        if k == "dorsal":
            _rango(k, v, 0, 99)
            b[c["dorsal"]] = v
        elif k == "demarcacion":
            _rango(k, v, 1, 5)
            b[c["demarcacion"]] = v
            b[c["bis"]] = v - 1
        elif k == "pais":
            _rango(k, v, 1, 255)
            b[c["pais"]] = v
        elif k == "piel":
            _rango(k, v, 0, 255)
            b[c["pais"] + 1] = v
        elif k == "dia":
            _rango(k, v, 0, 255)
            b[c["dia"]] = v
        elif k == "mes":
            _rango(k, v, 0, 255)
            b[c["dia"] + 1] = v
        elif k == "anyo":
            _rango(k, v, 1900, 2100)
            struct.pack_into("<H", b, c["dia"] + 2, v)
        elif k == "altura":
            _rango(k, v, 150, 255)
            b[c["dia"] + 4] = v
        elif k == "peso":
            _rango(k, v, 40, 255)
            b[c["dia"] + 5] = v
        else:
            raise ErrorPCB65(f"campo desconocido: {k}")
    out = bytes(b)
    for k in ("largo", "corto"):              # de atrás adelante: el largo va después del corto
        if k in cambios:
            out = _empalma(out, c[k], _bytes_cad(str(cambios[k]), f"nombre {k}", TOPES[k]))
    lee_dbc(nombre, out)
    return out


# ------------------------------------------------------------------ el PKF
@dataclass
class Base:
    pkf: bytes
    miembros: dict[str, tuple[int, int, int]]       # nombre -> (posición de la entrada, offset, tamaño)
    dbc: dict[str, bytes]                           # nombre -> DBC actual
    cambiados: set[str] = field(default_factory=set)

    def equipos(self) -> list[Equipo]:
        return [lee_dbc(n, self.dbc[n]) for n in self.dbc]

    def equipo(self, nombre: str) -> Equipo:
        return lee_dbc(nombre, self.dbc[nombre])

    def pon(self, nombre: str, dbc: bytes) -> None:
        lee_dbc(nombre, dbc)
        if nombre not in self.dbc:
            raise ErrorPCB65(f"{nombre}: no está en {FICHERO}")
        self.dbc[nombre] = dbc
        self.cambiados.add(nombre)

    def escribe(self) -> bytes:
        """El PKF con los DBC cambiados: en su sitio si caben, al final si no. Sin cambios, idéntico."""
        d = bytearray(self.pkf)
        for n in sorted(self.cambiados):
            pos, off, tam = self.miembros[n]
            nuevo = self.dbc[n]
            if nuevo == self.pkf[off:off + tam]:
                continue
            if len(nuevo) <= tam:
                d[off:off + len(nuevo)] = nuevo
                destino = off
            else:
                destino = len(d)
                d += nuevo
            struct.pack_into("<II", d, pos + 26, destino, len(nuevo))
        return bytes(d)


def lee_pkf(pkf: bytes) -> Base:
    miembros, dbc = {}, {}
    for pos, tag in imagenes_pkf._index_walk(pkf):
        if tag != 0x02:
            continue
        nombre = imagenes_pkf._entry_name(pkf, pos).upper()
        off, tam = struct.unpack_from("<II", pkf, pos + 26)
        if not nombre.startswith("EQBA") or not nombre.endswith(".DBC") or off + tam > len(pkf):
            continue
        miembros[nombre] = (pos, off, tam)
        dbc[nombre] = pkf[off:off + tam]
    if not dbc:
        raise ErrorPCB65(f"{FICHERO}: no tiene equipos")
    return Base(pkf=pkf, miembros=miembros, dbc=dict(sorted(dbc.items())))


# ------------------------------------------------------------------ países (DBDAT/PAISES.22)
def lee_paises(d: bytes) -> dict[int, str]:
    """{código: nombre} de PAISES.22: «DMLT», u32, u32 n, y pares (nombre, u32 código) tras una cadena «9999»."""
    if not d.startswith(b"DMLT"):
        raise ErrorPCB65("PAISES.22 no es una lista de países")
    t = _L(d, 12)
    t.st()
    out: dict[int, str] = {}
    try:
        while t.p < len(d):
            _p, nom = t.st()
            cod = t.u32()
            if cod not in out or len(nom) > len(out[cod]):   # «ESTADOS UNIDOS» mejor que «USA»
                out.setdefault(cod, nom)
    except (EOFError, struct.error):
        pass
    return out
