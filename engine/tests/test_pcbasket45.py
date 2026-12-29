"""PC Basket 4.5 (`formats.pcbasket45`): lo del CD se lee y se vuelve a escribir idéntico byte a byte (BASKET96.DBC,
CARAS.BIN, ESCUDOS.BIN, las imágenes de BASKET96.DGF) y lo que se cambia se relee como se dejó, sin tocar nada más.

Necesita `gamedata/BASKET4` (la carpeta BASKET4 del CD de PC Basket 4.5); sin ella se salta."""
import os
from pathlib import Path

import pytest

from houdini_engine.formats import pcbasket45 as B

RAIZ = Path(__file__).resolve().parents[2]
G = Path(os.environ.get("HOUDINI_GAMEDATA") or RAIZ / "gamedata") / "BASKET4"

pytestmark = pytest.mark.skipif(not (G / "BASKET96.DBC").is_file(), reason="sin gamedata/BASKET4")


def _lee(n: str) -> bytes:
    return (G / n).read_bytes()


def test_dbc_identico_y_de_fabrica():
    d = _lee("BASKET96.DBC")
    b = B.lee_dbc(d)
    assert B.escribe_dbc(b) == d
    assert len(b.equipos) == B.FABRICA["equipos"] and len(b.jugadores) == B.FABRICA["jugadores"]
    for clase in B.ORDEN_CLASES:
        assert len(b.de_clase(clase)) == B.FABRICA[clase]
    assert [e.clase for e in b.equipos] == ["ACB"] * 18 + ["EUROPA"] * 32 + ["ALLSTAR"]
    assert b.equipos[0].nombre == "Barcelona" and b.equipos[-1].nombre == "ESTRELLAS NBA"
    assert len(b.equipos[-1].jugadores) == 21


def test_dbc_cambios_de_longitud_se_releen():
    b = B.lee_dbc(_lee("BASKET96.DBC"))
    j = b.equipos[2].jugadores[0]
    j.nombre, j.listado, j.altura, j.fecha_nacimiento = "Nombre Muy LARGO De Prueba", "Prueba, N.", 211, "01-02-03"
    j.valoraciones = [90, 80, 70, 60]
    j.biografia = ["Una línea con eñe y acentos: ó á"]
    b.equipos[5].nombre = "Fuenla"
    d2 = B.escribe_dbc(b)
    b2 = B.lee_dbc(d2)
    j2 = b2.equipos[2].jugadores[0]
    assert (j2.nombre, j2.listado, j2.altura, j2.fecha_nacimiento) == ("Nombre Muy LARGO De Prueba", "Prueba, N.",
                                                                       211, "01-02-03")
    assert j2.valoraciones == [90, 80, 70, 60] and j2.biografia == ["Una línea con eñe y acentos: ó á"]
    assert b2.equipos[5].nombre == "Fuenla"
    orig = B.lee_dbc(_lee("BASKET96.DBC"))
    # lo demás, igual: cada equipo que no se ha tocado se escribe idéntico
    for i, (e, e2) in enumerate(zip(orig.equipos, b2.equipos)):
        if i not in (2, 5):
            w1, w2 = B._Escritor(), B._Escritor()
            B._escribe_equipo(w1, e); B._escribe_equipo(w2, e2)
            assert w1.b == w2.b


def test_dbc_rechaza_lo_que_no_cabe():
    b = B.lee_dbc(_lee("BASKET96.DBC"))
    with pytest.raises(ValueError):
        b.equipos[0].jugadores[0].altura = 400
    b.equipos[0].jugadores[0].nombre = "x" * 300
    with pytest.raises(ValueError):
        B.escribe_dbc(b)
    with pytest.raises(ValueError):
        B.lee_dbc(b"no es una base")


def test_caras_y_escudos_identicos():
    c = _lee("CARAS.BIN")
    caras = B.lee_caras(c)
    assert len(caras) == 252 and B.escribe_caras(caras) == c
    e = _lee("ESCUDOS.BIN")
    escudos = B.lee_escudos(e)
    assert len(escudos) == 54 and {(i.ancho, i.alto) for i in escudos} == {(44, 46)}
    assert B.escribe_escudos(escudos) == e
    pal = B.paleta_partido(_lee("CAMPO800.BIN"))
    assert len(pal) == 256


