"""Escudos y minifotos convertidos 1:1 como el «Escudero PCF» y el «Fotero PCF» de Mourg5.

Son dos herramientas de la comunidad que convierten un PNG en los BMP del
juego. Lo hacen mejor que nuestro conversor anterior, que sobresaturaba los escudos y a veces
elegía los tres verdes chillones de la paleta de 5.0/6.0 (índices 16, 73 y 129) que Dinamic no
usa nunca: los «puntitos verdes». Se han portado 1:1, con permiso de su autor. Hacen dos pasos:

  1. ImageMagick, con estos argumentos exactos (los mismos aquí, en el mismo orden):
       escudo:   -gravity center -fuzz 15% -fill #101010 -opaque black -background black
                 -alpha remove -alpha off -resize WxH -extent WxH -type palette -compress none
                 -remap palette.bmp BMP3:salida
       minifoto: -gravity south -opaque white -background white -alpha remove -alpha off
                 -resize 32x32 -extent 32x32 -type palette -compress none -remap palette.bmp
  2. Reescribe la paleta del BMP con la del juego y cada píxel con el índice de ese color en
     ella: el mismo color si está, y si no el más cercano (suma de diferencias por canal).

Cuatro cambios, y ninguno más:
  · El FONDO de las fotos: el Fotero pasa el blanco a negro (`-opaque white` sin `-fill`), que en
    el juego es TRANSPARENTE, y la minifoto quedaba con agujeros alrededor de la cara. Ese paso
    se quita: el fondo se queda como llega —el blanco si la foto lo trae,
    o el metal/la imagen que ya se ha compuesto antes—. Además en una foto nunca se usa el
    índice 0, para que el pelo negro no deje agujeros. `original=True` reproduce el Fotero.
  · El negro de los ESCUDOS va a #161616 —el (22,22,22) que el juego pinta como negro visible—
    en vez de #101010. Con #101010 el tramado lo reparte entre ese negro y el índice 0, que es
    TRANSPARENTE, y los escudos negros salían huecos (la J de la Juventus, el murciélago del
    Valencia). Decidido por el usuario. `negro="#101010"` reproduce el original byte a byte.
  · La paleta de destino es la REAL de cada juego. Su `dinamicpalette.bmp` es la de PCF7, y la
    usaba también para 5.0/6.0, que difieren en 19 entradas (medido: los escudos originales de
    5.0/6.0 usan miles de veces las suyas). En 5.0/6.0 se reasigna a la paleta de 5.0/6.0 y se
    le quitan a ImageMagick los tres verdes que Dinamic no usa, igual que los evitaba el
    Escudero al no estar en la de PCF7.
  · (27-dic-2026) Antes de ImageMagick se RECORTA EL AIRE transparente de alrededor del escudo
    (ver `_recorta_aire`): el Escudero no lo hace y los escudos que vienen en un lienzo con aire quedaban más
    pequeños que los de Dinamic. Y se escala ya en Pillow con el alfa, sin halo oscuro, quitando el contorno negro
    dibujado salvo que se pida mantenerlo (ver `_prepara`). `recorta=False` (con
    `negro=NEGRO_ORIGINAL`) reproduce el original byte a byte.

En 2000/2001 NO hay paso 2 (así lo hace el Escudero con 2001, `Version > 99`): allí cada BMP
lleva su propia paleta —medido: en los .pak originales hay decenas distintas, de 145 a 256
colores— y el juego usa la del fichero, así que se deja la que escribe ImageMagick. 2000 guarda
sus imágenes igual y va por el mismo camino (el Escudero no la contempla).

El paso 2 lee la paleta que escribe ImageMagick en vez de suponerla: el Escudero la da por igual
a su `bmp2palette.bmp` (comprobado que lo es con ImageMagick 7.1.1), y leyéndola sale lo mismo
sin depender de esa coincidencia.

La imagen de entrada se normaliza antes a PNG con Pillow: a ImageMagick nunca le llega un fichero
de usuario tal cual (sus decodificadores han tenido fallos graves de seguridad).

ImageMagick: lo reproduce byte a byte la 7.1.1 **Q16 sin HDRI** (medido con la 7.1.1-43 de Debian 13
y con la 7.1.1-47 oficial en Windows, macOS y Linux). Con HDRI o con la 7.1.2 ya no salen iguales, y el
ImageMagick compilado para macOS tampoco si no se le quita una diferencia de Apple en el tramado. Houdini
Desktop lo lleva dentro como LIBRERÍA (7.1.1-47 Q16, ver `magick_lib.py`) y se prefiere; si no está, el
ejecutable `magick` del sistema y, si tampoco, Pillow.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image

from . import magick_lib

_DIR = Path(__file__).resolve().parent.parent / "refdata" / "mou"
NEGRO_ESCUDO = "#161616"          # (22,22,22), índice 135 en las dos paletas
NEGRO_ORIGINAL = "#101010"
# Versión del conversor de escudos: cambia cada vez que un MISMO PNG pasa a dar otro BMP.
#   (sin sufijo) hasta 1.26.1227.1601 · "r2" desde el recorte del aire (27-dic-2026)
#   · "r3" sin halo ni contorno oscuro (27-dic-2026; ver `image.prepara_escudo`)
VERSION_ESCUDO = "r3"

_VERDES_V56 = (16, 73, 129)
# Cada conversión cuesta ~190 ms de CPU en ImageMagick (su cálculo de paleta y tramado, no el
# arranque: medido). Se hacen en paralelo, pero con un TOPE por proceso para que varias descargas
# a la vez no se coman todos los núcleos.
PARALELO = max(1, int(os.environ.get("MOU_PARALELO", "6")))
_TURNOS = threading.BoundedSemaphore(PARALELO)       # los que Dinamic no usa (≤6 píxeles en todos los escudos de 6.0 Oro)


def disponible() -> bool:
    """Hay ImageMagick: la librería incluida en la app (`magick_lib`, preferida) o el ejecutable `magick`.
    Sin ninguno, quien llama usa la conversión propia con Pillow."""
    return magick_lib.carga() is not None or shutil.which("magick") is not None


def _png_seguro(data: bytes) -> bytes:
    from .image import guard_image
    im = guard_image(Image.open(BytesIO(data)))
    im.load()
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA" if ("A" in im.getbands() or "transparency" in im.info) else "RGB")
    out = BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def _tabla_bmp(path: Path) -> list[bytes]:
    d = path.read_bytes()
    return [d[54 + i * 4:58 + i * 4] for i in range(256)]


PALETA_PROPIA = ("pcf2000", "pcf2001")   # cada BMP con su paleta: sin reasignar


@lru_cache(maxsize=None)
def _destino(juego: str) -> tuple[list[bytes], str]:
    """(paleta final del BMP en BGRA, imagen de colores para `-remap`) de cada juego."""
    if juego == "pcf7" or juego in PALETA_PROPIA:
        return _tabla_bmp(_DIR / "dinamicpalette.bmp"), str(_DIR / "palette.bmp")
    from .image import _palette
    pal = _palette()
    tabla = [bytes([pal[i * 3 + 2], pal[i * 3 + 1], pal[i * 3], 0]) for i in range(256)]
    colores = []
    for i in range(256):
        c = (pal[i * 3], pal[i * 3 + 1], pal[i * 3 + 2])
        if i not in _VERDES_V56 and c not in colores:
            colores.append(c)
    im = Image.new("RGB", (16, 16))
    im.putdata((colores + [colores[0]] * 256)[:256])
    ruta = Path(tempfile.gettempdir()) / "houdini_mou_v56_palette.png"
    im.save(ruta, "PNG")
    return tabla, str(ruta)


def _magick(png: bytes, previos: list[str], size: tuple[int, int], remap: str) -> bytes:
    w, h = size
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "in.png"), os.path.join(d, "out.bmp")
        with open(src, "wb") as f:
            f.write(png)
        args = (["png:" + src] + previos +
                ["-resize", f"{w}x{h}", "-extent", f"{w}x{h}", "-type", "palette",
                 "-compress", "none", "-remap", remap, "BMP3:" + dst])
        lib = magick_lib.carga()
        with _TURNOS:
            # la librería ejecuta la MISMA orden que el ejecutable (MagickImageCommand): mismo BMP byte a byte
            if lib is not None:
                try:
                    lib.orden(args)
                except RuntimeError:
                    if not shutil.which("magick"):
                        raise
                    subprocess.run(["magick"] + args, check=True, timeout=60, capture_output=True)
            else:
                subprocess.run(["magick"] + args, check=True, timeout=60, capture_output=True)
        with open(dst, "rb") as f:
            return f.read()


def _reasigna(bmp: bytes, tabla: list[bytes], evitar=()) -> bytes:
    """`ImageUtils.Remap` del Escudero: paleta del juego en la cabecera y cada píxel a su índice."""
    d = bytearray(bmp)
    ncol = int.from_bytes(d[46:50], "little") or 256
    inicio = int.from_bytes(d[10:14], "little")
    salida = [bytes(d[54 + i * 4:58 + i * 4]) for i in range(min(ncol, 256))]
    posibles = [i for i in range(256) if i not in evitar]
    exacto = {}
    for i in posibles:
        exacto.setdefault(tabla[i], i)

    # Sin el índice 0 (fotos), el NEGRO puro que deja ImageMagick se iba al «más cercano» por
    # suma de canales: el verde (0,30,0) del índice 27 (a 30) antes que el gris (22,22,22) del 135
    # (a 66). Fondos oscuros y pelo negro salían verdes en la minifoto. El
    # Fotero original no lo veía porque usaba el 0. Ese negro va al 135, el negro visible del juego.
    negro = tabla[0] if 0 in evitar and len(tabla) > 135 and tabla[135][:3] == bytes((22, 22, 22)) else None

    def indice(c: bytes) -> int:
        if negro is not None and c[:3] == negro[:3]:
            return 135
        if c in exacto:
            return exacto[c]
        return min(posibles, key=lambda i: sum(abs(c[k] - tabla[i][k]) for k in range(4)))
    lut = [indice(c) for c in salida] + [0] * (256 - len(salida))
    pos = 54
    for c in tabla:
        d[pos:pos + 4] = c
        pos += 4
    for p in range(inicio, len(d)):
        d[p] = lut[d[p]]
    return bytes(d)


def _color_borde(png: bytes) -> str:
    """Color medio de las columnas de los lados (mitad de arriba, donde está el fondo)."""
    im = Image.open(BytesIO(png)).convert("RGB")
    w, h = im.size
    px = [im.getpixel((x, y)) for x in (0, w - 1) for y in range(0, max(1, h // 2), max(1, h // 40))]
    r, g, b = (sum(c[i] for c in px) // len(px) for i in range(3))
    return f"#{r:02X}{g:02X}{b:02X}"


def _recorta_aire(png: bytes) -> bytes:
    """Recorta el AIRE transparente de alrededor del escudo: se queda la caja de lo opaco (alfa ≥ 128,
    el mismo corte que el conversor propio, `image.to_game_bmp` con `encaja`). Sin alfa, sin nada que
    recortar o del todo transparente → los mismos bytes.

    Por qué (27-dic-2026: los escudos importados salían más pequeños que los
    del juego): muchos escudos de internet vienen en un lienzo de 139×181 con aire alrededor —el del Atlético
    ocupa 102×130 de ese lienzo— y el Escudero encaja el LIENZO entero (`-resize WxH -extent WxH`), así
    que el escudo encogía. Los de Dinamic llenan su caja. Con Pillow ya se recortaba; con el Escudero
    no. Lo semitransparente de dentro de la caja (el antialias del borde) se queda; lo de fuera es
    alfa < 128, que ImageMagick aplanaría sobre negro, y el resto del Escudero sigue igual."""
    im = Image.open(BytesIO(png))
    if "A" not in im.getbands() and "transparency" not in im.info:
        return png
    im = im.convert("RGBA")
    caja = im.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox()
    if not caja or caja == (0, 0) + im.size:
        return png
    out = BytesIO()
    im.crop(caja).save(out, "PNG")
    return out.getvalue()


def _prepara(png: bytes, size: tuple[int, int], contorno: bool | None) -> bytes:
    """Fuera el aire y el contorno oscuro, y ESCALADO YA con el alfa en Pillow (`image.prepara_escudo`).

    El Escudero aplana el alfa sobre negro (`-background black -alpha remove`) ANTES de `-resize`: el borde
    suavizado se mezclaba con negro y salía un punteado oscuro alrededor (el Real Madrid y el Leverkusen,
    27-dic-2026). Escalando antes con el alfa premultiplicado y dejándolo binario, ImageMagick recibe la
    imagen ya del tamaño final (su `-resize` no la vuelve a tocar) y el resto del Escudero sigue igual: el
    negro #161616, las paletas y el remap. Sin alfa (JPG, PNG opaco) → los mismos bytes."""
    im = Image.open(BytesIO(png))
    if "A" not in im.getbands() and "transparency" not in im.info:
        return png
    from .image import prepara_escudo
    out = BytesIO()
    prepara_escudo(im, size, contorno).save(out, "PNG")
    return out.getvalue()


