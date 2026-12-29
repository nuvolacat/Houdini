"""PC Selección Española de Fútbol Eurocopa '96 (Dinamic, 1996) — `DBDAT/EQ95NNNN.DBC` y `.SEG`.

Un fichero por selección (`EQ958900.DBC` … `EQ958915.DBC`, las 16 de la Euro 96: 8900 = España)
y uno especial, `EQ959999.DBC`: la BOLSA de los 447 jugadores de la liga española 95/96 entre los
que se elige la convocatoria de España en el modo Eurocopa del manager. Cada selección tiene
además su `EQ9589NN.SEG`: el seguimiento real del torneo (un bloque por jugador, un registro por
partido). Familia de PCF 4.0 (`pcf4.py`), pero con layout propio.

Layout completo, y cómo se ha verificado cada campo (datos + lectores de MANAGER.DAT y
DBASE.DAT). Resumen:

Texto: `u8 largo` + bytes `XOR 0x61` en latin-1 directo (sin la tabla de acentos de la 4.0). Los
textos largos van en líneas: `u8 n` + (n+1) cadenas; se guardan como lista para reescribirlos
exactos.

SELECCIÓN
    firma «Copyright (c)1996 Dinamic Multimedia» + 0x00 · u8 tipo (0x2A España, 0x2D resto)
    u16 versión = 402 (el juego la exige) · u16 idioma = 0 (el juego lo exige)
    st nombre · st nombre_largo · st capital · u16 población (millones) · u32 superficie (km²)
    st federación · st presidente · st dirección · u16 año de fundación
    st desconocido («-») · u32 desconocido (0) · u32 clubes · u32 jugadores · u32 entrenadores
    u32 árbitros
    42 × (st participó, st fase previa, st resultado): 15 Mundiales, 9 Eurocopas, 18 JJ.OO.
    st nombre en mayúsculas · 176 B táctica (11 × 8 u16, rejilla 16×9 como la 4.0)
    registros, cada uno tras un u16 de etiqueta: 0x0200 entrenador · 0x0100 jugador · 0x0000 fin
      ENTRENADOR u16 id · st nombre · st nombre largo · líneas biografía
      JUGADOR    u16 id · u8 dorsal · st nombre · st nombre largo · u8 alineación
                 6 × u8 demarcaciones (1-18; 0 vacía) · u8 piel · u8 pelo · u8 puesto
                 st lugar de nacimiento · u8 día · u8 mes · u8 año-1900 · st procedencia (club)
                 st internacional (veces, texto) · u8 altura (cm) · u8 peso (kg)
                 líneas comentario · 4 × u8 medias (VE RE AG CA) · 4 × u8 habilidades (0/1)

BOLSA (EQ959999)
    firma + 0x00 · u8 0x2A · u16 40 · u16 0 (el juego se salta estos 42 B sin mirarlos)
    registros tras u16 0x0100 (fin 0x0000):
      st nombre · st nombre largo · u16 id · u16 club (CLUBES_BOLSA) · u8 puesto · u8 piel
      · u8 pelo · 6 × u8 demarcaciones · 4 medias · 4 habilidades

SEGUIMIENTO (.SEG)
    por jugador, en el orden del DBC: n × 6 B (convocado, minutos, goles, titular, amarillas,
    rojas) + 0xFF. Un bloque vacío (solo 0xFF) = no jugó el torneo (Frank de Boer, lesionado).

El `id` de jugador es global: el de un convocado de España es el mismo que tiene en la bolsa
(Zubizarreta 127, Hierro 10, Kiko 245…) y da nombre a su foto (`BIGFOTO/J95NNNNN.DFG`).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

FIRMA = b"Copyright (c)1996 Dinamic Multimedia\x00"
VERSION = 402                         # «Version del fichero de datos incorrecta» si no
IDIOMA = 0                            # «Idioma del fichero de datos incorrecta» si no
VERSION_BOLSA = 40
TIPO_ESPANA = 0x2A
TIPO_RIVAL = 0x2D
CODIGO_ESPANA = 8900
CODIGO_BOLSA = 9999

ETQ_FIN, ETQ_JUGADOR, ETQ_ENTRENADOR = 0x0000, 0x0100, 0x0200

MEDIAS = ("velocidad", "resistencia", "agresividad", "calidad")
HABILIDADES = ("tecnica", "remate", "pase", "tiro")
PUESTOS = ("Portero", "Defensa", "Medio", "Delantero")
PIEL = {0: "Blanca", 1: "Negra", 2: "Mulata"}
PELO = {0: "Rubio", 1: "Calvo", 2: "Negro", 3: "Canoso", 4: "Pelirrojo", 5: "Castaño"}
DEMARCACIONES = {
    1: "Portero", 2: "Lateral derecho", 3: "Lateral izquierdo", 4: "Líbero",
    5: "Central izquierdo", 6: "Central derecho", 7: "Centrocampista banda derecha",
    8: "Interior derecho", 9: "Delantero centro", 10: "Medio centro organizador",
    11: "Centrocampista banda izquierda", 12: "Extremo derecho",
    13: "Media punta por el centro", 14: "Extremo izquierdo",
    15: "Medio centro defensivo", 16: "Media punta por la derecha",
    17: "Media punta por la izquierda", 18: "Interior izquierdo",
}
# tabla de clubes de MANAGER.DAT (0x45C234: u16 código, u16 0, puntero al nombre; fin = 9999).
# Son los tid de PCF 4.0 (EQ95NNNN). Un código que no esté sale como «-».
CLUBES_BOLSA = {
    1: "Barcelona", 2: "Deportivo", 3: "Real Zaragoza", 4: "Real Madrid",
    5: "Athletic de Bilbao", 6: "Sevilla", 7: "Valencia", 8: "Racing de Santander",
    9: "Real Oviedo", 10: "Tenerife", 11: "Real Sociedad", 12: "Atlético de Madrid",
    13: "Albacete", 14: "Sporting de Gijón", 15: "Celta de Vigo", 17: "Real Valladolid",
    18: "Español", 19: "Betis", 20: "Compostela", 21: "Rayo Vallecano", 29: "Mérida",
    38: "Salamanca",
}
N_MUNDIALES, N_EUROCOPAS, N_OLIMPIADAS = 15, 9, 18
ANYOS_MUNDIAL = (1930, 1934, 1938, 1950, 1954, 1958, 1962, 1966, 1970, 1974, 1978, 1982,
                 1986, 1990, 1994)
ANYOS_EUROCOPA = (1960, 1964, 1968, 1972, 1976, 1980, 1984, 1988, 1992)
ANYOS_OLIMPIADA = (1908, 1912, 1920, 1924, 1928, 1936, 1948, 1952, 1956, 1960, 1964, 1968,
                   1972, 1976, 1980, 1984, 1988, 1992)
LARGO_TACTICA = 176

# Límites del juego:
MAX_JUGADORES = 22        # la pantalla de convocatoria del manager tiene 22 huecos (0x16) y
                          # vuelca la elección sobre los 22 jugadores que ya trae EQ958900
TITULARES = 11            # alineación 1-11 = once inicial
ULTIMO_BANQUILLO = 16     # alineación 12-16 = banquillo (el manager compara con 0x0C y 0x11)
MAX_PARTIDOS_SEG = 8      # DBASE guarda los registros del .SEG en un hueco de 48 B (8 × 6)


# ------------------------------------------------------------------ códec
def _dec(b: bytes) -> str:
    return bytes(c ^ 0x61 for c in b).decode("latin-1")


def _enc(s: str) -> bytes:
    return bytes(c ^ 0x61 for c in s.encode("latin-1"))


class _R:
    def __init__(self, d: bytes, p: int = 0):
        self.d, self.p = d, p

    def raw(self, n: int) -> bytes:
        if self.p + n > len(self.d):
            raise ValueError(f"fin de fichero inesperado en 0x{self.p:X}")
        v = bytes(self.d[self.p:self.p + n])
        self.p += n
        return v

    def u8(self) -> int:
        return self.raw(1)[0]

    def u16(self) -> int:
        return struct.unpack("<H", self.raw(2))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.raw(4))[0]

    def st(self) -> str:
        return _dec(self.raw(self.u8()))

    def lineas(self) -> list:
        n = self.u8()
        return [self.st() for _ in range(n + 1)]


class _W:
    def __init__(self):
        self.b = bytearray()

    def u8(self, v): self.b.append(int(v) & 0xFF)
    def u16(self, v): self.b += struct.pack("<H", int(v) & 0xFFFF)
    def u32(self, v): self.b += struct.pack("<I", int(v) & 0xFFFFFFFF)

    def raw(self, v, n: int | None = None):
        v = bytes(int(x) & 0xFF for x in v) if not isinstance(v, (bytes, bytearray)) else bytes(v)
        if n is not None:
            v = (v + b"\x00" * n)[:n]
        self.b += v

    def st(self, s: str):
        e = _enc(s)
        if len(e) > 255:
            raise ValueError(f"texto de más de 255 caracteres: {s[:30]!r}…")
        self.u8(len(e))
        self.b += e

    def lineas(self, ls: list):
        ls = list(ls) or [""]
        if len(ls) > 256:
            raise ValueError("texto de más de 256 líneas")
        self.u8(len(ls) - 1)
        for s in ls:
            self.st(s)


def trocear(texto: str, ancho: int = 72) -> list:
    """Texto libre → líneas como las de Dinamic (corte en espacio, ≤ `ancho` caracteres; el
    espacio del corte se queda al final de la línea, así `"".join(lineas) == texto`). El «\\» de
    los originales es el salto de párrafo: se respeta tal cual."""
    out, linea = [], ""
    for pal in texto.split(" "):
        cand = pal if not linea else linea + " " + pal
        if len(cand) > ancho and linea:
            out.append(linea + " ")
            linea = pal
        else:
            linea = cand
    out.append(linea)
    return out


# ------------------------------------------------------------------ modelos
@dataclass
class Partido:
    """Registro del .SEG: un partido del torneo real para un jugador."""
    convocado: int = 0
    minutos: int = 0
    goles: int = 0
    titular: int = 0
    amarillas: int = 0
    rojas: int = 0

    def a_bytes(self) -> bytes:
        return bytes(v & 0xFF for v in (self.convocado, self.minutos, self.goles, self.titular,
                                         self.amarillas, self.rojas))


@dataclass
class Jugador:
    id: int = 0                       # id global (= foto J95NNNNN.DFG y registro de la bolsa)
    dorsal: int = 0                   # el número que enseña el juego (u8, sin límite propio)
    nombre: str = ""                  # corto («Hierro»)
    nombre_largo: str = ""            # («Fernando Ruiz HIERRO»)
    alineacion: int = 0               # 1-11 titular · 12-16 banquillo · 17-22 fuera; única
    demarcaciones: list = field(default_factory=lambda: [0] * 6)
    piel: int = 0
    pelo: int = 2
    puesto: int = 0                   # 0 POR · 1 DEF · 2 MED · 3 DEL
    lugar_nacimiento: str = "-"
    dia: int = 1
    mes: int = 1
    anyo: int = 1970                  # en el fichero, año-1900 en un byte
    club: str = "-"                   # «Procedencia» en DBASE
    internacionalidades: str = "0"    # «Internacional» en DBASE (texto)
    altura: int = 180                 # cm
    peso: int = 75                    # kg
    comentario: list = field(default_factory=lambda: [""])   # líneas
    medias: list = field(default_factory=lambda: [50, 50, 50, 50])        # VE RE AG CA
    habilidades: list = field(default_factory=lambda: [0, 0, 0, 0])       # Téc Rem Pas Tiro
    partidos: list | None = None      # bloque del .SEG (lista de Partido) si se cargó

    @property
    def media(self) -> float:
        """Como la pantalla de la bolsa del manager: (VE+RE+AG+CA)/4."""
        return sum(self.medias) / 4

    @property
    def texto_comentario(self) -> str:
        return "".join(self.comentario)


@dataclass
class Entrenador:
    id: int = 0
    nombre: str = ""
    nombre_largo: str = ""
    biografia: list = field(default_factory=lambda: [""])

    @property
    def texto_biografia(self) -> str:
        return "".join(self.biografia)


@dataclass
class Participacion:
    participo: str = "NO "            # «SI» / «NO »
    fase: str = " "                   # « VI/1º» (grupo/puesto en la previa), « Anfitrión», « -»
    resultado: str = " "              # « 1/4 Final», « Campeón»…


@dataclass
class Seleccion:
    tipo: int = TIPO_RIVAL
    version: int = VERSION
    idioma: int = IDIOMA
    nombre: str = ""
    nombre_largo: str = ""
    capital: str = ""
    poblacion: int = 0                # millones
    superficie: int = 0               # km²
    federacion: str = ""
    presidente: str = ""
    direccion: str = ""
    fundacion: int = 0
    desconocido_texto: str = "-"      # leído y no usado por MANAGER ni DBASE; «-» en las 16
    desconocido_num: int = 0          # ídem; 0 en las 16
    clubes: int = 0
    federados: int = 0
    entrenadores_federados: int = 0
    arbitros: int = 0
    mundiales: list = field(default_factory=lambda: [Participacion() for _ in range(N_MUNDIALES)])
    eurocopas: list = field(default_factory=lambda: [Participacion() for _ in range(N_EUROCOPAS)])
    olimpiadas: list = field(default_factory=lambda: [Participacion() for _ in range(N_OLIMPIADAS)])
    nombre_mayusculas: str = ""
    tactica: bytes = b"\x00" * LARGO_TACTICA
    entrenadores: list = field(default_factory=list)   # 1 en las 16 (el juego se queda el último)
    jugadores: list = field(default_factory=list)      # orden del fichero = orden del .SEG
    cola: bytes = b""                                  # bytes tras la etiqueta de fin (ninguno)
    es_bolsa = False

    @property
    def entrenador(self) -> Entrenador | None:
        return self.entrenadores[-1] if self.entrenadores else None

    def por_alineacion(self) -> list:
        return sorted(self.jugadores, key=lambda p: p.alineacion)


@dataclass
class JugadorBolsa:
    id: int = 0
    club: int = 0                     # CLUBES_BOLSA
    nombre: str = ""
    nombre_largo: str = ""
    puesto: int = 0
    piel: int = 0
    pelo: int = 2
    demarcaciones: list = field(default_factory=lambda: [0] * 6)
    medias: list = field(default_factory=lambda: [50, 50, 50, 50])
    habilidades: list = field(default_factory=lambda: [0, 0, 0, 0])

    @property
    def media(self) -> float:
        return sum(self.medias) / 4

    @property
    def nombre_club(self) -> str:
        return CLUBES_BOLSA.get(self.club, "-")


@dataclass
class Bolsa:
    tipo: int = TIPO_ESPANA
    version: int = VERSION_BOLSA
    idioma: int = 0
    jugadores: list = field(default_factory=list)
    cola: bytes = b""
    es_bolsa = True


# ------------------------------------------------------------------ selección
def _parse_jugador(r: _R) -> Jugador:
    p = Jugador(id=r.u16(), dorsal=r.u8())
    p.nombre, p.nombre_largo = r.st(), r.st()
    p.alineacion = r.u8()
    p.demarcaciones = list(r.raw(6))
    p.piel, p.pelo, p.puesto = r.u8(), r.u8(), r.u8()
    p.lugar_nacimiento = r.st()
    p.dia, p.mes, p.anyo = r.u8(), r.u8(), r.u8() + 1900
    p.club, p.internacionalidades = r.st(), r.st()
    p.altura, p.peso = r.u8(), r.u8()
    p.comentario = r.lineas()
    p.medias = list(r.raw(4))
    p.habilidades = list(r.raw(4))
    return p


def _ser_jugador(w: _W, p: Jugador):
    w.u16(ETQ_JUGADOR)
    w.u16(p.id); w.u8(p.dorsal)
    w.st(p.nombre); w.st(p.nombre_largo)
    w.u8(p.alineacion)
    w.raw(p.demarcaciones, 6)
    w.u8(p.piel); w.u8(p.pelo); w.u8(p.puesto)
    w.st(p.lugar_nacimiento)
    if not 1900 <= p.anyo <= 2155:
        raise ValueError(f"{p.nombre}: año de nacimiento fuera de rango ({p.anyo})")
    w.u8(p.dia); w.u8(p.mes); w.u8(p.anyo - 1900)
    w.st(p.club); w.st(p.internacionalidades)
    w.u8(p.altura); w.u8(p.peso)
    w.lineas(p.comentario)
    w.raw(p.medias, 4)
    w.raw(p.habilidades, 4)


def _parse_entrenador(r: _R) -> Entrenador:
    c = Entrenador(id=r.u16())
    c.nombre, c.nombre_largo = r.st(), r.st()
    c.biografia = r.lineas()
    return c


def _ser_entrenador(w: _W, c: Entrenador):
    w.u16(ETQ_ENTRENADOR)
    w.u16(c.id)
    w.st(c.nombre); w.st(c.nombre_largo)
    w.lineas(c.biografia)


def _parse_seleccion(d: bytes) -> Seleccion:
    r = _R(d, len(FIRMA))
    t = Seleccion(tipo=r.u8(), version=r.u16(), idioma=r.u16())
    if t.version != VERSION or t.idioma != IDIOMA:
        raise ValueError(f"versión/idioma {t.version}/{t.idioma}: el juego exige 402/0")
    t.nombre, t.nombre_largo, t.capital = r.st(), r.st(), r.st()
    t.poblacion, t.superficie = r.u16(), r.u32()
    t.federacion, t.presidente, t.direccion = r.st(), r.st(), r.st()
    t.fundacion = r.u16()
    t.desconocido_texto = r.st()
    t.desconocido_num = r.u32()
    t.clubes, t.federados, t.entrenadores_federados, t.arbitros = (r.u32() for _ in range(4))
    hist = [Participacion(r.st(), r.st(), r.st())
            for _ in range(N_MUNDIALES + N_EUROCOPAS + N_OLIMPIADAS)]
    t.mundiales = hist[:N_MUNDIALES]
    t.eurocopas = hist[N_MUNDIALES:N_MUNDIALES + N_EUROCOPAS]
    t.olimpiadas = hist[N_MUNDIALES + N_EUROCOPAS:]
    t.nombre_mayusculas = r.st()
    t.tactica = r.raw(LARGO_TACTICA)
    etq = r.u16()
    while etq == ETQ_ENTRENADOR:
        t.entrenadores.append(_parse_entrenador(r))
        etq = r.u16()
    while etq == ETQ_JUGADOR:
        t.jugadores.append(_parse_jugador(r))
        etq = r.u16()
    if etq != ETQ_FIN:
        raise ValueError(f"etiqueta de registro desconocida 0x{etq:04X} en 0x{r.p - 2:X}")
    t.cola = bytes(d[r.p:])
    return t


def _ser_seleccion(t: Seleccion) -> bytes:
    if not t.jugadores:
        raise ValueError("una selección necesita al menos un jugador (el juego lee siempre uno)")
    w = _W()
    w.raw(FIRMA)
    w.u8(t.tipo); w.u16(t.version); w.u16(t.idioma)
    w.st(t.nombre); w.st(t.nombre_largo); w.st(t.capital)
    w.u16(t.poblacion); w.u32(t.superficie)
    w.st(t.federacion); w.st(t.presidente); w.st(t.direccion)
    w.u16(t.fundacion)
    w.st(t.desconocido_texto)
    w.u32(t.desconocido_num)
    for v in (t.clubes, t.federados, t.entrenadores_federados, t.arbitros):
        w.u32(v)
    for lista, n in ((t.mundiales, N_MUNDIALES), (t.eurocopas, N_EUROCOPAS),
                     (t.olimpiadas, N_OLIMPIADAS)):
        if len(lista) != n:
            raise ValueError(f"el historial debe tener {n} entradas y tiene {len(lista)}")
        for h in lista:
            w.st(h.participo); w.st(h.fase); w.st(h.resultado)
    w.st(t.nombre_mayusculas)
    if len(t.tactica) != LARGO_TACTICA:
        raise ValueError("la táctica debe tener 176 bytes")
    w.raw(t.tactica)
    for c in t.entrenadores:
        _ser_entrenador(w, c)
    for p in t.jugadores:
        _ser_jugador(w, p)
    w.u16(ETQ_FIN)
    w.raw(t.cola)
    return bytes(w.b)


# ------------------------------------------------------------------ bolsa
def _parse_bolsa(d: bytes) -> Bolsa:
    r = _R(d, len(FIRMA))
    b = Bolsa(tipo=r.u8(), version=r.u16(), idioma=r.u16())
    etq = r.u16()
    while etq == ETQ_JUGADOR:
        p = JugadorBolsa()
        p.nombre, p.nombre_largo = r.st(), r.st()
        p.id, p.club = r.u16(), r.u16()
        p.puesto, p.piel, p.pelo = r.u8(), r.u8(), r.u8()
        p.demarcaciones = list(r.raw(6))
        p.medias = list(r.raw(4))
        p.habilidades = list(r.raw(4))
        b.jugadores.append(p)
        etq = r.u16()
    if etq != ETQ_FIN:
        raise ValueError(f"etiqueta desconocida 0x{etq:04X} en la bolsa (0x{r.p - 2:X})")
    b.cola = bytes(d[r.p:])
    return b


def _ser_bolsa(b: Bolsa) -> bytes:
    w = _W()
    w.raw(FIRMA)
    w.u8(b.tipo); w.u16(b.version); w.u16(b.idioma)
    for p in b.jugadores:
        w.u16(ETQ_JUGADOR)
        w.st(p.nombre); w.st(p.nombre_largo)
        w.u16(p.id); w.u16(p.club)
        w.u8(p.puesto); w.u8(p.piel); w.u8(p.pelo)
        w.raw(p.demarcaciones, 6)
        w.raw(p.medias, 4)
        w.raw(p.habilidades, 4)
    w.u16(ETQ_FIN)
    w.raw(b.cola)
    return bytes(w.b)


# ------------------------------------------------------------------ seguimiento (.SEG)
def parse_seg(d: bytes) -> list:
    """`.SEG` → lista (una por jugador, orden del DBC) de listas de `Partido`."""
    bloques, actual, o = [], [], 0
    while o < len(d):
        if d[o] == 0xFF:
            bloques.append(actual)
            actual, o = [], o + 1
            continue
        if o + 6 > len(d):
            raise ValueError("registro de .SEG cortado")
        actual.append(Partido(*d[o:o + 6]))
        o += 6
    if actual:
        raise ValueError(".SEG sin 0xFF final")
    return bloques


def serialize_seg(bloques: list) -> bytes:
    out = bytearray()
    for b in bloques:
        if len(b) > MAX_PARTIDOS_SEG:
            raise ValueError(f"más de {MAX_PARTIDOS_SEG} partidos en un bloque del .SEG")
        for p in b:
            out += p.a_bytes()
        out.append(0xFF)
    return bytes(out)


# ------------------------------------------------------------------ API
def es_bolsa(d: bytes) -> bool:
    """La bolsa no lleva cadenas de cabecera: tras los 42 B va directo la etiqueta 0x0100."""
    return len(d) > 0x2B and d[0x2A] == 0 and d[0x2B] == 0x01


def parse(d: bytes, seg: bytes | None = None):
    """DBC de Eurocopa '96 → `Seleccion` (EQ958900-15) o `Bolsa` (EQ959999). Si se pasa el
    `.SEG` de la selección, cada jugador recibe su bloque en `partidos`."""
    if not d.startswith(FIRMA):
        raise ValueError("no es un DBC de PC Selección Eurocopa '96 (falta la firma de 1996)")
    if es_bolsa(d):
        return _parse_bolsa(d)
    t = _parse_seleccion(d)
    if seg is not None:
        bloques = parse_seg(seg)
        if len(bloques) != len(t.jugadores):
            raise ValueError(f".SEG con {len(bloques)} bloques para {len(t.jugadores)} jugadores")
        for p, b in zip(t.jugadores, bloques):
            p.partidos = b
    return t


def serialize(obj) -> bytes:
    return _ser_bolsa(obj) if isinstance(obj, Bolsa) else _ser_seleccion(obj)


def serialize_seg_de(t: Seleccion) -> bytes:
    """`.SEG` coherente con la lista de jugadores actual (tras reordenar, quitar o añadir):
    un bloque por jugador en el mismo orden; los que no tienen `partidos` van vacíos (= no
    jugaron el torneo)."""
    return serialize_seg([p.partidos or [] for p in t.jugadores])


# ------------------------------------------------------------------ edición
def dorsales_libres(t: Seleccion, hasta: int = MAX_JUGADORES) -> list:
    usados = {p.dorsal for p in t.jugadores}
    return [n for n in range(1, hasta + 1) if n not in usados]


def renumerar_alineacion(t: Seleccion, orden: list | None = None):
    """Deja `alineacion` = 1..N (sin huecos ni repetidos). Por defecto conserva el orden actual
    de alineación; con `orden` (lista de jugadores) usa ese."""
    lista = orden if orden is not None else t.por_alineacion()
    for i, p in enumerate(lista, 1):
        p.alineacion = i


def quitar_jugador(t: Seleccion, p: Jugador):
    """Quita al jugador y cierra el hueco de alineación (el juego busca por 1..N)."""
    t.jugadores.remove(p)
    renumerar_alineacion(t)


def nuevo_jugador(t: Seleccion, nombre: str, nombre_largo: str = "", puesto: int = 2,
                  dorsal: int | None = None, id: int | None = None, **campos) -> Jugador:
    """Jugador nuevo con valores por defecto sensatos, al final de la lista y de la alineación.
    Dorsal: el primero libre de 1-22 si no se da. Id: el indicado (p. ej. el de la bolsa, que es
    también el de la foto) o uno libre por encima de los existentes (sin foto)."""
    if dorsal is None:
        libres = dorsales_libres(t, 255)
        dorsal = libres[0] if libres else 0
    if id is None:
        id = max([p.id for p in t.jugadores] + [9000]) + 1
    campos.setdefault("demarcaciones", [{0: 1, 1: 6, 2: 10, 3: 9}.get(puesto, 10), 0, 0, 0, 0, 0])
    campos.setdefault("alineacion", max([p.alineacion for p in t.jugadores] + [0]) + 1)
    campos.setdefault("partidos", [] if any(q.partidos is not None for q in t.jugadores) else None)
    p = Jugador(id=id, dorsal=dorsal, nombre=nombre, nombre_largo=nombre_largo or nombre,
                puesto=puesto, **campos)
    t.jugadores.append(p)
    return p


def desde_bolsa(t: Seleccion, b: JugadorBolsa, dorsal: int | None = None) -> Jugador:
    """Convoca a un jugador de la bolsa como hace el manager (FUN_004182cc): copia id, nombres,
    puesto, aspecto, demarcaciones, medias y habilidades; lo biográfico va con valores neutros
    y el club con el nombre de la tabla del juego."""
    return nuevo_jugador(t, b.nombre, b.nombre_largo, puesto=b.puesto, dorsal=dorsal, id=b.id,
                         piel=b.piel, pelo=b.pelo, demarcaciones=list(b.demarcaciones),
                         medias=list(b.medias), habilidades=list(b.habilidades),
                         club=b.nombre_club)


def validar(t: Seleccion) -> list:
    """Avisos de cosas que el juego no espera (no impiden guardar)."""
    avisos = []
    n = len(t.jugadores)
    if n != MAX_JUGADORES:
        avisos.append(f"{n} jugadores: el juego trabaja con convocatorias de {MAX_JUGADORES}")
    al = sorted(p.alineacion for p in t.jugadores)
    if al != list(range(1, n + 1)):
        avisos.append("la alineación no va de 1 a N sin repetidos")
    dors = [p.dorsal for p in t.jugadores]
    if len(set(dors)) != len(dors):
        avisos.append("hay dorsales repetidos")
    if any(not 1 <= d <= 99 for d in dors):
        avisos.append("hay dorsales fuera de 1-99")
    if not t.entrenadores:
        avisos.append("sin seleccionador")
    return avisos