def test_dgf_imagenes_identicas_y_cambio():
    b = B.lee_dbc(_lee("BASKET96.DBC"))
    dg = _lee("BASKET96.DGF")
    ps = B.punteros_dgf(b)
    assert len(ps) > 1000
    copia = bytearray(dg)
    for o in ps:
        B.dgf_pon(copia, o, B.dgf_lee(dg, o).pixeles)
    assert bytes(copia) == dg
    o = b.equipos[0].graficos[0]                 # escudo grande del Barcelona
    im = B.dgf_lee(dg, o)
    nuevo = bytes((x + 1) % 16 for x in im.pixeles)
    B.dgf_pon(copia, o, nuevo)
    assert bytes(B.dgf_lee(copia, o).pixeles) == nuevo
    tam = 58 + im.alto * 4 * ((im.ancho + 7) // 8)
    assert copia[:o] == dg[:o] and copia[o + tam:] == dg[o + tam:]
    with pytest.raises(ValueError):
        B.dgf_pon(copia, o, b"\x00")


def test_marcador():
    m = _lee("MANAGER.DAT")
    n = B.lee_marcador(m)
    assert len(n) == 53 and n[0] == "BARCELONA" and n[-1] == "EQUIPO ACB"
    m2 = B.pon_marcador(m, {0: "Barça"})
    assert B.lee_marcador(m2)[0] == "BARÇA" and len(m2) == len(m)
    assert sum(a != b for a, b in zip(m, m2)) <= 12
    with pytest.raises(ValueError):
        B.pon_marcador(m, {0: "Un nombre demasiado largo"})


def test_equipaciones_y_choques():
    m = _lee("MANAGER.DAT")
    pal = B.paleta_partido(_lee("CAMPO800.BIN"))
    barca = B.lee_equipacion(m, 0)
    assert len(barca) == 48 and all(0 <= c < len(pal) for c in barca)
    alt = B.lee_equipacion(m, 0, alternativa=True)
    nuevo = bytes(reversed(barca))
    m2 = B.pon_equipacion(m, 0, nuevo)
    assert B.lee_equipacion(m2, 0) == nuevo and B.lee_equipacion(m2, 0, True) == alt
    assert sum(a != b for a, b in zip(m, m2)) <= 48 and B.lee_marcador(m2) == B.lee_marcador(m)
    v = B.choque(m, 0, 2)
    m3 = B.pon_choque(m, 0, 2, not v)
    assert B.choque(m3, 0, 2) is (not v) and sum(a != b for a, b in zip(m, m3)) == 1
    with pytest.raises(ValueError):
        B.lee_equipacion(b"\x00" * len(m), 0)


def test_pc_basket_40():
    """PC Basket 4.0: el mismo formato con 20 bytes de atributos y 25 de palmarés, 53 equipos (20 ACB) y las tablas de
    MANAGER.DAT en otro sitio (55 equipos en el marcador y las equipaciones). Necesita gamedata/BASKET40."""
    import os
    from pathlib import Path
    from houdini_engine.formats import pcbasket45 as PB
    from houdini_engine.formats import pcbasket45_equipaciones as PE
    g = Path(os.environ.get("HOUDINI_GAMEDATA") or Path(__file__).resolve().parents[2] / "gamedata") / "BASKET40"
    if not (g / "BASKET96.DBC").is_file():
        pytest.skip("sin gamedata/BASKET40")
    d = (g / "BASKET96.DBC").read_bytes()
    b = PB.lee_dbc(d)
    assert b.variante is PB.V40 and PB.escribe_dbc(b) == d
    assert (len(b.equipos), len(b.jugadores), len(b.de_clase("ACB"))) == (53, 582, 20)
    j = b.equipos[0].jugadores[0]
    assert j.nombre == "Salvador DIEZ Zapata" and len(j.atributos) == 20 and j.valoraciones == list(j.atributos[6:10])
    j.nombre = "Prueba HOUDINI"
    assert PB.lee_dbc(PB.escribe_dbc(b)).equipos[0].jugadores[0].nombre == "Prueba HOUDINI"
    m = (g / "MANAGER.DAT").read_bytes()
    assert PB.variante_manager(m) is PB.V40 and PB.equip_n(m) == 55
    marc = PB.lee_marcador(m)
    assert marc[:3] == ["BARCELONA", "UNICAJA", "REAL MADRID"] and len(marc) == 55
    assert len(PB.lee_caras((g / "CARAS.BIN").read_bytes())) == 276 == 20 * 12 + 36
    assert len(PB.lee_escudos((g / "ESCUDOS.BIN").read_bytes())) == 56
    assert PE.piel(m) == bytes.fromhex("b89efdfea3a3a3")
    m2 = PB.pon_equipacion(m, 54, bytes(range(48)), alternativa=True)
    assert PB.lee_equipacion(m2, 54, True) == bytes(range(48)) and PB.lee_equipacion(m2, 54) == PB.lee_equipacion(m, 54)
    assert sum(a != c for a, c in zip(m, m2)) <= 48
