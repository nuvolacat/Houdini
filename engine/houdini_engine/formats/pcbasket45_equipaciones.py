"""PC Basket 4.5: equipaciones del partido, choques de color y la camiseta y figuras de los menús.

Cómo funciona en el juego (comprobado con el código de MANAGER.DAT; descrito primero por el editor MIT de bodickerdev,
ver THIRD_PARTY_LICENSES.md, del que salen también las gamas, la vista previa y el recoloreado de los menús):

- Los sprites del partido (*.EMP, 8 bits) pintan la ropa con los índices 1-48 y la piel con 49-55. Al empezar el
  partido el juego copia los 48 bytes del equipo (`pcbasket45.EQUIP_TABLA`) como tabla de traducción: el índice k+1
  del sprite sale con el color `equipacion[k]` de la paleta del partido. Registros 0-52: la principal, en el orden
  del marcador (18 ACB, 32 Europa, Selección Europea, Equipo USA, Equipo ACB); 53-105: la alternativa.
- Choques: matriz 64×64; `choque[local][visitante]` ≠ 0 → el visitante sale con la alternativa.
- Menús (BASKET96.DGF): cada equipo ACB y europeo tiene una camiseta y 4 figuras en 16 colores. Se recolorean siempre
  desde las imágenes de 1996, así que se puede repetir sin perder calidad.
"""
from __future__ import annotations

import struct
from collections import Counter

from . import pcbasket45 as PB

OBJ2 = 0x38800                  # objeto de datos de MANAGER.DAT en el fichero
PIELES = OBJ2 + 0x1A4CC         # puntero a las tablas de piel (7 bytes)

# (clave, nombre, gama de 5 tonos o un color, posiciones en los 48 bytes)
ZONAS = [
    ("cam1", "Camiseta (mitad 1)", True, (0, 1, 2, 3, 4)),
    ("cam2", "Camiseta (mitad 2)", True, (15, 16, 17, 18, 19)),
    ("pecho1", "Número y dibujos del pecho 1", True, (5, 6, 7, 8, 9, 36, 37, 38, 39, 40)),
    ("pecho2", "Número y dibujos del pecho 2", True, (10, 11, 12, 13, 14, 41, 42, 43, 44, 45)),
    ("cuello", "Cuello", False, (20,)),
    ("sisas", "Sisas y bajo de la camiseta", False, (21,)),
    ("costados", "Costados de la camiseta", False, (46, 47)),
    ("pantalon", "Pantalón", True, (22, 23, 24, 25, 26)),
    ("franja", "Franja del pantalón", False, (27,)),
    ("bajo", "Bajo del pantalón", False, (28,)),
]
ZONA = {z[0]: z for z in ZONAS}
TONO_UNICO = 1                  # de una gama, el tono que va en las zonas de un color

# Gamas de 5 tonos (claro → oscuro) que ya usa el juego, en la paleta del partido
GAMAS = [
    ("Blanco", (0x68, 0x6A, 0x6B, 0x6D, 0x6E)), ("Gris", (0x6D, 0x6F, 0x70, 0x72, 0x73)),
    ("Negro", (0x75, 0xB3, 0xB3, 0xB3, 0xB3)), ("Rojo", (0x8F, 0x90, 0x92, 0x92, 0x93)),
    ("Granate", (0x91, 0x92, 0x93, 0x93, 0x93)), ("Naranja", (0x80, 0x81, 0x82, 0x83, 0x84)),
    ("Amarillo", (0x76, 0xAA, 0xC4, 0xC6, 0x79)), ("Dorado", (0xB5, 0xB9, 0xBC, 0xBF, 0xC0)),
    ("Verde", (0x94, 0x95, 0x96, 0x97, 0x98)), ("Verde oscuro", (0x85, 0x86, 0x87, 0x88, 0x89)),
    ("Azul celeste", (0x99, 0x9A, 0x9B, 0x9C, 0x9D)), ("Azul", (0x7B, 0x7C, 0x7D, 0x7E, 0x7F)),
    ("Azul marino", (0x7D, 0x7E, 0x7F, 0x7F, 0x7F)), ("Morado", (0x8A, 0x8B, 0x8C, 0x8D, 0x8E)),
]
VISTAS = [("TLIBRE.EMP", 0, "De frente"), ("CORRER.EMP", 0, "De espaldas"), ("PASEPEC2.EMP", 6, "De lado")]


