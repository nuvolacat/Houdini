"""PC Basket 4.5: logros del modo mánager leídos de las partidas guardadas (SAVE*/LIGAS*.DAT).

Houdini no toca el juego ni lee su memoria: solo mira las partidas que el juego guarda cuando el jugador pulsa
«Guardar». Por eso están los 13 logros que se ven en una partida guardada; los 3 que necesitan ver el partido en
directo (triples y tapones en un partido) no están.

El formato de LIGAS*.DAT, los logros y sus nombres son los del editor MIT de bodickerdev (THIRD_PARTY_LICENSES.md):
    0x0000  u32   año de la temporada
    0x0020  612   calendario: 34 jornadas × 9 partidos (pares de equipos 0-17)
    0x0280  4     títulos de la temporada anterior: +1 campeón, +3 subcampeón (03 01 0C 00 = aún ninguno)
    0x051C  50 bloques de 0x52C bytes, uno por equipo (orden del DBC)
            +0x0C  nombre del mánager («Ordenador» = equipo de la CPU)
            +0x38  12 jugadores de 0x68 bytes (0xFF cierra la lista): +0 índice en su equipo original, +1 equipo
                   original; +0x20 estadísticas de la liga regular (u16: robos, TL, T2, T3 anotados…)
    0x11452 122   cuadro de playoffs: 4 cuartos (2 equipos + 3 partidos), 2 semis y final (2 + 5);
                  partido = 2 × u16, FFFF = sin jugar
    0x119E2 612   resultados de la liga regular: 34 × 9 × 2 bytes (0-0 = sin jugar)
    final   4     Copa de Europa: campeón, subcampeón, ?, 0x28
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

N_EQUIPOS = 50
N_ACB = 18
EQUIPOS = 0x51C
LARGO_EQUIPO = 0x52C
MANAGER = 0x0C
PLANTILLA = 0x38
LARGO_JUGADOR = 0x68
MAX_JUGADORES = 12
CPU = "Ordenador"
CALENDARIO = 0x20
RESULTADOS = 0x119E2
JORNADAS = 34
POR_JORNADA = N_ACB // 2
TITULOS = 0x280
TITULOS_1996 = bytes([0x03, 0x01, 0x0C, 0x00])
CAMPEON, SUBCAMPEON = 1, 3
ESTAD_LIGA = 0x20
E_TL, E_T2, E_T3, E_REB, E_TAP = 1, 2, 3, 7, 8
PUNTOS, TAPONES, REBOTES = 0, 1, 2
PLAYOFFS = 0x11452
LARGO_PLAYOFFS = 4 * (2 + 3 * 4) + 3 * (2 + 5 * 4)
SIN_TANTEO = 0xFFFF
MARCA_EUROPA = 0x28
CORUNA = 8                  # Leyma Coruña en el DBC de 1996
ESTRELLAS_NBA = 50          # equipo de origen de los fichajes de ESTRELLAS NBA
MAX_DERROTAS_HIERRO = 4


@dataclass
class EquipoGuardado:
    n: int
    manager: str
    plantilla: list[tuple[int, int]] = field(default_factory=list)      # (equipo original, índice)
    estadisticas: list[tuple[int, int, int]] = field(default_factory=list)   # (puntos, tapones, rebotes)

    @property
    def humano(self) -> bool:
        return bool(self.manager) and self.manager != CPU


@dataclass
class Partido:
    jornada: int
    local: int
    visitante: int
    tl: int
    tv: int

    @property
    def jugado(self) -> bool:
        return self.tl + self.tv > 0

    def gana(self, e: int) -> bool:
        return self.jugado and ((e == self.local and self.tl > self.tv) or (e == self.visitante and self.tv > self.tl))

    def juega(self, e: int) -> bool:
        return e in (self.local, self.visitante)


@dataclass
class Eliminatoria:
    a: int
    b: int
    resultados: list[tuple[int, int]]
    para_pasar: int

    def ganador(self) -> int | None:
        wa = sum(x > y for x, y in self.resultados)
        wb = sum(y > x for x, y in self.resultados)
        return self.a if wa >= self.para_pasar else self.b if wb >= self.para_pasar else None


def _u16(d: bytes, o: int) -> int:
    return int.from_bytes(d[o:o + 2], "little")


@dataclass
class Liga:
    anyo: int
    equipos: list[EquipoGuardado]
    partidos: list[Partido]
    titulos: bytes
    playoffs: list[Eliminatoria]
    campeon_europa: int | None

    @classmethod
    def lee(cls, d: bytes) -> "Liga":
        if len(d) < EQUIPOS + N_EQUIPOS * LARGO_EQUIPO:
            raise ValueError("partida incompleta")
        equipos = []
        for t in range(N_EQUIPOS):
            b = EQUIPOS + t * LARGO_EQUIPO
            nombre = d[b + MANAGER:b + PLANTILLA].split(b"\0")[0].decode("cp850", "replace").strip()
            e = EquipoGuardado(t, nombre)
            for k in range(MAX_JUGADORES):
                p = b + PLANTILLA + k * LARGO_JUGADOR
                if d[p] == 0xFF:
                    break
                e.plantilla.append((d[p + 1], d[p]))
                s = p + ESTAD_LIGA
                pts = _u16(d, s + 2 * E_TL) + 2 * _u16(d, s + 2 * E_T2) + 3 * _u16(d, s + 2 * E_T3)
                e.estadisticas.append((pts, _u16(d, s + 2 * E_TAP), _u16(d, s + 2 * E_REB)))
            equipos.append(e)
        partidos, playoffs, europa = [], [], None
        if len(d) >= RESULTADOS + JORNADAS * N_ACB:
            for r in range(JORNADAS):
                for k in range(POR_JORNADA):
                    c, sc = CALENDARIO + r * N_ACB + 2 * k, RESULTADOS + r * N_ACB + 2 * k
                    partidos.append(Partido(r + 1, d[c], d[c + 1], d[sc], d[sc + 1]))
            pos = PLAYOFFS
            for n in (3, 3, 3, 3, 5, 5, 5):
                res = []
                for g in range(n):
                    p = pos + 2 + 4 * g
                    a, b = _u16(d, p), _u16(d, p + 2)
                    if a != SIN_TANTEO and b != SIN_TANTEO:
                        res.append((a, b))
                playoffs.append(Eliminatoria(d[pos], d[pos + 1], res, n // 2 + 1))
                pos += 2 + 4 * n
            fin = d[-4:]
            if fin[3] == MARCA_EUROPA and fin[0] < N_EQUIPOS:
                europa = fin[0]
        return cls(int.from_bytes(d[0:4], "little"), equipos, partidos, bytes(d[TITULOS:TITULOS + 4]), playoffs,
                   europa)

    def humanos(self) -> set[int]:
        return {e.n for e in self.equipos if e.humano}

    def liga_terminada(self) -> bool:
        return bool(self.partidos) and all(p.jugado for p in self.partidos)

    def balance(self, e: int) -> tuple[int, int]:
        mios = [p for p in self.partidos if p.jugado and p.juega(e)]
        g = sum(p.gana(e) for p in mios)
        return g, len(mios) - g

    def de_playoffs(self) -> set[int]:
        if not self.liga_terminada() or len(self.playoffs) < 4:
            return set()
        t = {x for s in self.playoffs[:4] for x in (s.a, s.b)}
        return t if len(t) == 8 and max(t) < N_ACB else set()

    def campeon_liga(self) -> int | None:
        if self.de_playoffs():
            g = self.playoffs[6].ganador()
            if g is not None:
                return g
        if self.titulos != TITULOS_1996 and self.titulos[CAMPEON] < N_ACB:
            return self.titulos[CAMPEON]
        return None

    def finalistas(self) -> set[int]:
        if self.titulos == TITULOS_1996:
            return set()
        return {self.titulos[i] for i in (CAMPEON, SUBCAMPEON) if self.titulos[i] < N_ACB}

    def lider(self, que: int) -> set[int]:
        mejor, eqs = 0, set()
        for e in self.equipos[:N_ACB]:
            for linea in e.estadisticas:
                if linea[que] > mejor:
                    mejor, eqs = linea[que], {e.n}
                elif linea[que] == mejor and mejor:
                    eqs.add(e.n)
        return eqs


@dataclass
class Logro:
    id: str
    nombre: str
    descripcion: str
    cumple: Callable[[Liga], bool]


def _fichaje(s: Liga) -> bool:
    return any(o != e.n for e in s.equipos if e.humano for o, _ in e.plantilla)


def _nba(s: Liga) -> bool:
    return any(o == ESTRELLAS_NBA for e in s.equipos if e.humano for o, _ in e.plantilla)


def _venta(s: Liga) -> bool:
    mios = s.humanos()
    return any(o in mios and e.n != o for e in s.equipos for o, _ in e.plantilla)


def _victoria(s: Liga) -> bool:
    return any(s.balance(e)[0] > 0 for e in s.humanos() if e < N_ACB)


def _hierro(s: Liga) -> bool:
    return s.liga_terminada() and any(s.balance(e)[1] <= MAX_DERROTAS_HIERRO for e in s.humanos() if e < N_ACB)


def _playoffs(s: Liga) -> bool:
    return bool(s.humanos() & (s.de_playoffs() | s.finalistas()))


def _liga(solo: int | None = None):
    def f(s: Liga) -> bool:
        c = s.campeon_liga()
        return c is not None and c in s.humanos() and (solo is None or c == solo)
    return f


def _europa(solo: int | None = None):
    def f(s: Liga) -> bool:
        c = s.campeon_europa
        return c is not None and c in s.humanos() and (solo is None or c == solo)
    return f


def _lider(que: int):
    return lambda s: s.liga_terminada() and bool(s.humanos() & s.lider(que))


LOGROS: list[Logro] = [
    Logro("primera_victoria", "La suerte del rookie", "Gana tu primer partido de liga.", _victoria),
    Logro("fichaje", "Nuevo jugón en el equipo", "Haz un fichaje.", _fichaje),
    Logro("sueno_americano", "El sueño americano", "Ficha a un jugador de ESTRELLAS NBA.", _nba),
    Logro("venta", "Hasta la vista baby", "Vende un jugador.", _venta),
    Logro("playoffs", "Entre los elegidos", "Clasifícate para los playoffs.", _playoffs),
    Logro("liga", "Gigante del baloncesto", "Gana la liga.", _liga()),
    Logro("europa", "A hombros de gigantes", "Gana la Copa de Europa.", _europa()),
    Logro("max_anotador", "Jugón", "Ten al máximo anotador de la liga al final de la temporada.",
          _lider(PUNTOS)),
    Logro("max_taponador", "Pincho de merluza",
          "Ten al jugador con más tapones de la liga al final de la temporada.", _lider(TAPONES)),
    Logro("max_reboteador", "El techo de España",
          "Ten al máximo reboteador de la liga ACB al final de la temporada.", _lider(REBOTES)),
    Logro("liga_coruna", "Matagigantes", "Gana la liga con Leyma Coruña.", _liga(CORUNA)),
    Logro("europa_coruna", "Matagigantes Universal", "Gana la Copa de Europa con Leyma Coruña.", _europa(CORUNA)),
    Logro("mano_hierro", "Mano de hierro", "Termina la liga regular con menos de 5 derrotas.", _hierro),
]


def evalua(d: bytes) -> set[str]:
    """Los logros que cumple una partida guardada (ninguno si no hay mánager humano o no se puede leer)."""
    try:
        s = Liga.lee(d)
    except (ValueError, IndexError):
        return set()
    if not s.humanos():
        return set()
    out = set()
    for lg in LOGROS:
        try:
            if lg.cumple(s):
                out.add(lg.id)
        except Exception:  # noqa: BLE001 — un logro que falla no tumba los demás
            pass
    return out
