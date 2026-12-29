"""Escudos sin HALO ni CONTORNO oscuro (27-dic-2026; ver `codec/image.py`, `prepara_escudo`).

· Halo: el borde suavizado ya no se mezcla con negro al escalar. Ningún píxel del borde del escudo convertido
  puede salir mucho más oscuro que el color del escudo de origen (antes salía un punteado casi negro).
· Contorno: el anillo negro dibujado alrededor se quita por defecto como región conectada desde fuera, entero y
  sin restos; si no está claro (un trazo de diseño largo pegado, quedarían islas) se queda ENTERO. Con
  «Mantener el contorno» se queda siempre."""
from io import BytesIO

import pytest

Image = pytest.importorskip("PIL.Image")
from PIL import ImageDraw  # noqa: E402

from houdini_engine.codec import image as IMG  # noqa: E402
from houdini_engine.codec import mou  # noqa: E402

AMARILLO = (235, 205, 40)          # claro: cualquier mezcla con negro se nota


def _suave(color=AMARILLO, aire=20):
    """Escudo redondeado con el borde suavizado (alfa intermedio) y los transparentes NEGROS (como muchos de internet)."""
    g = Image.new("RGBA", (800, 1000), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((aire * 4, aire * 4, 800 - aire * 4, 1000 - aire * 4), 160, fill=color + (255,))
    return g.resize((200, 250), Image.LANCZOS)


def _con_anillo(asta=True):
    """Escudo amarillo con un anillo negro de 2 px y, si `asta`, un asta fina (5 px) negra con el alma amarilla."""
    im = Image.new("RGBA", (200, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((30, 60, 170, 240), fill=(0, 0, 0, 255))
    d.ellipse((32, 62, 168, 238), fill=AMARILLO + (255,))
    if asta:
        d.rectangle((98, 5, 102, 62), fill=(0, 0, 0, 255))      # asta: 5 px, negra por fuera…
        d.rectangle((100, 5, 100, 62), fill=AMARILLO + (255,))  # …con el alma amarilla
    return im


def _png(im):
    b = BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def _bordes(rgba):
    """Colores de los píxeles opacos que tocan algo transparente (o el borde del lienzo)."""
    w, h = rgba.size
    px = rgba.load()
    out = []
    for y in range(h):
        for x in range(w):
            if px[x, y][3] < 128:
                continue
            if any(not (0 <= x + dx < w and 0 <= y + dy < h) or px[x + dx, y + dy][3] < 128
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.append(px[x, y][:3])
    return out


def _de_bmp(bmp):
    im = Image.open(BytesIO(bmp))
    im.load()
    rgba = im.convert("RGBA")
    rgba.putalpha(Image.frombytes("L", im.size, bytes(0 if v == 0 else 255 for v in im.tobytes())))
    return rgba


def _oscuros(colores, ref=AMARILLO):
    return sum(1 for c in colores if sum(c) < 0.6 * sum(ref))


@pytest.mark.skipif(not mou.disponible(), reason="sin ImageMagick")
@pytest.mark.parametrize("juego", ["v56", "pcf7", "pcf2001"])
@pytest.mark.parametrize("tam", [(45, 61), (22, 30), (164, 196)])
def test_escudero_sin_halo(juego, tam):
    png = _png(_suave())
    antes = _oscuros(_bordes(_de_bmp(mou.escudo(png, tam, juego, recorta=False))))
    ahora = _bordes(_de_bmp(mou.escudo(png, tam, juego)))
    assert antes > 0                                   # el Escudero tal cual deja borde oscuro
    assert _oscuros(ahora) == 0, juego


def test_conversores_propios_sin_halo():
    from houdini_engine.codec import pcf4_image as P4
    from houdini_engine.formats import pcf3_dgf as DGF
    from houdini_engine.formats import pcf4_emp as EMP
    png = _png(_suave())
    # PCF4 MINIESC (fondo blanco = índice 15)
    rgb, w, h = P4.decode("MINIESC", P4.encode_bitplane_fixed(png, P4.PALETA_MINIESC, 48, 64, keep_aspect=True,
                                                              recorta_aire=True))
    im = Image.frombytes("RGB", (w, h), rgb).convert("RGBA")
    im.putalpha(Image.frombytes("L", (w, h), bytes(0 if p == (255, 255, 255) else 255
                                                   for p in Image.frombytes("RGB", (w, h), rgb).getdata())))
    assert _oscuros(_bordes(im)) == 0
    # PCF3 escudo 48×64 (sin contar su sombra gris)
    im = Image.open(BytesIO(DGF.escudo_encajado(png, 48, 64, 2)))
    assert _oscuros(_bordes(im)) == 0
    # EMP del simulador de PCF4: el escudo (sin su sombra verde)
    esc, _sombra, _pos = EMP.coloca_escudo(_suave(), 52, 65)
    assert _oscuros(_bordes(esc)) == 0
    assert set(esc.getchannel("A").getdata()) <= {0, 255}            # alfa binario


def test_basket_sin_halo():
    from houdini_engine.formats import pcbasket45_imagenes as PI
    pal = [(0, 0, 0)] + [AMARILLO] + [(i, i, i) for i in range(2, 256)]
    px = PI.escudo_partido(_suave(), 44, 46, pal, list(range(1, 16)))
    im = Image.new("RGBA", (44, 46))
    im.putdata([pal[v] + (255 if v else 0,) for v in px])
    assert _oscuros(_bordes(im)) == 0


def _opacos_oscuros_en_borde(im):
    return _oscuros(_bordes(im))


def _islas(im):
    """Grupos opacos (8-vecinos) aparte del mayor."""
    w, h = im.size
    a = im.getchannel("A").load()
    vistos, grupos = set(), []
    for y in range(h):
        for x in range(w):
            if a[x, y] >= 128 and (x, y) not in vistos:
                vistos.add((x, y))
                pila, n = [(x, y)], 0
                while pila:
                    cx, cy = pila.pop()
                    n += 1
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            q = (cx + dx, cy + dy)
                            if 0 <= q[0] < w and 0 <= q[1] < h and q not in vistos and a[q] >= 128:
                                vistos.add(q)
                                pila.append(q)
                grupos.append(n)
    return len(grupos) - 1


def test_quita_el_anillo_entero_con_sus_puntas():
    """Anillo negro con puntas (como el del Barça): se va todo, sin un resto negro en el borde ni islas."""
    im = _con_anillo(asta=False)
    d = ImageDraw.Draw(im)
    for x0 in (28, 166):                                   # dos puntas negras a los lados, dentro del tope
        d.rectangle((x0, 148, x0 + 4, 152), fill=(0, 0, 0, 255))
    sin = IMG.quita_contorno(im)
    assert sin.tobytes() != im.tobytes()
    assert _opacos_oscuros_en_borde(sin) == 0
    assert _islas(sin) == 0
    assert sin.getpixel((100, 150)) == AMARILLO + (255,)


def test_trazo_que_entra_en_el_diseno_indeciso_se_mantiene():
    """Un trazo negro de diseño unido al anillo que se mete hacia dentro más que el tope (unas letras, las
    costuras del balón, las rayas de la Juventus): quitarlo sería comerse el diseño y dejarlo cortaría el
    anillo a medias → el contorno se queda ENTERO."""
    im = _con_anillo(asta=False)
    ImageDraw.Draw(im).rectangle((97, 62, 103, 140), fill=(0, 0, 0, 255))
    assert IMG.quita_contorno(im).tobytes() == im.tobytes()


def test_trazo_fino_por_fuera_se_va_entero():
    """El perfil negro de un asta que sale del escudo toca el fondo de fuera en toda su longitud: es contorno y
    se va entero (queda el alma de color), nunca a trozos."""
    im = _con_anillo(asta=True)
    sin = IMG.quita_contorno(im)
    assert sin.tobytes() != im.tobytes()
    assert _opacos_oscuros_en_borde(sin) == 0 and _islas(sin) == 0
    assert all(sin.getpixel((100, y)) == AMARILLO + (255,) for y in range(6, 60))


def test_quedarian_islas_indeciso_se_mantiene():
    """Si al quitar el anillo un trozo de color queda suelto (solo lo unía el negro), se mantiene entero."""
    im = _con_anillo(asta=False)
    d = ImageDraw.Draw(im)
    d.rectangle((96, 52, 104, 61), fill=(0, 0, 0, 255))   # un saliente negro fino sobre el anillo…
    d.rectangle((99, 54, 101, 56), fill=AMARILLO + (255,))  # …con un punto amarillo dentro
    assert IMG.quita_contorno(im).tobytes() == im.tobytes()


def test_diseno_negro_interior_no_se_toca():
    """Lo negro que no toca el anillo (letras, costuras) se queda tal cual."""
    im = _con_anillo(asta=False)
    ImageDraw.Draw(im).rectangle((80, 140, 120, 150), fill=(0, 0, 0, 255))
    sin = IMG.quita_contorno(im)
    assert sin.getpixel((100, 145)) == (0, 0, 0, 255)
    assert _opacos_oscuros_en_borde(sin) == 0


@pytest.mark.skipif(not mou.disponible(), reason="sin ImageMagick")
@pytest.mark.parametrize("tam,juego", [((45, 61), "v56"), ((164, 174), "pcf7")])
def test_escudero_sin_restos_ni_huecos(tam, juego):
    """Del anillo con puntas, en el BMP del juego: ni un píxel oscuro en el borde ni huecos por dentro."""
    im = _con_anillo(asta=False)
    d = ImageDraw.Draw(im)
    for x0 in (28, 166):
        d.rectangle((x0, 148, x0 + 4, 152), fill=(0, 0, 0, 255))
    rgba = _de_bmp(mou.escudo(_png(im), tam, juego, contorno=False))
    assert sum(1 for c in _bordes(rgba) if max(c) < 70) == 0
    assert _islas(rgba) == 0
    a = rgba.getchannel("A")
    hueco = Image.new("L", (a.width + 2, a.height + 2), 255)
    hueco.paste(a.point(lambda v: 255 if v < 128 else 0), (1, 1))
    ImageDraw.floodfill(hueco, (0, 0), 128)
    assert hueco.histogram()[255] == 0


def test_sin_anillo_no_toca_nada():
    """Un escudo con el borde de color (o azul marino, como el Atlético) se queda igual."""
    im = Image.new("RGBA", (120, 150), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle((10, 10, 110, 140), fill=(3, 24, 112, 255))
    ImageDraw.Draw(im).rectangle((14, 14, 106, 136), fill=AMARILLO + (255,))
    assert IMG.quita_contorno(im).tobytes() == im.tobytes()


def test_mantener_contorno(monkeypatch):
    im = _con_anillo(asta=False)
    caja = (45, 61)
    con = IMG.prepara_escudo(im, caja, contorno=True)
    sin = IMG.prepara_escudo(im, caja, contorno=False)
    assert _oscuros(_bordes(con)) > 0.5 * len(_bordes(con))
    assert _oscuros(_bordes(sin)) == 0
    # la opción global: por defecto se quita; marcada, se mantiene
    assert IMG.mantener_contorno() is False
    assert IMG.prepara_escudo(im, caja).tobytes() == sin.tobytes()
    monkeypatch.setattr(IMG, "_MANTENER_CONTORNO", [True])
    assert IMG.prepara_escudo(im, caja).tobytes() == con.tobytes()
