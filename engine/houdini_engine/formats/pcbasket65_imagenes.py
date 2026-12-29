"""PC Basket 6.0 y 6.5: fotos de jugadores y entrenadores y escudos de los equipos (los PKF de DBDAT).

Son el PKF de Dinamic de siempre (ver `imagenes_pkf.py`: cabecera de 232 bytes, índice de entradas 0x02 de 38 bytes
con el nombre cifrado, saltos 0x04 y fin 0x05), y cada miembro es un **BMP de Windows completo**, de 8 bits y con
su paleta de 256 colores (la misma en todos los ficheros: la de 20 colores fijos de Windows más los del juego; las
máscaras _ALPHA llevan una de grises). Comprobado con los ficheros de los dos CD:

    fichero        miembros               medida    dónde sale
    BIGFOTO.PKF    JUGnnnnn/ENTnnnnn.BMP  124×182   ficha del jugador y del entrenador
    MEDFOTO.PKF    JUGnnnnn/ENTnnnnn.BMP   60×88    con un marco blanco de 2 píxeles
    MINIFOTO.PKF   JUGnnnnn/ENTnnnnn.BMP   36×40    la cara (cabeza y hombros)
    NANOFOTO.PKF   JUGnnnnn/ENTnnnnn.BMP   24×26    la cara, con marco
    3DESC.PKF      EQBAnnnn(_ALPHA).BMP   120×120   escudo grande, fondo blanco, y su máscara
    MINIESC.PKF    EQBAnnnn(_ALPHA).BMP    54×70    escudo de las listas de equipos, fondo negro, y su máscara
    NANOESC.PKF    EQBAnnnn.BMP            30×30    (36×36 en algunos)
    RIDIESC.PKF    EQBAnnnn.BMP            18×18    (16×20 en algunos) junto al nombre de cada jugador

`JUGnnnnn` lleva el puntero del jugador en EQ022022.PKF; `ENTnnnnn`, el número del entrenador (son dos numeraciones
distintas: ENT00148 es Aíto y JUG00148, un jugador del Breogán); y `EQBAnnnn`, el número del equipo (EQBAnnnn.DBC).
Los que no tienen foto salen con FOTO_GENERAL.BMP. La máscara _ALPHA es de grises: 255 se ve, 0 no, y lleva el contorno difuminado (de ahí
sale la sombra del escudo).

Escribir: un miembro cambiado que mide lo mismo va en su sitio; si no, al final del fichero y se repunta su
entrada. Uno nuevo (un jugador que no tenía foto) se añade con una sección de índice nueva al final, encadenada
con un salto 0x04 desde el antiguo 0x05 (como hace `imagenes_pkf.patch_container`). Sin cambios el fichero sale
idéntico byte a byte.
"""
from __future__ import annotations

import io
import struct
from dataclasses import dataclass, field

from . import imagenes_pkf as IP

FOTOS = ("BIGFOTO.PKF", "MEDFOTO.PKF", "MINIFOTO.PKF", "NANOFOTO.PKF")
ESCUDOS = ("3DESC.PKF", "MINIESC.PKF", "NANOESC.PKF", "RIDIESC.PKF")
FICHEROS = FOTOS + ESCUDOS
CON_MASCARA = ("3DESC.PKF", "MINIESC.PKF")
# marco que se conserva del original (píxeles de borde)
MARCO = {"MEDFOTO.PKF": 2, "NANOFOTO.PKF": 2}
# la cara de MINIFOTO y NANOFOTO: el trozo de arriba de la foto grande (proporción de su ancho)
CARA = (0.12, 0.88)


class ErrorImagen65(ValueError):
    pass


def nombre_foto(puntero: int) -> str:
    return f"JUG{puntero:05d}.BMP"


def nombre_foto_entrenador(numero: int) -> str:
    return f"ENT{numero:05d}.BMP"


def nombre_escudo(numero: int, mascara: bool = False) -> str:
    return f"EQBA{numero:04d}{'_ALPHA' if mascara else ''}.BMP"