def distancia(a, b) -> float:
    """Distancia de color cercana a la percepción («redmean»)."""
    rm = (a[0] + b[0]) / 2
    dr, dg, db = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return ((2 + rm / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rm) / 256) * db * db) ** 0.5


def luz(c) -> float:
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def colores_seguros(manager_original: bytes) -> list[int]:
    """Los colores que usa la tabla de 1996: no dependen del pabellón."""
    o = PB.variante_manager(manager_original).equip_tabla
    usados = set(manager_original[o:o + 2 * PB.equip_n(manager_original) * PB.EQUIP_LARGO]) - {0, 47, 98, 102, 208}
    return sorted(usados)


def gama_de_zona(equip: bytes, clave: str) -> tuple[int, ...]:
    _, _, gama, pos = ZONA[clave]
    return tuple(equip[p] for p in pos[:5]) if gama else (equip[pos[0]],) * 5


def color_de_zona(equip: bytes, clave: str, paleta) -> tuple[int, int, int]:
    _, _, gama, pos = ZONA[clave]
    return tuple(paleta[equip[pos[1]] if gama else equip[pos[0]]])


def pon_zona(equip: bytes, clave: str, gama: tuple[int, ...]) -> bytes:
    _, _, es_gama, pos = ZONA[clave]
    b = bytearray(equip)
    for i, p in enumerate(pos):
        b[p] = gama[i % 5] if es_gama else gama[TONO_UNICO]
    return bytes(b)


def gama_de_color(rgb, paleta, seguros: list[int]) -> tuple[int, ...]:
    """5 tonos de claro a oscuro con los colores seguros, a partir de un color cualquiera."""
    out = []
    for f in (1.0, 0.88, 0.76, 0.66, 0.56):
        t = tuple(min(255, int(c * f)) for c in rgb)
        out.append(min(seguros, key=lambda i: distancia(paleta[i], t)))
    return tuple(out)


def piel(manager: bytes) -> bytes:
    v = PB.variante_manager(manager)
    ptr = struct.unpack_from("<I", manager, v.pieles)[0]
    return manager[v.obj2 + ptr: v.obj2 + ptr + 7]


# ── choques ───────────────────────────────────────────────────────────────────────────────────────
def colores_camiseta(manager: bytes, equipo: int, paleta, alternativa: bool = False):
    k = PB.lee_equipacion(manager, equipo, alternativa)
    return [tuple(paleta[k[1]]), tuple(paleta[k[16]])]


def se_parecen(manager: bytes, a: int, b: int, paleta) -> bool:
    for x in colores_camiseta(manager, a, paleta):
        for y in colores_camiseta(manager, b, paleta):
            if distancia(x, y) < 160 or (luz(x) > 185 and luz(y) > 185) or (luz(x) < 45 and luz(y) < 45):
                return True
    return False


def recalcula_choques(manager: bytes, equipo: int, paleta) -> bytes:
    """Los choques de un equipo con todos (en los dos sentidos), según se parezcan las camisetas principales."""
    for u in range(PB.equip_n(manager)):
        if u != equipo:
            v = se_parecen(manager, equipo, u, paleta)
            manager = PB.pon_choque(manager, equipo, u, v)
            manager = PB.pon_choque(manager, u, equipo, v)
    return manager


