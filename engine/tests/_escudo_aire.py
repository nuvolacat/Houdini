"""Escudos de prueba con y sin aire transparente (los usan los test_recorte_aire_*)."""
from io import BytesIO

from PIL import Image

AIRE_TM = (19, 26, 18, 25)          # el Atlético importado: 102×130 dentro de un lienzo de 139×181


def escudo_im(w=102, h=130, aire=(0, 0, 0, 0), color=(200, 30, 30)):
    i, a, d, b = aire
    lienzo = Image.new("RGBA", (w + i + d, h + a + b), (0, 0, 0, 0))
    dib = Image.new("RGBA", (w, h), color + (255,))
    dib.paste((250, 250, 250, 255), (w // 4, h // 4, 3 * w // 4, 3 * h // 4))
    dib.paste((20, 40, 160, 255), (w // 3, h // 3, 2 * w // 3, 2 * h // 3))
    lienzo.paste(dib, (i, a))
    return lienzo


def escudo_png(*a, **k) -> bytes:
    buf = BytesIO()
    escudo_im(*a, **k).save(buf, "PNG")
    return buf.getvalue()