# ------------------------------------------------------------------ BMP de 8 bits
@dataclass
class Bmp8:
    ancho: int
    alto: int
    paleta: list[tuple[int, int, int]]
    pixeles: bytes               # de arriba abajo, ancho × alto, sin relleno


def lee_bmp(b: bytes) -> Bmp8:
    if len(b) < 54 or b[:2] != b"BM":
        raise ErrorImagen65("no es un BMP")
    off = struct.unpack_from("<I", b, 10)[0]
    bisize, w, h, _pl, bpp = struct.unpack_from("<IiiHH", b, 14)
    if bisize != 40 or bpp != 8 or not (0 < w <= 2048 and 0 < abs(h) <= 2048):
        raise ErrorImagen65("se esperaba un BMP de 8 bits")
    ncol = struct.unpack_from("<I", b, 46)[0] or 256
    pal = [(b[54 + 4 * i + 2], b[54 + 4 * i + 1], b[54 + 4 * i]) for i in range(min(ncol, 256))
           if 54 + 4 * i + 3 <= len(b)]
    pal += [(0, 0, 0)] * (256 - len(pal))
    st = (w + 3) & ~3
    raw = b[off:off + st * abs(h)].ljust(st * abs(h), b"\x00")
    filas = [raw[i * st:i * st + w] for i in range(abs(h))]
    if h > 0:
        filas.reverse()
    return Bmp8(w, abs(h), pal, b"".join(filas))


def con_pixeles(modelo: bytes, px: bytes) -> bytes:
    """El BMP `modelo` con otros píxeles (de arriba abajo): cabecera, paleta y cola, tal cual."""
    m = lee_bmp(modelo)
    if len(px) != m.ancho * m.alto:
        raise ErrorImagen65("medida distinta de la del modelo")
    off = struct.unpack_from("<I", modelo, 10)[0]
    h = struct.unpack_from("<i", modelo, 22)[0]
    st = (m.ancho + 3) & ~3
    raw = bytearray(modelo[off:off + st * m.alto].ljust(st * m.alto, b"\x00"))   # el relleno de cada fila, tal cual
    for i in range(m.alto):
        fila = m.alto - 1 - i if h > 0 else i
        raw[fila * st:fila * st + m.ancho] = px[i * m.ancho:(i + 1) * m.ancho]
    return modelo[:off] + bytes(raw) + modelo[off + len(raw):]


def a_png(b: bytes, escala: int = 1) -> bytes:
    from PIL import Image
    m = lee_bmp(b)
    im = Image.frombytes("P", (m.ancho, m.alto), m.pixeles)
    im.putpalette([v for c in m.paleta for v in c])
    im = im.convert("RGB")
    if escala > 1:
        im = im.resize((m.ancho * escala, m.alto * escala), Image.NEAREST)
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