# ── vista previa con los sprites del partido ──────────────────────────────────────────────────────
def fotogramas(emp: bytes, limite: int | None = None) -> list[tuple[int, int, bytes]]:
    """Fotogramas de un .EMP: bloques {u16 ancho, u16 alto, u32 tamaño, píxeles}."""
    out, i = [], 0
    while i < len(emp) - 8:
        w, h, s = struct.unpack_from("<HHI", emp, i)
        if 4 <= w <= 200 and 4 <= h <= 200 and s == w * h and i + 8 + s <= len(emp):
            out.append((w, h, emp[i + 8:i + 8 + s]))
            i += 8 + s
            if limite and len(out) >= limite:
                break
        else:
            i += 1
    return out


def pinta_sprite(fot, equip: bytes, piel_: bytes, paleta, escala: int = 4, fondo=(46, 52, 60)):
    from PIL import Image
    w, h, px = fot
    tabla = []
    for v in range(256):
        if v == 0:
            tabla.append(fondo)
        elif v <= PB.EQUIP_LARGO:
            tabla.append(tuple(paleta[equip[v - 1]]))
        elif v <= PB.EQUIP_LARGO + 7:
            tabla.append(tuple(paleta[piel_[v - PB.EQUIP_LARGO - 1]]))
        else:
            tabla.append(tuple(paleta[v]))
    im = Image.new("RGB", (w, h))
    im.putdata([tabla[v] for v in px])
    return im.resize((w * escala, h * escala), Image.NEAREST)


# ── camiseta y figuras de los menús ───────────────────────────────────────────────────────────────
MENU_CLASES = (7, 8, 9, 10, 11)             # 7 camiseta, 8-11 figuras (en un equipo ACB)
MENU_SOMBRAS = {15: [14, 13], 14: [13, 12], 13: [12, 0], 12: [0], 0: [12, 13],
                9: [3, 0, 12], 3: [0, 12], 4: [8, 11], 8: [11, 3, 12], 11: [3, 0, 12],
                10: [5, 0, 12], 5: [0, 12], 7: [6, 0, 12], 6: [0, 12]}
PIEL_MENU = {3, 8, 11}


def graficos_menu(g: list[int]) -> list[tuple[int, int]]:
    """[(puntero, clase)]: ACB (12 punteros) en 7-11; Europa (9) en 4-8; el resto no tiene."""
    if len(g) >= 12:
        return [(g[k], k) for k in MENU_CLASES]
    if len(g) == 9:
        return [(g[k - 3], k) for k in MENU_CLASES]
    return []


