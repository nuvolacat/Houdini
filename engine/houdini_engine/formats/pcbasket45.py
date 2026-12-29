"""PC Basket 4.5 (Dinamic, 1996): la base BASKET96.DBC, sus gráficos de BASKET96.DGF, los retratos del partido
(CARAS.BIN), los escudos (ESCUDOS.BIN) y los nombres del marcador (MANAGER.DAT).

El formato está descrito en el editor de PC Basket 4.5 de bodickerdev (github.com/bodickerdev/pcbasketeditor,
licencia MIT; ver THIRD_PARTY_LICENSES.md); este módulo es una implementación propia de Houdini a partir de esa
descripción, comprobada contra los ficheros del CD (lectura y escritura idénticas byte a byte).

BASKET96.DBC
- Cadenas: 1 byte de longitud + texto con XOR 0x61. Nombres en Latin-1; textos largos (biografías, historias) en
  CP437. Las dos codificaciones convierten cualquier byte, así que leer y volver a escribir no cambia nada.
- No hay índice: todo se lee seguido, así que las cadenas pueden cambiar de longitud.
- Cabecera de 0x36 bytes (texto de copyright + u16), 51 equipos (18 ACB con 12 gráficos y estadísticas, 32 de
  Europa con 9 gráficos, 1 «ESTRELLAS NBA» con 2) y 32 bytes finales (8 punteros a DGF), que se conservan.
- Jugador: tres nombres, 2 punteros a DGF (foto y cara pequeña; 1 = ninguna), biografía, dorsal, posición
  (0 base … 4 pívot), altura (cm − 100), peso, lugar y fecha de nacimiento («dd-mm-aa» o «-»), valor (millones de
  pesetas), procedencia, 21 bytes de atributos, equipo, 30 estadísticas de la temporada y su historial (cada
  temporada: u8 año, equipo, 30 × u16), terminado en 0xF0.

BASKET96.DGF: imágenes de 16 colores en 4 planos entrelazados por línea, con cabecera de 58 bytes; el DBC las
apunta por su posición, así que se cambian sin mover nada (mismo ancho y alto).

CARAS.BIN: 252 imágenes {u16 ancho, u16 alto, píxeles de 8 bits}; ESCUDOS.BIN: 54 imágenes {u16 ancho, u16 alto,
u32 tamaño, píxeles}. Las dos con la paleta del partido, que está al final de CAMPO800.BIN (PCX: 0x0C + 768 RGB).

MANAGER.DAT: los nombres del marcador, 53 de 12 caracteres seguidos desde « BARCELONA  », en el orden del DBC.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

XOR = 0x61
NOMBRES = "latin-1"
TEXTOS = "cp437"
FIN_JUGADOR = 0xF0
CABECERA = 0x36
COLA = 32
POSICIONES = ("Base", "Escolta", "Alero", "Ala-pívot", "Pívot")


@dataclass(frozen=True)
class Variante:
    """Lo que cambia entre PC Basket 4.0 y 4.5 (el formato es el mismo): el 4.0 tiene 1 byte menos de atributos por
    jugador y de palmarés por equipo, 20 equipos ACB (53 en total) y las tablas de MANAGER.DAT en otro sitio."""
    nombre: str
    atributos: int
    palmares: int
    acb: int                     # equipos ACB de fábrica (12 caras cada uno al principio de CARAS.BIN)
    n_equipos: int               # del marcador y de las equipaciones (los del DBC más 2)
    marcador_cd: tuple           # (tamaño del MANAGER.DAT del CD, posición de los nombres del marcador)
    obj2: int                    # objeto de datos de MANAGER.DAT en el fichero
    equip_tabla: int
    choques: int
    firma: tuple                 # (posición, bytes) del código que lee la tabla de equipaciones
    pieles: int


V45 = Variante("4.5", 21, 26, 18, 53, (380859, 0x5C07C), 0x38800, 0x53444, 0x552E4,
               (0x26395, bytes.fromhex("8db044ac0100")), 0x38800 + 0x1A4CC)
V40 = Variante("4.0", 20, 25, 20, 55, (374403, 0x5A9C4), 0x37000, 0x51C4C, 0x53BAC,
               (0x25B95, bytes.fromhex("8db04cac0100")), 0x37000 + 0x1A4B4)


def variante_dbc(d: bytes) -> Variante:
    return V40 if d.startswith(b"PC BASKET v4.0") else V45


def variante_manager(manager: bytes) -> Variante:
    """Por el código que lee la tabla de equipaciones; si no está ninguno, la del 4.5 (y fallará al comprobarla)."""
    for v in (V45, V40):
        o, f = v.firma
        if manager[o:o + len(f)] == f:
            return v
    return V45


# (punteros gráficos, estadísticas de equipo) por clase de equipo, en el orden en que salen en el DBC
CLASES = {"ACB": (12, True), "EUROPA": (9, False), "ALLSTAR": (2, False)}
ORDEN_CLASES = ("ACB", "EUROPA", "ALLSTAR")
FABRICA = {"equipos": 51, "jugadores": 574, "ACB": 18, "EUROPA": 32, "ALLSTAR": 1}
ESTADISTICAS = ("T2 conseguidos", "T2 intentados", "T3 conseguidos", "T3 intentados", "TL conseguidos",
                "TL intentados", "Rebotes defensivos", "Rebotes ofensivos", "Asistencias", "Tapones",
                "Balones robados", "Balones perdidos", "Minutos", "Partidos", "Faltas personales")


# ------------------------------------------------------------------ lectura y escritura seguidas
class _Lector:
    def __init__(self, d: bytes, pos: int = 0, v: "Variante | None" = None):
        self.d, self.pos, self.v = d, pos, v or V45

    def u8(self) -> int:
        if self.pos >= len(self.d):
            raise EOFError
        self.pos += 1
        return self.d[self.pos - 1]

    def u16(self) -> int:
        v = struct.unpack_from("<H", self.d, self.pos)[0]
        self.pos += 2
        return v

    def u32(self) -> int:
        v = struct.unpack_from("<I", self.d, self.pos)[0]
        self.pos += 4
        return v

    def crudo(self, n: int) -> bytes:
        v = self.d[self.pos:self.pos + n]
        if len(v) != n:
            raise EOFError
        self.pos += n
        return v

    def st(self, cod: str = NOMBRES) -> str:
        return bytes(b ^ XOR for b in self.crudo(self.u8())).decode(cod)

    def lineas(self) -> list[str]:
        return [self.st(TEXTOS) for _ in range(self.u16())]


class _Escritor:
    def __init__(self, v: "Variante | None" = None):
        self.b, self.v = bytearray(), v or V45

    def u8(self, v: int):
        self.b += struct.pack("<B", v)

    def u16(self, v: int):
        self.b += struct.pack("<H", v)

    def u32(self, v: int):
        self.b += struct.pack("<I", v)

    def st(self, s: str, cod: str = NOMBRES, campo: str = "texto"):
        e = s.encode(cod)
        if len(e) > 255:
            raise ValueError(f"{campo}: más de 255 caracteres")
        self.u8(len(e))
        self.b += bytes(c ^ XOR for c in e)

    def lineas(self, ls: list[str]):
        self.u16(len(ls))
        for s in ls:
            self.st(s, TEXTOS, "línea de texto")


# ------------------------------------------------------------------ registros
@dataclass
class Temporada:
    anyo: int                    # 95 = 1995-96
    equipo: str
    estadisticas: list[int]      # 15 de liga regular + 15 de play-off


@dataclass
class Jugador:
    nombre: str                  # «Rafael JOFRESA Prats»
    nombre_corto: str            # «Rafa JOFRESA»
    listado: str                 # «Jofresa, R.» (listas y partido)
    graficos: list[int]          # foto y cara pequeña en DGF (1 = ninguna)
    biografia: list[str]
    dorsal: int
    posicion: int                # 0 base … 4 pívot
    altura_100: int              # cm − 100
    peso: int
    lugar_nacimiento: str
    fecha_nacimiento: str        # «dd-mm-aa» o «-»
    valor: int                   # millones de pesetas
    procedencia: str
    atributos: bytearray         # 21 bytes
    equipo: str
    temporada: list[int]         # 30 estadísticas de la actual
    historial: list[Temporada] = field(default_factory=list)

    # atributos con nombre (los dudosos se dejan como bytes)
    @property
    def altura(self) -> int:
        return self.altura_100 + 100

    @altura.setter
    def altura(self, cm: int) -> None:
        if not 100 <= cm <= 355:
            raise ValueError("altura fuera de rango (100-355 cm)")
        self.altura_100 = cm - 100

    @property
    def extranjero(self) -> bool:
        return bool(self.atributos[0])

    @property
    def valoraciones(self) -> list[int]:
        """Las 4 valoraciones 0-100 (bytes 6-9 de los atributos)."""
        return list(self.atributos[6:10])

    @valoraciones.setter
    def valoraciones(self, v: list[int]) -> None:
        if len(v) != 4 or not all(0 <= x <= 100 for x in v):
            raise ValueError("4 valoraciones de 0 a 100")
        self.atributos[6:10] = bytes(v)

    @property
    def orden(self) -> int:
        """Orden en la plantilla; 1-5 = quinteto titular."""
        return self.atributos[10]


@dataclass
class Entrenador:
    nombre: str
    nombre_corto: str
    graficos: list[int]
    biografia: list[str]


@dataclass
class Equipo:
    clase: str                   # ACB, EUROPA, ALLSTAR
    nombre: str                  # el de los menús: «Barcelona»
    nombre_largo: str
    graficos: list[int]
    nombre_oficial: str
    direccion: str
    pabellon: str
    aforo: int
    presidente: str
    patrocinador: str
    presupuesto: int             # pesetas
    historia: list[str]
    nombre_repetido: str
    palmares: bytes              # 26 bytes; el 1.º, ligas
    estadisticas: list[int] | None   # 15, solo ACB
    entrenador: Entrenador
    jugadores: list[Jugador]


# ------------------------------------------------------------------ DBC
def _lee_jugador(r: _Lector) -> Jugador:
    nombre, corto, listado = r.st(), r.st(), r.st()
    graf = [r.u32(), r.u32()]
    bio = r.lineas()
    dorsal, pos, alt, peso = r.u8(), r.u8(), r.u8(), r.u8()
    lugar, fecha = r.st(), r.st()
    valor = r.u16()
    proc = r.st()
    atr = bytearray(r.crudo(r.v.atributos))
    equipo = r.st()
    temp = [r.u16() for _ in range(30)]
    hist = []
    while r.d[r.pos] != FIN_JUGADOR:
        anyo = r.u8()
        hist.append(Temporada(anyo, r.st(), [r.u16() for _ in range(30)]))
    r.u8()
    return Jugador(nombre, corto, listado, graf, bio, dorsal, pos, alt, peso, lugar, fecha, valor, proc, atr,
                   equipo, temp, hist)


def _escribe_jugador(w: _Escritor, j: Jugador) -> None:
    for s, c in ((j.nombre, "nombre"), (j.nombre_corto, "nombre corto"), (j.listado, "nombre de listado")):
        w.st(s, campo=c)
    if len(j.graficos) != 2:
        raise ValueError(f"{j.nombre}: 2 punteros gráficos")
    for g in j.graficos:
        w.u32(g)
    w.lineas(j.biografia)
    for v, c in ((j.dorsal, "dorsal"), (j.posicion, "posición"), (j.altura_100, "altura"), (j.peso, "peso")):
        if not 0 <= v <= 255:
            raise ValueError(f"{j.nombre}: {c} fuera de rango")
        w.u8(v)
    w.st(j.lugar_nacimiento, campo="lugar de nacimiento")
    w.st(j.fecha_nacimiento, campo="fecha de nacimiento")
    w.u16(j.valor)
    w.st(j.procedencia, campo="procedencia")
    if len(j.atributos) != w.v.atributos:
        raise ValueError(f"{j.nombre}: {w.v.atributos} bytes de atributos")
    w.b += bytes(j.atributos)
    w.st(j.equipo, campo="equipo")
    for v in j.temporada:
        w.u16(v)
    for t in j.historial:
        if t.anyo == FIN_JUGADOR:
            raise ValueError(f"{j.nombre}: el año de temporada no puede ser 240")
        w.u8(t.anyo)
        w.st(t.equipo, campo="equipo del historial")
        for v in t.estadisticas:
            w.u16(v)
    w.u8(FIN_JUGADOR)


def _lee_equipo(r: _Lector, clase: str) -> Equipo:
    ng, con_est = CLASES[clase]
    nombre, largo = r.st(), r.st()
    graf = [r.u32() for _ in range(ng)]
    oficial, direccion, pabellon = r.st(), r.st(), r.st()
    aforo = r.u16()
    presidente, patrocinador = r.st(), r.st()
    presupuesto = r.u32()
    historia = r.lineas()
    repetido = r.st()
    palmares = r.crudo(r.v.palmares)
    est = [r.u16() for _ in range(15)] if con_est else None
    ent = Entrenador(r.st(), r.st(), [r.u32(), r.u32()], r.lineas())
    jug = [_lee_jugador(r) for _ in range(r.u8())]
    return Equipo(clase, nombre, largo, graf, oficial, direccion, pabellon, aforo, presidente, patrocinador,
                  presupuesto, historia, repetido, palmares, est, ent, jug)


def _escribe_equipo(w: _Escritor, e: Equipo) -> None:
    ng, con_est = CLASES[e.clase]
    if len(e.graficos) != ng:
        raise ValueError(f"{e.nombre}: {ng} punteros gráficos")
    w.st(e.nombre, campo="nombre"); w.st(e.nombre_largo, campo="nombre largo")
    for g in e.graficos:
        w.u32(g)
    for s in (e.nombre_oficial, e.direccion, e.pabellon):
        w.st(s)
    w.u16(e.aforo)
    w.st(e.presidente); w.st(e.patrocinador)
    w.u32(e.presupuesto)
    w.lineas(e.historia)
    w.st(e.nombre_repetido)
    if len(e.palmares) != w.v.palmares:
        raise ValueError(f"{e.nombre}: {w.v.palmares} bytes de palmarés")
    w.b += bytes(e.palmares)
    if con_est:
        for v in e.estadisticas:
            w.u16(v)
    en = e.entrenador
    w.st(en.nombre, campo="entrenador"); w.st(en.nombre_corto, campo="entrenador")
    for g in en.graficos:
        w.u32(g)
    w.lineas(en.biografia)
    if not 0 < len(e.jugadores) <= 255:
        raise ValueError(f"{e.nombre}: {len(e.jugadores)} jugadores")
    w.u8(len(e.jugadores))
    for j in e.jugadores:
        _escribe_jugador(w, j)


def _creible(e: Equipo) -> bool:
    ok = lambda s: bool(s) and s.isprintable()   # noqa: E731
    return (bool(e.jugadores) and ok(e.nombre) and ok(e.entrenador.nombre)
            and all(ok(j.nombre) and ok(j.equipo) and 0 <= j.posicion <= 4 for j in e.jugadores))


@dataclass
class Base:
    cabecera: bytes
    equipos: list[Equipo]
    cola: bytes

    @property
    def variante(self) -> Variante:
        return variante_dbc(self.cabecera)

    @property
    def jugadores(self) -> list[tuple[Equipo, Jugador]]:
        return [(e, j) for e in self.equipos for j in e.jugadores]

    def de_clase(self, clase: str) -> list[Equipo]:
        return [e for e in self.equipos if e.clase == clase]


def lee_dbc(d: bytes) -> Base:
    """BASKET96.DBC. La clase de cada equipo no está escrita: van en orden (ACB, Europa, All-Star) y se reconoce
    porque solo una lectura sale coherente. ValueError si no es una base de PC Basket 4.5."""
    if not d.startswith(b"PC BASKET"):
        raise ValueError("no es un BASKET96.DBC (falta la cabecera «PC BASKET»)")
    r = _Lector(d, CABECERA, variante_dbc(d))
    equipos: list[Equipo] = []
    k = 0
    while len(d) - r.pos > COLA:
        ini, hallado = r.pos, None
        for i, clase in enumerate(ORDEN_CLASES[k:], k):
            r.pos = ini
            try:
                e = _lee_equipo(r, clase)
            except (EOFError, IndexError, struct.error, UnicodeDecodeError):
                continue
            if _creible(e):
                hallado, k = e, i
                break
        if hallado is None:
            raise ValueError(f"BASKET96.DBC: no se entiende el equipo {len(equipos) + 1} (posición {ini:#x})")
        equipos.append(hallado)
    if len(d) - r.pos != COLA:
        raise ValueError("BASKET96.DBC: el final no es el esperado")
    return Base(d[:CABECERA], equipos, d[r.pos:])


def escribe_dbc(b: Base) -> bytes:
    w = _Escritor(b.variante)
    w.b += b.cabecera
    for e in b.equipos:
        _escribe_equipo(w, e)
    w.b += b.cola
    return bytes(w.b)


# ------------------------------------------------------------------ DGF (16 colores, 4 planos)
DGF_CABECERA = 58


@dataclass
class ImagenDGF:
    ancho: int
    alto: int
    pixeles: bytearray           # un índice 0-15 por píxel
    paleta: list[tuple[int, int, int]]


def dgf_cabecera(dgf: bytes, off: int) -> tuple[int, int, int]:
    """(ancho, alto, planos) de la imagen que empieza en `off`."""
    if off + DGF_CABECERA > len(dgf) or dgf[off:off + 2] != b"\x00\x10":
        raise ValueError(f"BASKET96.DGF: no hay imagen en {off:#x}")
    return dgf[off + 51], int.from_bytes(dgf[off + 52:off + 54], "big"), int.from_bytes(dgf[off + 54:off + 56], "big")


def dgf_lee(dgf: bytes, off: int) -> ImagenDGF:
    an, al, pl = dgf_cabecera(dgf, off)
    fila = (an + 7) // 8
    px = bytearray(an * al)
    for y in range(al):
        for p in range(pl):
            base = off + DGF_CABECERA + (y * pl + p) * fila
            linea = dgf[base:base + fila]
            for x in range(an):
                if linea[x >> 3] >> (7 - (x & 7)) & 1:
                    px[y * an + x] |= 1 << p
    pal = [tuple(dgf[off + 2 + i:off + 5 + i]) for i in range(0, 48, 3)]
    return ImagenDGF(an, al, px, pal)


def dgf_pon(dgf: bytearray, off: int, pixeles: bytes) -> None:
    """Escribe los píxeles (índices 0-15) de la imagen en `off`, del mismo tamaño que la que hay."""
    an, al, pl = dgf_cabecera(dgf, off)
    if len(pixeles) != an * al or pl != 4:
        raise ValueError(f"la imagen en {off:#x} es de {an}×{al}")
    if any(v > 15 for v in pixeles):
        raise ValueError("en DGF solo hay 16 colores")
    fila = (an + 7) // 8
    for y in range(al):
        for p in range(pl):
            base = off + DGF_CABECERA + (y * pl + p) * fila
            linea = bytearray(dgf[base:base + fila])     # los bits de relleno tras el ancho se dejan como están
            for x in range(an):
                bit = 0x80 >> (x & 7)
                if pixeles[y * an + x] >> p & 1:
                    linea[x >> 3] |= bit
                else:
                    linea[x >> 3] &= ~bit & 0xFF
            dgf[base:base + fila] = linea


def punteros_dgf(b: Base) -> list[int]:
    """Todas las imágenes de DGF a las que apunta la base (sin repetir ni el 1 = «ninguna»)."""
    vistos: dict[int, None] = {}
    for e in b.equipos:
        for g in e.graficos + e.entrenador.graficos:        # los del equipo pueden empezar en 0 (la 1.ª imagen)
            vistos.setdefault(g)
        for g in (x for j in e.jugadores for x in j.graficos):
            if g != 1:                                       # 1 = el jugador no tiene esa imagen
                vistos.setdefault(g)
    for i in range(0, COLA, 4):
        g = struct.unpack_from("<I", b.cola, i)[0]
        if g > 1:
            vistos.setdefault(g)
    return list(vistos)


# ------------------------------------------------------------------ CARAS.BIN y ESCUDOS.BIN (8 bits)
@dataclass
class Imagen8:
    ancho: int
    alto: int
    pixeles: bytes


def lee_caras(d: bytes) -> list[Imagen8]:
    """CARAS.BIN: {u16 ancho, u16 alto, píxeles} seguidos, sin cabecera."""
    out, p = [], 0
    while p < len(d):
        an, al = struct.unpack_from("<HH", d, p)
        px = d[p + 4:p + 4 + an * al]
        if len(px) != an * al:
            raise ValueError("CARAS.BIN cortado")
        out.append(Imagen8(an, al, px))
        p += 4 + an * al
    return out


def escribe_caras(imgs: list[Imagen8]) -> bytes:
    out = bytearray()
    for i in imgs:
        if len(i.pixeles) != i.ancho * i.alto:
            raise ValueError("retrato con tamaño incoherente")
        out += struct.pack("<HH", i.ancho, i.alto) + bytes(i.pixeles)
    return bytes(out)


def lee_escudos(d: bytes) -> list[Imagen8]:
    """ESCUDOS.BIN: {u16 ancho, u16 alto, u32 tamaño, píxeles} seguidos."""
    out, p = [], 0
    while p < len(d):
        an, al, n = struct.unpack_from("<HHI", d, p)
        if n != an * al:
            raise ValueError("ESCUDOS.BIN: tamaño incoherente")
        px = d[p + 8:p + 8 + n]
        if len(px) != n:
            raise ValueError("ESCUDOS.BIN cortado")
        out.append(Imagen8(an, al, px))
        p += 8 + n
    return out


def escribe_escudos(imgs: list[Imagen8]) -> bytes:
    out = bytearray()
    for i in imgs:
        if len(i.pixeles) != i.ancho * i.alto:
            raise ValueError("escudo con tamaño incoherente")
        out += struct.pack("<HHI", i.ancho, i.alto, i.ancho * i.alto) + bytes(i.pixeles)
    return bytes(out)


def paleta_partido(campo800: bytes) -> list[tuple[int, int, int]]:
    """La paleta de CARAS.BIN y ESCUDOS.BIN: los 768 bytes del final de CAMPO800.BIN (PCX, tras un 0x0C)."""
    if len(campo800) < 769 or campo800[-769] != 0x0C:
        raise ValueError("CAMPO800.BIN sin paleta al final")
    p = campo800[-768:]
    return [tuple(p[i:i + 3]) for i in range(0, 768, 3)]


# ------------------------------------------------------------------ MANAGER.DAT: nombres del marcador
MARCADOR_ANCHO = 12
MARCADOR_N = 53
_MARCADOR_PRIMERO = b" BARCELONA  "


_MARCADOR_CD = (380859, 0x5C07C)      # tamaño del MANAGER.DAT del CD y dónde están (por si ya se ha cambiado el 1.º)


def marcador_posicion(manager: bytes) -> int:
    i = manager.find(_MARCADOR_PRIMERO)
    if i >= 0 and manager.find(_MARCADOR_PRIMERO, i + 1) < 0:
        return i
    v = variante_manager(manager)
    tam, i = v.marcador_cd
    bloque = manager[i:i + v.n_equipos * MARCADOR_ANCHO]
    if len(manager) == tam and all(c == 0x20 or 0x21 <= c < 0x7F or c >= 0xC0 for c in bloque):
        return i
    raise ValueError("MANAGER.DAT: no se encuentran los nombres del marcador")


def lee_marcador(manager: bytes) -> list[str]:
    i = marcador_posicion(manager)
    return [manager[i + k * MARCADOR_ANCHO:i + (k + 1) * MARCADOR_ANCHO].decode(NOMBRES).strip()
            for k in range(variante_manager(manager).n_equipos)]


def centra_marcador(nombre: str) -> bytes:
    """Un nombre del marcador: 12 caracteres, centrado con espacios, en mayúsculas como los del juego."""
    s = nombre.strip().upper()
    if len(s) > MARCADOR_ANCHO:
        raise ValueError(f"«{nombre}»: en el marcador caben {MARCADOR_ANCHO} caracteres")
    izq = (MARCADOR_ANCHO - len(s) + 1) // 2
    return (" " * izq + s + " " * (MARCADOR_ANCHO - len(s) - izq)).encode(NOMBRES)


def pon_marcador(manager: bytes, nombres: dict[int, str]) -> bytes:
    """MANAGER.DAT con los nombres del marcador cambiados ({índice del equipo: nombre}); lo demás, igual."""
    i = marcador_posicion(manager)
    b = bytearray(manager)
    for k, n in nombres.items():
        if not 0 <= k < variante_manager(manager).n_equipos:
            raise ValueError(f"equipo {k} fuera del marcador")
        b[i + k * MARCADOR_ANCHO:i + (k + 1) * MARCADOR_ANCHO] = centra_marcador(n)
    return bytes(b)


# ------------------------------------------------------------------ MANAGER.DAT: equipaciones del partido
# Los sprites del partido (*.EMP) pintan la ropa con los índices 1-48; al empezar el partido el juego copia los 48
# bytes del equipo (índices de la paleta del partido) en su tabla de traducción. Registros 0-52: la principal, en el
# orden del marcador; 53-105: la alternativa del equipo n (53 + n). Choques: matriz 64 × 64, choque[local*64 +
# visitante] ≠ 0 → el visitante se pone la alternativa. Posiciones del MANAGER.DAT del CD (objeto de datos en 0x38800).
EQUIP_TABLA = 0x53444
EQUIP_LARGO = 48
EQUIP_N = 53
CHOQUES = 0x552E4
_EQUIP_FIRMA = (0x26395, bytes.fromhex("8db044ac0100"))   # el código que lee la tabla (lea esi, [eax+0x1AC44])
ZONAS_EQUIPACION = {          # qué pinta cada byte (los calcetines y zapatillas, 29-35, no se tocan)
    "camiseta_1": (0, 1, 2, 3, 4), "camiseta_2": (15, 16, 17, 18, 19),
    "pecho_1": (5, 6, 7, 8, 9, 36, 37, 38, 39, 40), "pecho_2": (10, 11, 12, 13, 14, 41, 42, 43, 44, 45),
    "cuello": (20,), "sisas": (21,), "costados": (46, 47), "pantalon": (22, 23, 24, 25, 26),
    "franja": (27,), "bajo_pantalon": (28,),
}


def _comprueba_equipaciones(manager: bytes) -> Variante:
    v = variante_manager(manager)
    o, firma = v.firma
    if manager[o:o + len(firma)] != firma:
        raise ValueError("MANAGER.DAT no es el del CD de PC Basket 4.5: no se encuentra la tabla de equipaciones")
    return v


def equip_n(manager: bytes) -> int:
    """Equipos con equipación (y nombre en el marcador): 53 en el 4.5, 55 en el 4.0."""
    return variante_manager(manager).n_equipos


def lee_equipacion(manager: bytes, equipo: int, alternativa: bool = False) -> bytes:
    v = _comprueba_equipaciones(manager)
    if not 0 <= equipo < v.n_equipos:
        raise ValueError(f"equipo {equipo} sin equipación")
    o = v.equip_tabla + (equipo + (v.n_equipos if alternativa else 0)) * EQUIP_LARGO
    return manager[o:o + EQUIP_LARGO]


def pon_equipacion(manager: bytes, equipo: int, colores: bytes, alternativa: bool = False) -> bytes:
    v = _comprueba_equipaciones(manager)
    if not 0 <= equipo < v.n_equipos or len(colores) != EQUIP_LARGO:
        raise ValueError("equipación: 48 colores de un equipo del marcador")
    o = v.equip_tabla + (equipo + (v.n_equipos if alternativa else 0)) * EQUIP_LARGO
    b = bytearray(manager)
    b[o:o + EQUIP_LARGO] = colores
    return bytes(b)


def choque(manager: bytes, local: int, visitante: int) -> bool:
    v = _comprueba_equipaciones(manager)
    return bool(manager[v.choques + local * 64 + visitante])


def pon_choque(manager: bytes, local: int, visitante: int, si: bool) -> bytes:
    v = _comprueba_equipaciones(manager)
    if not (0 <= local < 64 and 0 <= visitante < 64):
        raise ValueError("choque fuera de la matriz")
    b = bytearray(manager)
    b[v.choques + local * 64 + visitante] = 1 if si else 0
    return bytes(b)