def escudo(data: bytes, size: tuple[int, int], juego: str = "v56",
           negro: str = NEGRO_ESCUDO, recorta: bool = True, contorno: bool | None = None) -> bytes:
    """Escudo del Escudero PCF (NANOESC 24×32, MINIESC 48×64… o el tamaño que se pida).

    Orden: `_png_seguro` primero (a nada le llega el fichero del usuario tal cual), luego los huecos
    (`rellena_huecos_escudo` distingue hueco de fondo rellenando desde el borde, así que necesita el
    aire de alrededor: es el mismo orden que el conversor con Pillow) y al final `_prepara`: aire,
    contorno (`contorno=None` = la opción global «Mantener el contorno») y escalado sin halo.
    El margen de la sombra (MINIESC 3, NANOESC 2) no es cosa de esta función: quien llama pide una
    `size` ya sin ese margen y lo añade después (`image._con_sombra`)."""
    tabla, remap = _destino(juego)
    from .image import rellena_huecos_escudo       # sin huecos transparentes por dentro
    png = rellena_huecos_escudo(_png_seguro(data))
    if recorta:                                     # aire, contorno y halo (ver `_prepara`)
        png = _prepara(png, size, contorno)
    bmp = _magick(png,
                  ["-gravity", "center", "-fuzz", "15%", "-fill", negro, "-opaque", "black",
                   "-background", "black", "-alpha", "remove", "-alpha", "off"], size, remap)
    if juego not in PALETA_PROPIA:
        bmp = _reasigna(bmp, tabla, _VERDES_V56 if juego != "pcf7" else ())
    return _tapa_huecos(bmp) if recorta else bmp


