"""PC Basket 6.0 y 6.5 (`formats.pcbasket65_imagenes`): los PKF de fotos y escudos de DBDAT se leen enteros, sin
cambios salen idénticos byte a byte, y una foto o un escudo importados se releen con la medida, la paleta, el marco
y la máscara de los del juego. Un miembro nuevo (un jugador sin foto) va en una sección de índice nueva.

Necesita los PKF del CD en `gamedata/PCB6/DBDAT` (y `PCB60` para 6.0); sin ellos se salta."""
import io
import os
import struct
from pathlib import Path

import pytest

from houdini_engine.formats import imagenes_pkf
from houdini_engine.formats import pcbasket65_imagenes as I

RAIZ = Path(__file__).resolve().parents[2]
GD = Path(os.environ.get("HOUDINI_GAMEDATA") or RAIZ / "gamedata")
# (miembros, medida habitual) de cada fichero en 6.5 y 6.0
FABRICA = {
    "PCB6": {"BIGFOTO.PKF": (221, (124, 182)), "MEDFOTO.PKF": (202, (60, 88)), "MINIFOTO.PKF": (236, (36, 40)),
             "NANOFOTO.PKF": (236, (24, 26)), "3DESC.PKF": (350, (120, 120)), "MINIESC.PKF": (350, (54, 70)),
             "NANOESC.PKF": (219, (30, 30)), "RIDIESC.PKF": (218, (18, 18))},
}


def _dir(v):
    d = GD / v / "DBDAT"
    if not all((d / f).is_file() for f in I.FICHEROS):
        pytest.skip(f"sin los PKF de imágenes en gamedata/{v}")
    return d


def _png(rgba=True) -> object:
    from PIL import Image, ImageDraw
    im = Image.new("RGBA" if rgba else "RGB", (300, 420), (0, 0, 0, 0) if rgba else (20, 60, 160))
    d = ImageDraw.Draw(im)
    d.ellipse((30, 30, 270, 390), fill=(0, 150, 60, 255))
    d.rectangle((120, 120, 180, 300), fill=(250, 250, 250, 255))
    return im


@pytest.mark.parametrize("v", ["PCB6", "PCB60"])
def test_identicos_y_bmp_completos(v):
    d = _dir(v)
    for f in I.FICHEROS:
        datos = (d / f).read_bytes()
        c = I.lee_contenedor(f, datos)
        assert c.escribe() == datos
        if v in FABRICA:
            n, medida = FABRICA[v][f]
            assert len(c.entradas) == n, f
            assert (I.lee_bmp(c.modelo()).ancho, I.lee_bmp(c.modelo()).alto) == medida
        for n in list(c.entradas)[:40]:
            b = c.lee(n)
            if not n.endswith(".BMP") or struct.unpack_from("<H", b, 28)[0] != 8:
                continue                      # LISTA.BAT de NANOESC y dos fotos de 24 bits de MINIFOTO
            m = I.lee_bmp(b)
            assert I.con_pixeles(b, m.pixeles) == b       # ida y vuelta de los píxeles, byte a byte


def test_nombres():
    assert I.nombre_foto(2) == "JUG00002.BMP" and I.nombre_foto_entrenador(148) == "ENT00148.BMP"
    assert I.nombre_escudo(1) == "EQBA0001.BMP" and I.nombre_escudo(101, True) == "EQBA0101_ALPHA.BMP"


@pytest.mark.parametrize("v", ["PCB6", "PCB60"])
def test_foto_sustituida_y_nueva(v):
    d = _dir(v)
    im = _png(False)
    for f in I.FOTOS:
        datos = (d / f).read_bytes()
        c = I.lee_contenedor(f, datos)
        viejo = c.lee("JUG00002.BMP")
        nuevo = I.foto(im, f, viejo)
        assert len(nuevo) == len(viejo) and nuevo[:1078] == viejo[:1078]      # cabecera y paleta, las mismas
        mv, mn = I.lee_bmp(viejo), I.lee_bmp(nuevo)
        k = I.MARCO.get(f, 0)
        if k:                                                               # el marco se conserva
            assert all(mn.pixeles[x] == mv.pixeles[x] for x in range(mv.ancho * k))
        c.pon("JUG00002.BMP", nuevo)
        assert not c.tiene("JUG02958.BMP")
        c.pon("JUG02958.BMP", I.foto(im, f, c.modelo()))
        out = c.escribe()
        assert len(out) > len(datos)
        # la sustituida, en su sitio (mide lo mismo); la nueva, en una sección nueva enlazada desde el antiguo fin
        pos, off, tam = c.entradas["JUG00002.BMP"]
        assert struct.unpack_from("<II", out, pos + 26) == (off, tam) and out[off:off + tam] == nuevo
        c2 = I.lee_contenedor(f, out)
        assert c2.lee("JUG02958.BMP") == c.lee("JUG02958.BMP")
        assert len(c2.entradas) == len(c.entradas) + 1
        assert imagenes_pkf.entries(out)[:len(c.entradas)] == imagenes_pkf.entries(datos)
        # lo demás, intacto
        for n in list(c.entradas)[:30]:
            if n != "JUG00002.BMP":
                assert c2.lee(n) == c.original(n)
        # restaurar deja el fichero como el del CD
        c.restaura("JUG00002.BMP")
        c.restaura("JUG02958.BMP")
        assert c.escribe() == datos


@pytest.mark.parametrize("v", ["PCB6", "PCB60"])
def test_escudo_con_mascara(v):
    d = _dir(v)
    im = _png(True)
    for f in I.ESCUDOS:
        c = I.lee_contenedor(f, (d / f).read_bytes())
        n, nm = I.nombre_escudo(1), I.nombre_escudo(1, True)
        mascara = c.lee(nm) if f in I.CON_MASCARA else None
        a, b = I.escudo(im, c.lee(n), mascara)
        ma, mo = I.lee_bmp(a), I.lee_bmp(c.lee(n))
        fondo = mo.pixeles[0]
        assert (ma.ancho, ma.alto) == (mo.ancho, mo.alto) and ma.pixeles[0] == fondo
        centro = ma.pixeles[(ma.alto // 2) * ma.ancho + ma.ancho // 2]
        assert centro != fondo                                   # el escudo, encima del fondo
        if f in I.CON_MASCARA:
            mb = I.lee_bmp(b)
            assert mb.pixeles[0] == 0 and mb.pixeles[(mb.alto // 2) * mb.ancho + mb.ancho // 2] == 255
            assert len(set(mb.pixeles)) > 3                       # borde difuminado
        else:
            assert b is None
        c.pon(n, a)
        out = c.escribe()
        assert len(out) == len((d / f).read_bytes())             # mismo tamaño: en su sitio
        assert I.lee_contenedor(f, out).lee(n) == a


def test_png():
    d = _dir("PCB6")
    c = I.lee_contenedor("BIGFOTO.PKF", (d / "BIGFOTO.PKF").read_bytes())
    from PIL import Image
    im = Image.open(io.BytesIO(I.a_png(c.lee("JUG00002.BMP"), 2)))
    assert im.size == (248, 364)
    with pytest.raises(I.ErrorImagen65):
        I.lee_bmp(b"no es un bmp" * 10)