class Menus:
    """Recolorea la camiseta y las figuras de los menús a partir de las de 1996."""

    def __init__(self, dgf_original: bytes, base: PB.Base):
        self.orig = dgf_original
        self.pal = [tuple(dgf_original[2 + i * 3: 5 + i * 3]) for i in range(16)]
        grupos: dict = {}
        for e in base.equipos:
            for ptr, k in graficos_menu(e.graficos):
                im = PB.dgf_lee(dgf_original, ptr)
                grupos.setdefault((k, im.ancho, im.alto), []).append(im.pixeles)
        # la ropa: los píxeles que cambian de un equipo a otro en la misma imagen
        self.mascaras = {clave: [len({px[i] for px in ims}) > 1 for i in range(clave[1] * clave[2])]
                         for clave, ims in grupos.items() if len(ims) >= 4}

    def cercano(self, rgb) -> int:
        """De los 16 colores del menú, el de tono más parecido (los del partido son más oscuros)."""
        mx, mn = max(rgb), min(rgb)
        sat = (mx - mn) / mx if mx else 0
        if sat < 0.25:
            return min((0, 12, 13, 14, 15), key=lambda c: abs(luz(self.pal[c]) - luz(rgb)))

        def norm(c):
            m = max(c) or 1
            return tuple(v * 255 / m for v in c)
        t = norm(rgb)
        oscuro_ok = {3: mx < 120, 5: mx < 170, 6: mx < 100}
        cands = [c for c in range(3, 12) if oscuro_ok.get(c, True)]
        return min(cands, key=lambda c: distancia(norm(self.pal[c]), t))

    @staticmethod
    def _sombra(c: int, nivel: int) -> int:
        if nivel == 0:
            return c
        sh = MENU_SOMBRAS.get(c, [0])
        return sh[min(nivel - 1, len(sh) - 1)]

    def _mascara(self, k, w, h, px):
        m = self.mascaras.get((k, w, h))
        if m is not None:
            return m
        if k == 7:
            return [v not in (13, 14) for v in px]
        return [v not in PIEL_MENU and v != 0 for v in px]

    @staticmethod
    def _zona(k, w, h, x, y):
        if k == 7:
            return "cam" if x * 71 / w < 45 - y * 0.25 else "pan"
        if y <= round(h * 0.445):
            return "cam"
        if y <= round(h * 0.588):
            return "pan"
        return None

    def recolorea(self, dgf: bytearray, g: list[int], colores: dict) -> None:
        nuevo = {"cam": self.cercano(colores["cam1"]), "pan": self.cercano(colores["pan"])}
        nuevo_alt = self.cercano(colores["cam2"])
        detalle = {"cam": self.cercano(colores["pecho"]), "pan": self.cercano(colores["pan_det"])}
        for ptr, k in graficos_menu(g):
            im = PB.dgf_lee(self.orig, ptr)
            w, h, px = im.ancho, im.alto, im.pixeles
            if PB.dgf_cabecera(dgf, ptr)[:2] != (w, h):
                continue
            masc = self._mascara(k, w, h, px)
            zonas: dict = {}
            for i in range(w * h):
                if masc[i]:
                    z = self._zona(k, w, h, i % w, i // w)
                    if z:
                        zonas.setdefault(z, []).append(i)
            out = bytearray(px)
            for z, idx in zonas.items():
                cnt = Counter(px[i] for i in idx)
                total = sum(cnt.values())
                nivel: dict = {}
                for c, _n in cnt.most_common():
                    if c in nivel:
                        continue
                    fam = [c] + [s for s in MENU_SOMBRAS.get(c, []) if s not in nivel]
                    if nivel and sum(cnt[m] for m in fam) < 0.35 * total:
                        continue
                    nivel[c] = 0
                    for j, s in enumerate(MENU_SOMBRAS.get(c, [])):
                        nivel.setdefault(s, j + 1)
                xs = [i % w for i in idx]
                medio = (min(xs) + max(xs)) / 2
                for i in idx:
                    c = px[i]
                    base = nuevo[z]
                    if z == "cam" and k != 7 and i % w < medio:
                        base = nuevo_alt
                    elif z == "cam" and k == 7 and (i % w) < 18:
                        base = nuevo_alt
                    if c in nivel:
                        out[i] = self._sombra(base, nivel[c])
                    elif c == 0:
                        out[i] = 0
                    else:
                        out[i] = detalle[z]
            PB.dgf_pon(dgf, ptr, bytes(out))

    def restaura(self, dgf: bytearray, g: list[int]) -> None:
        for ptr, _k in graficos_menu(g):
            im = PB.dgf_lee(self.orig, ptr)
            if PB.dgf_cabecera(dgf, ptr)[:2] == (im.ancho, im.alto):
                PB.dgf_pon(dgf, ptr, im.pixeles)


def colores_menu(equip: bytes, paleta) -> dict:
    """De la equipación del partido, los colores para la camiseta y las figuras de los menús."""
    cam1 = color_de_zona(equip, "cam1", paleta)
    pecho = color_de_zona(equip, "pecho1", paleta)
    if distancia(pecho, cam1) < 60:              # número del color de la camiseta: el del cuello
        pecho = color_de_zona(equip, "cuello", paleta)
    pan = color_de_zona(equip, "pantalon", paleta)
    det = color_de_zona(equip, "franja", paleta)
    if distancia(det, pan) < 60:
        det = color_de_zona(equip, "bajo", paleta)
    return {"cam1": cam1, "cam2": color_de_zona(equip, "cam2", paleta), "pecho": pecho, "pan": pan, "pan_det": det}