def _tapa_huecos(bmp: bytes) -> bytes:
    """Índice 0 (transparente) que no toca el fondo de fuera = hueco por dentro → el negro visible.

    Con el escudo ya escalado en Pillow, algún píxel muy oscuro del interior (la línea negra entre el amarillo y
    el azul del Barça) queda fuera del `-fuzz 15%` y acaba en el negro (0,0,0) del índice 0: un agujero de 1 px. Los huecos de
    verdad ya se rellenaron antes (`rellena_huecos_escudo`), así que todo hueco aquí es un resto."""
    d = bytearray(bmp)
    inicio = int.from_bytes(d[10:14], "little")
    w = int.from_bytes(d[18:22], "little", signed=True)
    h = abs(int.from_bytes(d[22:26], "little", signed=True))
    if int.from_bytes(d[28:30], "little") != 8 or w <= 0 or h <= 0:
        return bmp
    ncol = int.from_bytes(d[46:50], "little") or 256
    pal = [tuple(d[54 + i * 4:57 + i * 4][::-1]) for i in range(min(ncol, 256))]
    fila = (w + 3) // 4 * 4
    cero = bytearray(1 if d[inicio + y * fila + x] == 0 else 0 for y in range(h) for x in range(w))
    fuera = bytearray(w * h)
    pila = [i for i in range(w * h) if cero[i] and (i % w in (0, w - 1) or i // w in (0, h - 1))]
    for i in pila:
        fuera[i] = 1
    while pila:
        i = pila.pop()
        x, y = i % w, i // w
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            j = b * w + a
            if 0 <= a < w and 0 <= b < h and cero[j] and not fuera[j]:
                fuera[j] = 1
                pila.append(j)
    huecos = [i for i in range(w * h) if cero[i] and not fuera[i]]
    if not huecos:
        return bmp
    negro = min(range(1, len(pal)), key=lambda k: sum(abs(pal[k][c] - 22) for c in range(3)))
    for i in huecos:
        d[inicio + (i // w) * fila + i % w] = negro
    return bytes(d)


def foto_fdi(data: bytes, size: tuple[int, int] = (32, 32)) -> dict:
    """La misma foto para PCF7 y para 2000/2001 con UNA sola pasada de ImageMagick: las dos usan
    el mismo comando y la de PCF7 solo cambia después, al reasignar la paleta. Idéntico a llamar
    a `foto` dos veces, a mitad de coste (lo usa el precalentado)."""
    tabla, remap = _destino("pcf7")
    png = _png_seguro(data)
    bmp = _magick(png, ["-gravity", "south", "-background", _color_borde(png),
                        "-alpha", "remove", "-alpha", "off"], size, remap)
    return {"pcf2000": bmp, "pcf2001": bmp, "pcf7": _reasigna(bmp, tabla, (0,))}


def foto(data: bytes, size: tuple[int, int] = (32, 32), juego: str = "v56",
         original: bool = False) -> bytes:
    """Foto del Fotero PCF (minifoto 32×32, o el tamaño que se pida)."""
    tabla, remap = _destino(juego)
    png = _png_seguro(data)
    # Lo que sobra al encajar la ficha (vertical) en la minifoto (cuadrada) el Fotero lo rellena
    # de blanco: con fondo metal o imagen propia salían dos franjas blancas a los lados. Se
    # rellena con el color del borde de la propia foto (con fondo blanco sigue siendo blanco).
    relleno = "white" if original else _color_borde(png)
    previos = ["-gravity", "south"] + (["-opaque", "white"] if original else []) + \
        ["-background", relleno]
    bmp = _magick(png, previos + ["-alpha", "remove", "-alpha", "off"], size, remap)
    if juego in PALETA_PROPIA:
        return bmp
    # en una foto nada es transparente: el negro del pelo no puede caer en el índice 0
    sin_cero = () if original else (0,)
    return _reasigna(bmp, tabla, (_VERDES_V56 if juego != "pcf7" else ()) + sin_cero)