# ------------------------------------------------------------------ el contenedor
@dataclass
class Contenedor:
    nombre: str
    datos: bytes
    entradas: dict[str, tuple[int, int, int]]          # NOMBRE -> (posición de la entrada, offset, tamaño)
    cambios: dict[str, bytes] = field(default_factory=dict)

    def tiene(self, n: str) -> bool:
        return n.upper() in self.cambios or n.upper() in self.entradas

    def original(self, n: str) -> bytes | None:
        e = self.entradas.get(n.upper())
        return None if e is None else self.datos[e[1]:e[1] + e[2]]

    def lee(self, n: str) -> bytes | None:
        n = n.upper()
        return self.cambios[n] if n in self.cambios else self.original(n)

    def pon(self, n: str, b: bytes) -> None:
        lee_bmp(b)
        n = n.upper()
        if b == self.original(n):
            self.cambios.pop(n, None)
        else:
            self.cambios[n] = b

    def restaura(self, n: str) -> None:
        self.cambios.pop(n.upper(), None)

    def modelo(self, ancho_alto: tuple[int, int] | None = None, mascara: bool = False) -> bytes:
        """Un miembro corriente del fichero (la medida y el fondo más habituales) para hacer uno nuevo."""
        from collections import Counter
        cuenta: Counter = Counter()
        ejemplo = {}
        for n, (_p, off, tam) in self.entradas.items():
            if n.endswith("_ALPHA.BMP") != mascara:
                continue
            b = self.datos[off:off + tam]
            try:
                m = lee_bmp(b)
            except ErrorImagen65:
                continue
            k = (m.ancho, m.alto, m.pixeles[0])
            cuenta[k] += 1
            ejemplo.setdefault(k, b)
        if not cuenta:
            raise ErrorImagen65(f"{self.nombre}: no hay ningún miembro de modelo")
        claves = [k for k, _ in cuenta.most_common() if ancho_alto is None or k[:2] == ancho_alto] or \
            [cuenta.most_common(1)[0][0]]
        return ejemplo[claves[0]]

    def escribe(self) -> bytes:
        if not self.cambios:
            return self.datos
        d = bytearray(self.datos)
        nuevas = {}
        for n, b in sorted(self.cambios.items()):
            e = self.entradas.get(n)
            if e is None:
                nuevas[n] = b
                continue
            pos, off, tam = e
            if len(b) == tam:
                d[off:off + tam] = b
            else:
                struct.pack_into("<II", d, pos + 26, len(d), len(b))
                d += b
        if nuevas:
            fin = next((p for p, t in IP._index_walk(bytes(d)) if t == 0x05), None)
            if fin is None or bytes(d[fin:fin + 5]) != b"\x05\x00\x00\x00\x00":
                raise ErrorImagen65(f"{self.nombre}: no hay sitio para añadir imágenes")
            seccion = len(d)
            struct.pack_into("<BI", d, fin, 0x04, seccion)
            base = seccion + len(nuevas) * 38 + 5
            idx, blobs = bytearray(), bytearray()
            for n, b in nuevas.items():
                nm = n.encode("latin-1").ljust(20, b"\x00")[:20]
                ent = bytearray(38)
                ent[0] = 0x02
                ent[1:21] = bytes(x ^ k for x, k in zip(nm, IP._KEY))
                struct.pack_into("<III", ent, 26, base + len(blobs), len(b), 1)
                idx += ent
                blobs += b
            d += idx + b"\x05\x00\x00\x00\x00" + blobs
        return bytes(d)


def lee_contenedor(nombre: str, datos: bytes) -> Contenedor:
    ent = {}
    for pos, tag in IP._index_walk(datos):
        if tag != 0x02:
            continue
        off, tam = struct.unpack_from("<II", datos, pos + 26)
        if off + tam <= len(datos):
            ent[IP._entry_name(datos, pos).upper()] = (pos, off, tam)
    if not ent:
        raise ErrorImagen65(f"{nombre}: no es un PKF de imágenes")
    return Contenedor(nombre=nombre.upper(), datos=datos, entradas=ent)


# ------------------------------------------------------------------ de una imagen cualquiera a la del juego
def _cuantiza(rgb, paleta: list, prohibidos=(), tramado: bool = True) -> bytes:
    """Imagen RGB → índices de `paleta` (sin los `prohibidos`)."""
    from PIL import Image
    usables = [i for i in range(256) if i not in prohibidos]
    pal = [paleta[i] for i in usables]
    pimg = Image.new("P", (1, 1))
    pal += [pal[0]] * (256 - len(pal))          # relleno con un color que ya está (y que vuelve a su índice)
    pimg.putpalette([v for c in pal for v in c])
    q = rgb.quantize(palette=pimg, dither=Image.Dither.FLOYDSTEINBERG if tramado else Image.Dither.NONE)
    return bytes(usables[v] if v < len(usables) else usables[0] for v in q.tobytes())


def _cubre(im, ancho: int, alto: int):
    """La imagen recortada al centro para llenar ancho×alto sin deformar."""
    from PIL import Image, ImageOps
    return ImageOps.fit(im, (ancho, alto), Image.LANCZOS, centering=(0.5, 0.3))


def _plano(im, fondo=(0, 0, 0)):
    from PIL import Image
    im = im.convert("RGBA")
    base = Image.new("RGBA", im.size, fondo + (255,))
    base.alpha_composite(im)
    return base.convert("RGB")


