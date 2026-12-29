"""Eurocopa '96 (PC Selección Española de Fútbol, 1996): los DBC de selecciones, la bolsa
EQ959999 y el seguimiento .SEG se leen y se reescriben byte a byte; las ediciones (dorsal,
nombres, medias, reordenar, quitar, añadir) dan ficheros con la misma estructura."""
import os
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "engine"))
from houdini_engine.formats import sel96 as S  # noqa: E402

DBDAT = RAIZ / "gamedata" / "PCSEL96" / "DBDAT"
pytestmark = pytest.mark.skipif(not (DBDAT / "EQ958900.DBC").exists(),
                                reason="sin la instalación de Eurocopa '96 en gamedata")

SELECCIONES = [f"EQ9589{n:02d}" for n in range(16)]


def _leer(nombre, ext="DBC"):
    return (DBDAT / f"{nombre}.{ext}").read_bytes()


def _sel(nombre="EQ958900", con_seg=True):
    return S.parse(_leer(nombre), _leer(nombre, "SEG") if con_seg else None)


def _ida_y_vuelta(t):
    """Serializa, vuelve a leer y comprueba que la segunda escritura es idéntica."""
    d = S.serialize(t)
    t2 = S.parse(d, S.serialize_seg_de(t))
    assert S.serialize(t2) == d
    return d, t2


# ------------------------------------------------------------------ ida y vuelta
@pytest.mark.parametrize("nombre", SELECCIONES + ["EQ959999"])
def test_ida_y_vuelta_dbc(nombre):
    d = _leer(nombre)
    assert S.serialize(S.parse(d)) == d


@pytest.mark.parametrize("nombre", SELECCIONES)
def test_ida_y_vuelta_seg(nombre):
    seg = _leer(nombre, "SEG")
    t = S.parse(_leer(nombre), seg)
    assert S.serialize_seg(S.parse_seg(seg)) == seg
    assert S.serialize_seg_de(t) == seg


@pytest.mark.parametrize("nombre", SELECCIONES)
def test_estructura_de_las_16(nombre):
    t = _sel(nombre)
    assert len(t.jugadores) == S.MAX_JUGADORES == 22
    assert sorted(p.alineacion for p in t.jugadores) == list(range(1, 23))
    assert len(t.entrenadores) == 1
    assert len(t.mundiales) == 15 and len(t.eurocopas) == 9 and len(t.olimpiadas) == 18
    assert t.version == 402 and t.idioma == 0
    assert t.tipo == (S.TIPO_ESPANA if nombre == "EQ958900" else S.TIPO_RIVAL)
    for p in t.jugadores:
        assert 0 <= p.puesto <= 3
        assert 1 <= p.demarcaciones[0] <= 18
        assert all(0 <= v <= 99 for v in p.medias)
        assert set(p.habilidades) <= {0, 1}


# ------------------------------------------------------------------ datos conocidos
def test_espana_datos_reales():
    t = _sel("EQ958900")
    assert (t.nombre, t.capital, t.fundacion) == ("España", "Madrid", 1913)
    assert t.federacion == "Real Federación Española de Fútbol"
    assert t.entrenador.nombre == "Clemente"
    assert t.eurocopas[1].resultado.strip() == "Campeón"          # 1964
    assert t.olimpiadas[-1].resultado.strip() == "Campeón"        # Barcelona 92
    j = {p.nombre: p for p in t.jugadores}
    zubi, hierro, kiko = j["Zubizarreta"], j["Hierro"], j["Kiko"]
    assert (zubi.dorsal, zubi.id, zubi.puesto, zubi.club) == (1, 127, 0, "Valencia")
    assert (zubi.dia, zubi.mes, zubi.anyo, zubi.altura) == (23, 10, 1961, 187)
    assert (hierro.dorsal, hierro.id, hierro.puesto) == (6, 10, 2)
    assert hierro.nombre_largo == "Fernando Ruiz HIERRO"
    assert (kiko.dorsal, kiko.id, kiko.puesto, kiko.club) == (20, 245, 3, "At. Madrid")
    assert j["Alfonso"].dorsal == 22 and j["Caminero"].dorsal == 10
    # foto con el mismo id
    assert (DBDAT / "BIGFOTO" / "J9500127.DFG").exists()


def test_seguimiento_real():
    ale = {p.nombre: p for p in _sel("EQ958907").jugadores}
    # Bierhoff: 2 goles en la final (6.º partido de Alemania)
    assert ale["Bierhoff"].partidos[5].goles == 2
    # Strunz: expulsado por doble amarilla contra Italia
    assert ale["Strunz"].partidos[2].amarillas == 2
    ing = {p.nombre: p for p in _sel("EQ958901").jugadores}
    assert sum(x.goles for x in ing["Shearer"].partidos) == 5     # máximo goleador
    hol = {p.nombre: p for p in _sel("EQ958915").jugadores}
    assert hol["F. De Boer"].partidos == []                       # se perdió el torneo
    assert len(hol["Bergkamp"].partidos) == 4


