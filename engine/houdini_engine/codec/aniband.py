"""Banderas animadas de PCF2000/2001 (`DBDAT\\ANIBAND\\baNNNN.gif`, 80×60).

Lo medido en los ficheros de fábrica (`aniband.pak`, igual byte a byte en 2000 y 2001):

* 72 banderas `BA<puntero de país>.GIF` y un `ALPHA.GIF`. Todas son **GIF89a de 80×60 con
  32 fotogramas** completos (descriptor 0,0,80,60), **una sola paleta global de 256 colores**
  (sin paletas locales), sin transparencia ni método de borrado (GCE a 0), bucle infinito
  (`NETSCAPE2.0`, 0) y código LZW mínimo de 8 bits.
* `ALPHA.GIF` es la **máscara común**: 32 fotogramas en blanco y negro con la silueta de una
  bandera ondeando. `manager.exe` lee las dos rutas (`dbdat\\aniband\\alpha.gif` y
  `dbdat\\aniband\\ba%04u.gif`), y cada bandera de fábrica trae fuera de esa silueta el índice 0
  (negro): el fotograma *k* de la bandera va con el fotograma *k* de la máscara.
* Los retardos de fábrica son 1000, 100 o 50 ms (53, 19 y 1 banderas) y la máscara lleva
  1000 ms, así que el juego no los usa para el ritmo; se conservan igualmente.

Por eso el conversor deja SIEMPRE 32 fotogramas (los de la máscara): un GIF con otro número no
casaría con `ALPHA.GIF`. Lo que se conserva del GIF subido es su animación (los fotogramas se
recomponen con su método de borrado y se reparten en el tiempo según sus retardos), y si el GIF
ya trae justo esos fotogramas, se quedan tal cual con sus retardos. Una imagen quieta se pone a
ondear con la forma de la propia máscara, como las de fábrica.

El GIF se escribe a mano (LZW propio) para que salga con la misma estructura que los de fábrica:
Pillow recorta los fotogramas a la zona que cambia y añade transparencia, y eso no es lo que trae
el juego.
"""
from __future__ import annotations

import struct
from io import BytesIO

from PIL import Image, ImageSequence

ANCHO, ALTO = 80, 60
FOTOGRAMAS = 32           # los de ALPHA.GIF
RETARDO_MS = 100          # el de las banderas de fábrica que ondean más deprisa
_MAX_ENTRADA = 30 * 1024 * 1024
_MAX_FOTOGRAMAS = 1000


# ───────────────────────────── lectura ─────────────────────────────
def _abre(data: bytes) -> Image.Image:
    from .image import guard_image
    if len(data) > _MAX_ENTRADA:
        raise ValueError("imagen demasiado grande (más de 30 MB)")
    return guard_image(Image.open(BytesIO(data)))


def fotogramas_de(data: bytes) -> list[tuple[Image.Image, int]]:
    """[(fotograma RGBA del tamaño lógico, retardo en ms)]. Pillow ya compone cada fotograma
    sobre el anterior respetando su posición y su método de borrado (nada / fondo / anterior)."""
    im = _abre(data)
    n = getattr(im, "n_frames", 1)
    if n > 1 and n * im.size[0] * im.size[1] > 400_000_000:
        raise ValueError("GIF demasiado grande (demasiados fotogramas para su tamaño)")
    out = []
    for i, f in enumerate(ImageSequence.Iterator(im)):
        if i >= _MAX_FOTOGRAMAS:
            break
        dur = f.info.get("duration", im.info.get("duration", 0)) or 0
        cuadro = f.convert("RGBA")
        if n > 1:                 # de un GIF animado solo hacen falta 80×60: se guarda poco más
            cuadro = cuadro.resize((ANCHO * 2, ALTO * 2), Image.LANCZOS)
        out.append((cuadro, int(dur)))
    if not out:
        raise ValueError("imagen sin fotogramas")
    return out


def mascaras_de(alpha_gif: bytes | None) -> list[Image.Image] | None:
    """Fotogramas de `ALPHA.GIF` como máscaras «L» de 80×60 (255 = bandera)."""
    if not alpha_gif:
        return None
    try:
        ms = [f.convert("L").resize((ANCHO, ALTO)).point(lambda v: 255 if v >= 128 else 0)
              for f, _d in fotogramas_de(alpha_gif)]
    except Exception:  # noqa: BLE001
        return None
    return ms or None