def foto(im, fichero: str, modelo: bytes) -> bytes:
    """Foto para `fichero` (uno de FOTOS) con la medida, la paleta y el marco de `modelo`. `im` es la foto ya
    encuadrada para la ficha (proporción 124×182)."""
    m = lee_bmp(modelo)
    im = _plano(im)
    if fichero.upper() in ("MINIFOTO.PKF", "NANOFOTO.PKF"):
        a, b = CARA
        x0, x1 = int(im.width * a), int(im.width * b)
        alto = min(im.height, round((x1 - x0) * m.alto / m.ancho))
        im = im.crop((x0, 0, x1, alto))
    k = MARCO.get(fichero.upper(), 0)
    dentro = _cubre(im, m.ancho - 2 * k, m.alto - 2 * k)
    px = bytearray(m.pixeles)
    q = _cuantiza(dentro, m.paleta)
    w = m.ancho - 2 * k
    for y in range(m.alto - 2 * k):
        px[(y + k) * m.ancho + k:(y + k) * m.ancho + k + w] = q[y * w:(y + 1) * w]
    return con_pixeles(modelo, bytes(px))


def escudo(im, modelo: bytes, modelo_mascara: bytes | None = None) -> tuple[bytes, bytes | None]:
    """Escudo con la medida, la paleta y el color de fondo de `modelo` (el de la esquina), encajado entero y
    centrado; y, si el fichero lleva máscara, la máscara nueva (la forma con el borde difuminado).
    Antes de encajarlo se quitan el aire y el contorno oscuro, y se escala sin halo (`image.prepara_escudo`). Con un lienzo
    de 139×181 con aire el escudo encogía (27-dic-2026)."""
    from PIL import Image, ImageFilter

    from ..codec.image import prepara_escudo, recorta_aire
    m = lee_bmp(modelo)
    fondo = m.pixeles[0]
    im = recorta_aire(im.convert("RGBA"))
    margen = max(1, round(min(m.ancho, m.alto) * 0.06)) if modelo_mascara else 0
    lg = prepara_escudo(im, (m.ancho - 2 * margen, m.alto - 2 * margen))   # sin contorno oscuro ni halo
    lienzo = Image.new("RGBA", (m.ancho, m.alto), (0, 0, 0, 0))
    lienzo.alpha_composite(lg, ((m.ancho - lg.width) // 2, (m.alto - lg.height) // 2))
    forma = [a >= 128 for a in lienzo.getchannel("A").tobytes()]
    rgb = _plano(lienzo, tuple(m.paleta[fondo]))
    q = _cuantiza(rgb, m.paleta, prohibidos=(fondo,), tramado=False)
    px = bytes(q[i] if forma[i] else fondo for i in range(len(forma)))
    if modelo_mascara is None:
        return con_pixeles(modelo, px), None
    mm = lee_bmp(modelo_mascara)
    sombra = Image.frombytes("L", (m.ancho, m.alto), bytes(255 if f else 0 for f in forma))
    r = max(1, round(min(m.ancho, m.alto) / 40))
    sombra = sombra.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.GaussianBlur(r * 1.5))
    sombra = Image.composite(Image.new("L", sombra.size, 255), sombra,
                             Image.frombytes("L", sombra.size, bytes(255 if f else 0 for f in forma)))
    if (mm.ancho, mm.alto) != (m.ancho, m.alto):
        sombra = sombra.resize((mm.ancho, mm.alto))
    # la paleta de la máscara es de grises: el índice es el nivel
    gris = {c[0]: i for i, c in reversed(list(enumerate(mm.paleta))) if c[0] == c[1] == c[2]}
    if not gris:
        raise ErrorImagen65("la máscara del escudo no tiene paleta de grises")
    tabla = [gris[v] if v in gris else gris[min(gris, key=lambda g: abs(g - v))] for v in range(256)]
    return con_pixeles(modelo, px), con_pixeles(modelo_mascara, bytes(tabla[v] for v in sombra.tobytes()))
