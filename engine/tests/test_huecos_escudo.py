"""Escudos con huecos transparentes POR DENTRO (foro, el Málaga importado): el hueco se
pinta de blanco y el fondo de fuera sigue siendo el índice 0 (transparente en el juego)."""
from io import BytesIO

from PIL import Image, ImageDraw

from houdini_engine.codec import image as I


def _escudo_con_hueco() -> bytes:
    im = Image.new("RGBA", (60, 80), (0, 0, 0, 0))            # fondo transparente
    d = ImageDraw.Draw(im)
    d.rectangle((5, 5, 54, 74), fill=(20, 60, 200, 255))      # escudo azul opaco
    d.rectangle((20, 20, 39, 59), fill=(0, 0, 0, 0))          # franja «blanca» que TM deja transparente
    out = BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def test_hueco_interior_blanco_y_fondo_transparente():
    im = Image.open(BytesIO(I.rellena_huecos_escudo(_escudo_con_hueco()))).convert("RGBA")
    assert im.getpixel((30, 40)) == (255, 255, 255, 255)
    assert im.getpixel((1, 1))[3] == 0


def test_en_el_bmp_del_juego_el_hueco_no_es_indice_0():
    bmp = Image.open(BytesIO(I.to_game_bmp(_escudo_con_hueco(), (48, 64), flat=True, encaja=True)))
    assert bmp.getpixel((24, 32)) != 0          # centro de la franja: visible
    assert bmp.getpixel((0, 0)) == 0            # esquina: transparente


def test_sin_huecos_no_cambia():
    im = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle((2, 2, 7, 7), fill=(255, 0, 0, 255))
    out = BytesIO(); im.save(out, "PNG")
    assert I.rellena_huecos_escudo(out.getvalue()) == out.getvalue()


def _escudo_con_espada() -> bytes:
    """Como el Real Valladolid importado: la franja blanca del escudo es transparente y una espada
    casi blanca (SEMITRANSPARENTE, alfa 80) cruza el escudo de lado a lado hasta el borde de la imagen. Con
    el corte en alfa 128 la franja salía al fondo por la espada y el escudo quedaba con la franja vacía."""
    im = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((15, 5, 64, 74), fill=(110, 20, 140, 255))   # escudo violeta opaco
    d.rectangle((30, 15, 49, 64), fill=(0, 0, 0, 0))          # franja «blanca» transparente
    d.rectangle((0, 38, 79, 41), fill=(234, 234, 234, 80))    # espada: de borde a borde, alfa 80
    out = BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def test_franja_cerrada_por_linea_semitransparente():
    im = Image.open(BytesIO(I.rellena_huecos_escudo(_escudo_con_espada()))).convert("RGBA")
    assert im.getpixel((40, 25)) == (255, 255, 255, 255)     # franja, encima de la espada
    assert im.getpixel((40, 55)) == (255, 255, 255, 255)     # franja, debajo
    assert im.getpixel((2, 2))[3] == 0                        # fondo de fuera, intacto
    assert im.getpixel((5, 39)) == (234, 234, 234, 80)        # la espada fuera del escudo no se toca


def test_franja_cerrada_por_linea_semitransparente_en_el_bmp():
    bmp = Image.open(BytesIO(I.to_game_bmp(_escudo_con_espada(), (48, 64), flat=True, encaja=True)))
    assert bmp.getpixel((24, 16)) != 0          # franja: visible, no índice 0
    assert bmp.getpixel((0, 0)) == 0            # esquina: transparente