# ───────────────────────────── composición ─────────────────────────────
def _sobre_negro(im: Image.Image) -> Image.Image:
    fondo = Image.new("RGB", im.size, (0, 0, 0))
    fondo.paste(im, mask=im.getchannel("A") if im.mode == "RGBA" else None)
    return fondo


def _reparte(fr: list[tuple[Image.Image, int]], n: int) -> list[tuple[Image.Image, int]]:
    """`n` fotogramas a partir de los del GIF: los mismos si ya son `n`; si no, el que toca en
    cada instante según sus retardos (sin retardos, a partes iguales)."""
    if len(fr) == n:
        return fr
    durs = [max(d, 0) for _f, d in fr]
    total = sum(durs)
    if total <= 0:
        return [(fr[i * len(fr) // n][0], RETARDO_MS) for i in range(n)]
    paso = total / n
    out, acum, j = [], 0, 0
    for i in range(n):
        t = i * paso
        while j < len(fr) - 1 and acum + durs[j] <= t:
            acum += durs[j]
            j += 1
        out.append((fr[j][0], max(20, int(round(paso / 10.0)) * 10)))
    return out


def _onda(fuente: Image.Image, mascara: Image.Image) -> Image.Image:
    """Pone la imagen dentro de la silueta de la máscara, columna a columna: cada columna de la
    imagen se estira entre el borde de arriba y el de abajo de la silueta (así ondea igual que
    ella) y se sombrea con la pendiente de ese borde, que es la luz de los pliegues."""
    m = mascara.load()
    cols = []
    for x in range(ANCHO):
        ys = [y for y in range(ALTO) if m[x, y]]
        cols.append((ys[0], ys[-1]) if ys else None)
    xs = [x for x, c in enumerate(cols) if c]
    out = Image.new("RGB", (ANCHO, ALTO), (0, 0, 0))
    if not xs:
        return out
    x0, x1 = xs[0], xs[-1]
    alto_medio = sum(c[1] - c[0] + 1 for c in cols if c) / len(xs)
    src = fuente.convert("RGB").resize((x1 - x0 + 1, max(1, int(round(alto_medio)))), Image.LANCZOS)
    sw, sh = src.size
    s = src.load()
    o = out.load()
    for x in xs:
        top, bot = cols[x]
        izq = cols[x - 1] if x > 0 and cols[x - 1] else cols[x]
        der = cols[x + 1] if x < ANCHO - 1 and cols[x + 1] else cols[x]
        pendiente = (der[0] - izq[0]) / 2.0
        luz = max(0.72, min(1.18, 1.0 - 0.11 * pendiente))
        alto = bot - top + 1
        sx = min(sw - 1, x - x0)
        for y in range(top, bot + 1):
            if not m[x, y]:
                continue
            sy = min(sh - 1, int((y - top) * sh / alto))
            r, g, b = s[sx, sy]
            o[x, y] = (min(255, int(r * luz)), min(255, int(g * luz)), min(255, int(b * luz)))
    return out


def _recorta(im: Image.Image, mascara: Image.Image | None) -> Image.Image:
    rgb = _sobre_negro(im.resize((ANCHO, ALTO), Image.LANCZOS))
    if mascara is not None:
        negro = Image.new("RGB", (ANCHO, ALTO), (0, 0, 0))
        rgb = Image.composite(rgb, negro, mascara)
    return rgb


def aniband_gif(data: bytes, alpha_gif: bytes | None = None) -> bytes:
    """Cualquier imagen → GIF de bandera animada como los de fábrica (80×60, 32 fotogramas).

    * GIF animado: se recompone y cada fotograma se lleva a 80×60; si no trae 32 se reparten en
      el tiempo según sus retardos. Lo que cae fuera de la silueta de `ALPHA.GIF` va a negro.
    * Imagen quieta (o GIF de un fotograma): se pone a ondear con la forma de `ALPHA.GIF`.
    Sin máscara (no se encuentra `ALPHA.GIF`), la imagen entera en los 32 fotogramas."""
    fr = fotogramas_de(data)
    mascaras = mascaras_de(alpha_gif)
    n = len(mascaras) if mascaras else FOTOGRAMAS
    if len(fr) == 1:
        base = _sobre_negro(fr[0][0])
        if mascaras:
            cuadros = [_onda(base, mk) for mk in mascaras]
        else:
            cuadros = [base.resize((ANCHO, ALTO), Image.LANCZOS)] * n
        return escribe_gif(cuadros, [RETARDO_MS] * n)
    sel = _reparte(fr, n)
    cuadros = [_recorta(f, mascaras[i] if mascaras else None) for i, (f, _d) in enumerate(sel)]
    return escribe_gif(cuadros, [d or RETARDO_MS for _f, d in sel])


# ───────────────────────────── escritura ─────────────────────────────
def _paleta_comun(cuadros: list[Image.Image]) -> tuple[list[bytes], bytes]:
    """Una paleta para todos los fotogramas (como los de fábrica) con el índice 0 = negro, el
    fondo de fuera de la silueta. Devuelve (índices de cada fotograma, paleta RGB de 768 B)."""
    w, h = ANCHO, ALTO
    tira = Image.new("RGB", (w, h * len(cuadros)))
    for i, c in enumerate(cuadros):
        tira.paste(c.convert("RGB"), (0, i * h))
    q = tira.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = (q.getpalette() or [])[:255 * 3]
    pal += [0] * (255 * 3 - len(pal))
    datos = q.tobytes()
    rgb = tira.tobytes()
    # índice 0 = negro puro (lo de fuera de la silueta); los demás se corren uno
    sal = bytearray(len(datos))
    for k in range(len(datos)):
        if rgb[3 * k] or rgb[3 * k + 1] or rgb[3 * k + 2]:
            sal[k] = datos[k] + 1
    paleta = bytes([0, 0, 0]) + bytes(pal)
    return [bytes(sal[i * w * h:(i + 1) * w * h]) for i in range(len(cuadros))], paleta


def _lzw(indices: bytes, minimo: int = 8) -> bytes:
    """Compresión LZW de GIF (códigos de ancho variable, de 9 a 12 bits)."""
    clear, fin = 1 << minimo, (1 << minimo) + 1
    salida = bytearray()
    acum = nbits = 0
    ancho = minimo + 1

    def emite(codigo: int) -> None:
        nonlocal acum, nbits
        acum |= codigo << nbits
        nbits += ancho
        while nbits >= 8:
            salida.append(acum & 0xFF)
            acum >>= 8
            nbits -= 8

    tabla = {bytes([i]): i for i in range(clear)}
    siguiente = fin + 1
    emite(clear)
    actual = b""
    for b in indices:
        cand = actual + bytes([b])
        if cand in tabla:
            actual = cand
            continue
        emite(tabla[actual])
        if siguiente < 4096:
            tabla[cand] = siguiente
            siguiente += 1
            if siguiente > (1 << ancho) and ancho < 12:
                ancho += 1
        else:
            emite(clear)
            tabla = {bytes([i]): i for i in range(clear)}
            siguiente = fin + 1
            ancho = minimo + 1
        actual = bytes([b])
    if actual:
        emite(tabla[actual])
    emite(fin)
    if nbits:
        salida.append(acum & 0xFF)
    bloques = bytearray([minimo])
    for i in range(0, len(salida), 255):
        trozo = salida[i:i + 255]
        bloques.append(len(trozo))
        bloques += trozo
    bloques.append(0)
    return bytes(bloques)


def escribe_gif(cuadros: list[Image.Image], retardos_ms: list[int]) -> bytes:
    """GIF89a 80×60 con la estructura de los de fábrica: paleta global de 256, bucle infinito y
    cada fotograma entero (0,0,80,60), sin transparencia ni borrado."""
    indices, paleta = _paleta_comun(cuadros)
    out = bytearray(b"GIF89a")
    out += struct.pack("<HHBBB", ANCHO, ALTO, 0xF7, 0, 0)
    out += paleta
    out += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"
    for idx, ms in zip(indices, retardos_ms):
        cs = max(2, min(65535, int(round((ms or RETARDO_MS) / 10.0))))
        out += b"\x21\xF9\x04\x00" + struct.pack("<H", cs) + b"\x00\x00"
        out += b"\x2C" + struct.pack("<HHHHB", 0, 0, ANCHO, ALTO, 0)
        out += _lzw(idx)
    out += b"\x3B"
    return bytes(out)
