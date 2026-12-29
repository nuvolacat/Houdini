"""Regla del JUEGO para saber si un titular está en su sitio en PCF 7, 2000 y 2001 (familia FDI).

Sacada del propio ejecutable (manager.exe de cada edición), no deducida del dibujo:

· Al cargar la táctica de un equipo (las 11×40 zonas del FDI), el juego reduce cada hueco a DOS puntos: la media de
  sus 20 zonas CON balón (las pares) y la de sus 20 zonas SIN balón (las impares). Antes de promediar resta un
  desplazamiento fijo y recorta al campo (x−14, y−12 con balón; x−8, y−9 sin balón; x en 0..398, y en 0..228), y en
  2000/2001 además lo pasa a su escala (PCF7 0x4f7a90 · 2000 0x508e40 · 2001 0x52bb90).
· La LÍNEA del hueco (el color de la fila en la pantalla de Táctica: amarillo portero, verde defensa, azul medio,
  rojo delantero) sale de esos dos puntos: el hueco 1 es la portería; si la x sin balón es menor que 128, defensa;
  si no, si la x con balón llega a 290, delantero; si no, medio (PCF7 0x4bfb80 · 2000 0x491310 · 2001 0x4a29a0).
· Cada una de las 18 demarcaciones concretas (portero, lateral derecho, líbero, media punta izquierda…) tiene un
  RECTÁNGULO del campo y se mira con el punto con balón (las de ataque) o sin balón (las demás). El jugador ENCAJA
  si el punto de su hueco cae dentro del rectángulo de su demarcación —la primera de su ficha, la que el juego le
  pone al cargar—. Si no encaja, el juego le pinta el triángulo rojo y le baja la moral (99 → 94 en la pantalla de
  Táctica). PCF7 0x4ca440 (tabla en 0x83c8b0) · 2000 0x49af00 (0x833b28) · 2001 0x4afbf0 (0xb2e420).

Comprobado contra el juego (PCF 7 Plus, Barcelona de fábrica y reordenado): 22 de 22 titulares y 11 de 11 colores
de fila. Ninguna de estas reglas mira la demarcación general (portero/defensa/medio/delantero) del jugador.

PCF 5.0 Oro, 6.0 y 6.0 Oro (variantes "pcf5oro" y "pcf6"; el 5.0 sin Oro no trae la tabla) tienen su propia regla, también
sacada del ejecutable, con DOS partes:

· Demarcación: la misma idea de 18 rectángulos (tabla en 6.0 Oro 0x64ade8, 6.0 0x642ed8, 5.0 Oro 0x626010; idéntica en
  las tres), pero los puntos de cada hueco son los de su táctica dibujada TAL CUAL, sin promediar ni cambiar de escala:
  el de ataque (con balón) para las demarcaciones de ataque y el de repliegue para las demás. Si no encaja, el juego le
  resta 15 a la moral del titular (6.0 Oro 0x4b08b0, sumada en 0x4b0950, que la deja entre 30 y 99). En 5.0 Oro la
  comparación de la x usa por error el borde de la y (y0 ≤ x < x1; 0x5b54a0), y así se reproduce.
· Línea: si el tipo general del titular no cuadra con la profundidad de su hueco, el juego le cuenta la media a ¾
  (6.0 Oro 0x4b1de0): un defensa necesita la x de repliegue ≤ 106; un medio, entre 90 y 181; un delantero, la x de
  ataque ≥ 212. Un portero fuera del hueco 1, o un jugador de campo en él, juega con la MITAD de su media.

Comprobado con los equipos de fábrica: el 66 % de los titulares de 6.0 Oro encaja en su rectángulo y el 81 % cuadra
en línea (con los puntos de ataque y repliegue cambiados saldría un 15 %: la lectura es la buena)."""
from __future__ import annotations

import struct

PLAYERS = 11
ZONES = 40

# 18 demarcaciones (índice = primera demarcación de la ficha − 1): (x0, y0, x1, y1, con_balón)
_RECT_PCF7 = [
    (0, 87, 29, 174, 0), (0, 174, 145, 261, 0), (0, 0, 145, 87, 0), (0, 58, 87, 203, 0), (0, 58, 116, 145, 0),
    (0, 116, 116, 203, 0), (116, 174, 290, 261, 0), (116, 116, 290, 203, 0), (319, 58, 435, 203, 1),
    (116, 58, 261, 203, 0), (116, 0, 290, 87, 0), (261, 174, 435, 261, 1), (261, 58, 377, 203, 1),
    (261, 0, 435, 87, 1), (58, 58, 145, 203, 0), (261, 116, 377, 261, 1), (261, 0, 377, 116, 1),
    (116, 58, 290, 145, 0)]