def test_bolsa():
    b = S.parse(_leer("EQ959999"))
    assert b.es_bolsa and len(b.jugadores) == 447
    por_nombre = {p.nombre: p for p in b.jugadores}
    assert por_nombre["Busquets"].nombre_club == "Barcelona"
    assert all(p.club in S.CLUBES_BOLSA for p in b.jugadores)
    # el id de la bolsa es el mismo que el de la convocatoria de España
    esp = {p.nombre: p.id for p in _sel("EQ958900").jugadores}
    for nombre in ("Zubizarreta", "Hierro", "Kiko", "Alkorta", "Caminero"):
        assert por_nombre[nombre].id == esp[nombre]


# ------------------------------------------------------------------ ediciones
def test_cambiar_dorsal_nombres_y_medias():
    t = _sel()
    original = len(S.serialize(t))
    hierro = next(p for p in t.jugadores if p.nombre == "Hierro")
    hierro.dorsal = 55
    hierro.nombre = "Fernando Hierro"
    hierro.nombre_largo = "Fernando Ruiz HIERRO (capitán)"
    hierro.medias = [70, 80, 90, 99]
    hierro.habilidades = [1, 1, 1, 1]
    hierro.comentario = S.trocear("Líbero goleador del Real Madrid. " * 5)
    d, t2 = _ida_y_vuelta(t)
    h2 = next(p for p in t2.jugadores if p.id == 10)
    assert (h2.dorsal, h2.nombre, h2.medias, h2.habilidades) == (55, "Fernando Hierro",
                                                                 [70, 80, 90, 99], [1, 1, 1, 1])
    assert h2.texto_comentario == "Líbero goleador del Real Madrid. " * 5
    assert len(d) != original
    # lo demás, intacto
    assert [p.nombre for p in t2.jugadores if p.id != 10] == \
           [p.nombre for p in _sel().jugadores if p.id != 10]


def test_reordenar():
    t = _sel()
    t.jugadores.reverse()
    d, t2 = _ida_y_vuelta(t)
    assert [p.id for p in t2.jugadores] == [p.id for p in reversed(_sel().jugadores)]
    assert len(d) == len(_leer("EQ958900"))
    # el .SEG se reordena con ellos
    seg = S.serialize_seg_de(t)
    assert len(seg) == len(_leer("EQ958900", "SEG"))
    t3 = S.parse(d, seg)
    zubi = next(p for p in t3.jugadores if p.nombre == "Zubizarreta")
    assert [x.minutos for x in zubi.partidos] == [90, 90, 90, 120]


def test_quitar():
    t = _sel()
    pizzi = next(p for p in t.jugadores if p.nombre == "Pizzi")
    S.quitar_jugador(t, pizzi)
    d, t2 = _ida_y_vuelta(t)
    assert len(t2.jugadores) == 21 and "Pizzi" not in {p.nombre for p in t2.jugadores}
    assert sorted(p.alineacion for p in t2.jugadores) == list(range(1, 22))
    assert len(S.parse_seg(S.serialize_seg_de(t))) == 21
    assert any("21 jugadores" in a for a in S.validar(t2))


def test_anadir_nuevo_y_desde_bolsa():
    t = _sel()
    S.quitar_jugador(t, next(p for p in t.jugadores if p.nombre == "Kiko"))
    raul = next(p for p in S.parse(_leer("EQ959999")).jugadores if p.nombre == "Raúl" and p.club == 4)
    nuevo = S.desde_bolsa(t, raul)
    assert nuevo.dorsal == 20 and nuevo.alineacion == 22 and nuevo.id == raul.id
    d, t2 = _ida_y_vuelta(t)
    r2 = t2.jugadores[-1]
    assert (r2.nombre, r2.club, r2.medias, r2.puesto) == ("Raúl", "Real Madrid", raul.medias, 3)
    assert r2.partidos == []
    assert S.validar(t2) == []

    S.nuevo_jugador(t, "Nuevo", "Jugador NUEVO", puesto=1)
    d, t3 = _ida_y_vuelta(t)
    p = t3.jugadores[-1]
    assert (p.nombre, p.dorsal, p.alineacion, p.demarcaciones[0], p.puesto) == \
           ("Nuevo", 23, 23, 6, 1)
    assert len(S.parse_seg(S.serialize_seg_de(t))) == 23


def test_texto_con_acentos_y_limites():
    t = _sel("EQ958915")
    t.jugadores[0].nombre = "Ñúñez Çaçà"
    _, t2 = _ida_y_vuelta(t)
    assert t2.jugadores[0].nombre == "Ñúñez Çaçà"
    t.jugadores[0].nombre = "x" * 256
    with pytest.raises(ValueError):
        S.serialize(t)


def test_rechaza_otros_ficheros():
    with pytest.raises(ValueError):
        S.parse(b"Copyright (c)1995 Dinamic Multimedia\x00" + b"\x00" * 50)
    malo = bytearray(_leer("EQ958903"))
    malo[0x26] = 0x90                       # versión 400 (PCF 4.0): el juego la rechaza
    with pytest.raises(ValueError):
        S.parse(bytes(malo))
