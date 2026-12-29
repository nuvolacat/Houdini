"""Banderas dibujadas por Houdini (gráficos propios: nada copiado de ningún sitio), para los países que entran en los
juegos y no traen la suya. Son banderas nacionales en sus proporciones y colores oficiales, con los emblemas
simplificados: en el juego se ven a 30×20, 14×10 y 80×60.

`png(clave)` → PNG 600×400 o None. Las claves son nombres de país en minúsculas («serbia», «kosovo»…)."""
from __future__ import annotations

import io
import math

from PIL import Image, ImageDraw

W, H = 600, 400


def _lienzo(color) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (W * 2, H * 2), color)            # al doble y reducida: bordes suaves
    return im, ImageDraw.Draw(im)


def _png(im: Image.Image) -> bytes:
    out = io.BytesIO()
    im.resize((W, H), Image.LANCZOS).save(out, "PNG")
    return out.getvalue()


def _estrella(d, cx, cy, r, color) -> None:
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.382
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def serbia() -> bytes:
    """Bandera nacional de Serbia (la tricolor sin escudo, oficial como bandera nacional): rojo, azul y blanco."""
    im, d = _lienzo((255, 255, 255))
    d.rectangle([0, 0, W * 2, H * 2 / 3], fill=(198, 54, 60))
    d.rectangle([0, H * 2 / 3, W * 2, H * 4 / 3], fill=(12, 64, 118))
    return _png(im)


def montenegro() -> bytes:
    """Rojo con orla dorada y el águila bicéfala dorada en el centro (simplificada)."""
    oro, rojo = (211, 174, 59), (196, 3, 8)
    im, d = _lienzo(oro)
    b = H * 2 / 20
    d.rectangle([b, b, W * 2 - b, H * 2 - b], fill=rojo)
    cx, cy = W, H
    # alas
    for s in (-1, 1):
        d.polygon([(cx, cy - 40), (cx + s * 250, cy - 230), (cx + s * 300, cy - 120), (cx + s * 230, cy + 20),
                   (cx + s * 150, cy + 60), (cx, cy + 40)], fill=oro)
    # cuerpo, cola y cabezas con corona
    d.ellipse([cx - 80, cy - 150, cx + 80, cy + 130], fill=oro)
    d.polygon([(cx - 90, cy + 110), (cx + 90, cy + 110), (cx + 130, cy + 240), (cx - 130, cy + 240)], fill=oro)
    for s in (-1, 1):
        d.ellipse([cx + s * 95 - 45, cy - 260, cx + s * 95 + 45, cy - 170], fill=oro)
        d.polygon([(cx + s * 135, cy - 225), (cx + s * 185, cy - 205), (cx + s * 135, cy - 190)], fill=oro)
    d.polygon([(cx - 70, cy - 300), (cx + 70, cy - 300), (cx + 55, cy - 230), (cx - 55, cy - 230)], fill=oro)
    # escudo rojo con el león, en el pecho
    d.rounded_rectangle([cx - 55, cy - 60, cx + 55, cy + 70], 25, fill=rojo)
    d.rectangle([cx - 35, cy - 20, cx + 35, cy + 35], fill=oro)
    return _png(im)


# contorno aproximado de Kosovo (longitud, latitud)
_KOSOVO = [(20.80, 43.27), (21.20, 43.10), (21.60, 42.95), (21.78, 42.70), (21.55, 42.25), (21.20, 42.20),
           (20.75, 41.86), (20.55, 42.10), (20.25, 42.30), (20.07, 42.55), (20.35, 42.82), (20.55, 43.00)]


def kosovo() -> bytes:
    """Azul, el mapa del país en dorado y seis estrellas blancas en arco encima."""
    im, d = _lienzo((36, 74, 165))
    lon0, lon1 = min(p[0] for p in _KOSOVO), max(p[0] for p in _KOSOVO)
    lat0, lat1 = min(p[1] for p in _KOSOVO), max(p[1] for p in _KOSOVO)
    alto = H * 2 * 0.52
    esc = alto / (lat1 - lat0)
    ancho = (lon1 - lon0) * esc * math.cos(math.radians(42.6))
    x0, y0 = W - ancho / 2, H * 2 * 0.40
    pts = [(x0 + (lo - lon0) * esc * math.cos(math.radians(42.6)), y0 + (lat1 - la) * esc) for lo, la in _KOSOVO]
    d.polygon(pts, fill=(208, 166, 80))
    for i in range(6):
        a = math.radians(-150 + i * 24)
        _estrella(d, W + 330 * math.cos(a), H * 2 * 0.62 + 330 * math.sin(a), 48, (255, 255, 255))
    return _png(im)


def kazajistan() -> bytes:
    """Azul celeste con el sol dorado, el águila debajo y la franja de ornamento junto al asta (simplificados)."""
    oro = (254, 197, 12)
    im, d = _lienzo((0, 175, 202))
    cx, cy = W + 40, H - 90
    for i in range(32):
        a = i * math.pi / 16
        d.polygon([(cx + 120 * math.cos(a - 0.05), cy + 120 * math.sin(a - 0.05)),
                   (cx + 190 * math.cos(a), cy + 190 * math.sin(a)),
                   (cx + 120 * math.cos(a + 0.05), cy + 120 * math.sin(a + 0.05))], fill=oro)
    d.ellipse([cx - 110, cy - 110, cx + 110, cy + 110], fill=oro)
    # águila: alas abiertas en arco bajo el sol
    for s in (-1, 1):
        d.polygon([(cx, cy + 200), (cx + s * 120, cy + 170), (cx + s * 330, cy + 120), (cx + s * 300, cy + 190),
                   (cx + s * 160, cy + 250), (cx, cy + 260)], fill=oro)
    d.polygon([(cx - 30, cy + 250), (cx + 30, cy + 250), (cx + 50, cy + 320), (cx - 50, cy + 320)], fill=oro)
    # ornamento: franja vertical junto al asta con rombos y volutas simplificados
    x = 70
    for k in range(10):
        y = 40 + k * 76
        d.polygon([(x + 40, y), (x + 80, y + 38), (x + 40, y + 76), (x, y + 38)], outline=oro, width=12)
        d.arc([x - 10, y + 10, x + 30, y + 66], 90, 270, fill=oro, width=10)
        d.arc([x + 50, y + 10, x + 90, y + 66], 270, 90, fill=oro, width=10)
    return _png(im)


DIBUJOS = {"serbia": serbia, "montenegro": montenegro, "kosovo": kosovo, "kazajistan": kazajistan}


def tiene(clave: str) -> bool:
    return clave in DIBUJOS


def png(clave: str) -> bytes | None:
    f = DIBUJOS.get(clave)
    return f() if f else None