_RECT_PCF2000 = [
    (0, 91, 30, 183, 0), (0, 183, 151, 275, 0), (0, 0, 151, 91, 0), (0, 61, 90, 213, 0), (0, 61, 121, 152, 0),
    (0, 122, 121, 213, 0), (121, 183, 302, 275, 0), (121, 122, 302, 213, 0), (332, 61, 454, 213, 1),
    (121, 61, 272, 213, 0), (121, 0, 302, 91, 0), (272, 183, 454, 275, 1), (272, 61, 393, 213, 1),
    (272, 0, 454, 91, 1), (60, 61, 151, 213, 0), (272, 122, 393, 275, 1), (272, 0, 393, 122, 1),
    (121, 61, 302, 152, 0)]

NOMBRES = ["Portero", "Lateral derecho", "Lateral izquierdo", "Líbero", "Central izquierdo", "Central derecho",
           "Centrocampista derecha", "Interior derecho", "Delantero centro", "Medio centro organizador",
           "Centrocampista izquierda", "Extremo derecho", "Media punta por el centro", "Extremo izquierdo",
           "Medio centro defensivo", "Media punta derecha", "Media punta izquierda", "Interior izquierdo"]

# PCF 5.0 Oro / 6.0 / 6.0 Oro: (x0, y0, x1, y1, con_balón) en las unidades de la táctica dibujada (x 0..320, y 0..176)
_RECT_V56 = [
    (0, 60, 20, 120, 0), (0, 120, 100, 180, 0), (0, 0, 100, 60, 0), (0, 40, 60, 140, 0), (0, 40, 80, 100, 0),
    (0, 80, 80, 140, 0), (80, 120, 200, 180, 0), (80, 80, 200, 140, 0), (220, 40, 300, 140, 1),
    (100, 40, 200, 140, 0), (80, 0, 200, 60, 0), (180, 120, 300, 180, 1), (180, 40, 260, 140, 1),
    (180, 0, 300, 60, 1), (40, 40, 100, 140, 0), (180, 80, 260, 180, 1), (180, 0, 260, 80, 1),
    (80, 40, 200, 100, 0)]
V56 = ("pcf5oro", "pcf6")
# límites de la línea en 5.0 Oro/6.0 (0x4b1fa8): defensa x_sin ≤ 106 · medio 90 ≤ x_sin ≤ 181 · delantero x_con ≥ 212
_V56_DEF_MAX, _V56_MED_MIN, _V56_MED_MAX, _V56_DEL_MIN = 106, 90, 181, 212


def variante_v56(game_id: str | None) -> str | None:
    """"pcf6" / "pcf5oro" si el juego tiene la regla de 5.0 Oro/6.0; None si no (el 5.0 sin Oro no la trae)."""
    g = str(game_id or "").lower()
    if g == "pcf5oro":
        return "pcf5oro"
    if g in ("pcf6", "pcf6oro", "premier6", "calcio6"):
        return "pcf6"
    return None


def es_v56(variante: str | None) -> bool:
    return _edicion(variante) in V56


def puntos_v56(forma: list) -> list[tuple[int, int, int, int]]:
    """(x_con, y_con, x_sin, y_sin) de cada hueco en 5.0 Oro/6.0: los de la táctica dibujada tal cual (el juego los
    carga sin tocar, 0x4bb8e0). `forma` es la de `tactics.decode_shape` (con `atk` y `def_`). [] si no hay."""
    if not forma or len(forma) < PLAYERS:
        return []
    return [(int(q["atk"]["x"]), int(q["atk"]["y"]), int(q["def_"]["x"]), int(q["def_"]["y"])) for q in forma[:PLAYERS]]


def linea_ok(tipo, hueco: int, punto: tuple, variante: str = "pcf6") -> bool:
    """5.0 Oro/6.0: ¿el tipo general (0 POR · 1 DEF · 2 MED · 3 DEL) cuadra con la profundidad del hueco (0-10)? Si no,
    el juego le cuenta la media a ¾ (a la mitad si es el portero o un jugador de campo en la portería). Fuera de
    5.0 Oro/6.0, o sin tipo, siempre True."""
    if not es_v56(variante) or tipo not in (0, 1, 2, 3) or not punto:
        return True
    if hueco == 0 or tipo == 0:
        return hueco == 0 and tipo == 0
    if tipo == 1:
        return punto[2] <= _V56_DEF_MAX
    if tipo == 2:
        return _V56_MED_MIN <= punto[2] <= _V56_MED_MAX
    return punto[0] >= _V56_DEL_MIN


def _edicion(variante: str | None) -> str:
    v = str(variante or "pcf7").lower()
    if v in V56:
        return v
    if "2001" in v:
        return "pcf2001"
    if "2000" in v:
        return "pcf2000"
    return "pcf7"


def _escala(ed: str):
    if ed == "pcf2000":                       # enteros: x·454/398, y·275/228 (idiv, truncando)
        return (lambda x: x * 454 // 398), (lambda y: y * 275 // 228)
    if ed == "pcf2001":                       # dos floats de su .rdata (0xa76ae4..0xa76af0), truncando (_ftol)
        import math
        ax, bx = struct.unpack("<2f", struct.pack("<2f", 396.114990234375, 1 / 398))
        ay, by = struct.unpack("<2f", struct.pack("<2f", 239.9375, 1 / 228))
        return (lambda x: math.trunc(x * ax * bx)), (lambda y: math.trunc(y * ay * by))
    return (lambda x: x), (lambda y: y)


def puntos(blob: bytes | None, variante: str = "pcf7") -> list[tuple[int, int, int, int]]:
    """(x_con, y_con, x_sin, y_sin) de cada hueco, como los calcula el juego al cargar la táctica. [] si no hay."""
    b = bytes(blob or b"")
    if len(b) < PLAYERS * ZONES * 4:
        return []
    fx, fy = _escala(_edicion(variante))
    out = []
    for j in range(PLAYERS):
        acc = [0, 0, 0, 0]
        for k in range(20):
            cx, cy, sx, sy = struct.unpack_from("<4H", b, (j * ZONES + 2 * k) * 4)
            acc[0] += fx(min(max(cx - 14, 0), 398))
            acc[1] += fy(min(max(cy - 12, 0), 228))
            acc[2] += fx(min(max(sx - 8, 0), 398))
            acc[3] += fy(min(max(sy - 9, 0), 228))
        out.append(tuple(v // 20 for v in acc))
    return out


def lineas(pts: list, variante: str = "pcf7") -> list[int]:
    """Línea del juego (0 POR · 1 DEF · 2 MED · 3 DEL) de cada hueco: el color de su fila en la Táctica. En 5.0 Oro/6.0,
    la que pide el hueco por su profundidad (`linea_ok`): defensa hasta 106 de repliegue, medio hasta 181 y, más
    adelantado, delantero (un hueco 90-106 admite también un medio y uno de medio con ataque ≥ 212, un delantero)."""
    if len(pts) < PLAYERS:
        return []
    if es_v56(variante):
        return [0] + [1 if p[2] <= _V56_DEF_MAX else 2 if p[2] <= _V56_MED_MAX else 3 for p in pts[1:PLAYERS]]
    return [0] + [1 if p[2] < 0x80 else 3 if p[0] >= 0x122 else 2 for p in pts[1:PLAYERS]]


def encaja(rol: int, punto: tuple, variante: str = "pcf7") -> bool:
    """¿La demarcación `rol` (0-17: la primera de la ficha − 1) encaja en el hueco de ese punto?"""
    ed = _edicion(variante)
    tabla = _tabla(ed)
    if not 0 <= rol < len(tabla) or not punto:
        return False
    x0, y0, x1, y1, con = tabla[rol]
    x, y = (punto[0], punto[1]) if con else (punto[2], punto[3])
    if ed == "pcf5oro":                        # 5.0 Oro: la x se compara por error con el borde de la y (0x5b5513)
        return y0 <= x < x1 and y0 <= y < y1
    if ed in ("pcf7", "pcf6"):                           # PCF7: borde derecho/inferior fuera
        return x0 <= x < x1 and y0 <= y < y1
    return x0 <= x <= x1 and y0 <= y <= y1     # 2000/2001: bordes dentro


def nunca_encaja(rol: int, variante: str | None) -> bool:
    """5.0 Oro: ¿es una demarcación que el fallo del juego (0x5b5513) no deja encajar en ningún hueco? Pasa con las
    que tienen el borde izquierdo de la y por encima del derecho de la x: portero, lateral derecho y central derecho.
    En el juego pierden siempre 15 de moral, las pongas donde las pongas (comprobado en el juego el 23-12-2026)."""
    if _edicion(variante) != "pcf5oro" or not 0 <= rol < len(_RECT_V56):
        return False
    _x0, y0, x1, _y1, _con = _RECT_V56[rol]
    return y0 >= x1


def distancia(rol: int, punto: tuple, variante: str = "pcf7") -> int:
    """Lo lejos que queda el punto del hueco del rectángulo de la demarcación, en las cuatro categorías del juego
    (PCF7 0x4ca300): 0 dentro, 1 a menos de 20, 2 a menos de 70, 3 más lejos."""
    import math
    ed = _edicion(variante)
    tabla = _tabla(ed)
    if not 0 <= rol < len(tabla) or not punto:
        return 3
    if encaja(rol, punto, variante):
        return 0
    x0, y0, x1, y1, con = tabla[rol]
    x, y = (punto[0], punto[1]) if con else (punto[2], punto[3])
    dx = x0 - x if x < x0 else (0 if x < x1 else x - x1)
    dy = y0 - y if y < y0 else (0 if y < y1 else y - y1)
    d = math.sqrt(dx * dx + dy * dy)
    return 1 if d < 20 else 2 if d < 70 else 3


def _tabla(ed: str) -> list:
    return _RECT_PCF7 if ed == "pcf7" else _RECT_V56 if ed in V56 else _RECT_PCF2000


def roles_por_hueco(pts: list, variante: str = "pcf7") -> list[list[int]]:
    """Demarcaciones (0-17) que encajan en cada hueco."""
    return [[r for r in range(18) if encaja(r, p, variante)] for p in pts[:PLAYERS]]


def rol_de(demarcacion) -> int | None:
    """Demarcación de la ficha (1-18, la primera de sus seis) → índice 0-17 de la regla; None si no tiene."""
    try:
        d = int(demarcacion or 0)
    except (TypeError, ValueError):
        return None
    return d - 1 if 1 <= d <= 18 else None


def _hungaro(coste: list[list[float]]) -> list[int]:
    """Asignación de coste mínimo (n×n): devuelve col[i] para cada fila i. Kuhn-Munkres O(n³)."""
    n = len(coste)
    INF = float("inf")
    u, v = [0.0] * (n + 1), [0.0] * (n + 1)
    p, way = [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (n + 1)
        usado = [False] * (n + 1)
        while True:
            usado[j0] = True
            i0, delta, j1 = p[j0], INF, 0
            for j in range(1, n + 1):
                if not usado[j]:
                    cur = coste[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(n + 1):
                if usado[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    col = [0] * n
    for j in range(1, n + 1):
        if p[j]:
            col[p[j] - 1] = j - 1
    return col


def recoloca(roles: list, tipos: list, pts: list, variante: str = "pcf7") -> list[int]:
    """Nuevo orden de los 11 titulares con la regla del juego: devuelve `orden` tal que el que va al hueco h es el
    que estaba en `orden[h]`. Lo que manda es que ENCAJEN cuantos más mejor (sin triángulo); a igualdad, que cada uno
    quede lo más cerca posible de su sitio (las categorías de distancia del juego, `distancia`), luego en un hueco de
    su línea o en la más próxima (`tipos` 0-3 contra el color de la fila) y, después, mover a los menos posibles.
    El portero no se toca (el hueco 1 es la portería). Como el orden actual es una de las opciones, el resultado
    NUNCA tiene menos jugadores encajados que el de partida."""
    if len(roles) != PLAYERS or len(tipos) != PLAYERS or len(pts) < PLAYERS:
        return list(range(len(roles)))
    ln = lineas(pts, variante)
    v56 = es_v56(variante)
    campo = list(range(1, PLAYERS))
    coste = []
    for j in campo:                            # fila = jugador, columna = hueco
        fila = []
        for h in campo:
            c = 0.0
            if v56 and not linea_ok(tipos[j], h, pts[h], variante):
                c += 1000000                   # 5.0 Oro/6.0: media a ¾, peor que los 15 de moral
            dist = distancia(roles[j], pts[h], variante) if roles[j] is not None else 3
            if dist:                           # no encaja: lo primero; dentro de eso, cuanto más cerca mejor
                c += 10000 + 100 * dist
            if tipos[j] in (0, 1, 2, 3):           # lo lejos que queda su puesto de la línea del hueco
                c += 10 * abs(int(tipos[j]) - ln[h])
            if j == h:
                c -= 1
            fila.append(c)
        coste.append(fila)
    col = _hungaro(coste)
    orden = [0] * PLAYERS
    for i, j in enumerate(campo):
        orden[campo[col[i]]] = j
    return orden


def cuenta(roles: list, pts: list, variante: str = "pcf7") -> int:
    """Cuántos de los 11 (en el orden dado) NO encajan: los que llevarán triángulo en el juego."""
    return sum(1 for r, p in zip(roles, pts) if r is None or not encaja(r, p, variante))


# ── las tácticas predefinidas del juego (Tactics/predef.0xx) al formato del FDI ──────────────────────
def predef_pcf7_a_fdi(b: bytes) -> bytes:
    """PCF 7: cada hueco = 4 u16 (las dos medias) + 20 × (x,y con balón, x,y sin balón) ya desplazadas. Se deshace
    el desplazamiento del cargador, así que al cargarla el juego obtiene EXACTAMENTE los mismos puntos."""
    out = bytearray()
    for j in range(PLAYERS):
        g = struct.unpack_from("<84H", b, j * 168)[4:]
        for k in range(20):
            cx, cy, sx, sy = g[4 * k:4 * k + 4]
            out += struct.pack("<4H", cx + 14, cy + 12, sx + 8, sy + 9)
    return bytes(out)
