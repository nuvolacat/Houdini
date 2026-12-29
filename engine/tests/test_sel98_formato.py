"""PCF Selección Española Mundial '98 (y el parche «Camacho»): lector/escritor de los FDI.

Usa los ficheros del CD si están en la máquina; si no, se salta.
"""
import os
from pathlib import Path

import pytest

from houdini_engine.formats import sel98

_GD = Path(os.environ.get("HOUDINI_GAMEDATA") or Path(__file__).resolve().parents[2] / "gamedata")
SEL98 = _GD / "PCSEL98" / "DBDAT"
CAMACHO = _GD / "PCSEL98ACT"

FICHEROS = [
    (SEL98 / "EQ022022.fdi", "EQ", 69),
    (SEL98 / "Ju022022.fdi", "JUG", 1988),
    (SEL98 / "en022022.fdi", "ENT", 32),
    (SEL98 / "Sedes98.fdi", "SED", 56),
    (CAMACHO / "EQ022022.FDI", "EQ", 33),
    (CAMACHO / "JU022022.FDI", "JUG", 1328),
    (CAMACHO / "EN022022.FDI", "ENT", 32),
]


def _leer(ruta: Path, kind: str | None = None):
    if not ruta.exists():
        pytest.skip(f"falta {ruta}")
    data = ruta.read_bytes()
    return data, sel98.parse(data, kind or ruta.name)


@pytest.mark.parametrize("ruta,kind,n", FICHEROS, ids=lambda v: getattr(v, "name", None))
def test_ida_y_vuelta_identica(ruta, kind, n):
    data, f = _leer(ruta)
    assert f.kind == kind
    assert len(f.records) == n
    # ningún registro se ha quedado en crudo: todos se leen campo a campo
    assert not [r.code for r in f.records if r.opaque]
    assert sel98.serialize(f) == data


@pytest.fixture(scope="module")
def mundial():
    _, eq = _leer(SEL98 / "EQ022022.fdi")
    _, ju = _leer(SEL98 / "Ju022022.fdi")
    _, en = _leer(SEL98 / "en022022.fdi")
    return eq, ju, en


def _jug(ju, code):
    return next(p for p in ju.records if p.code == code)


def _eq(eq, code):
    return next(t for t in eq.records if t.code == code)


def test_hierro(mundial):
    _, ju, _ = mundial
    p = _jug(ju, 10)
    assert (p.apodo, p.nombre, p.equipo) == ("Hierro", "Fernando Ruiz HIERRO", 22)
    assert (p.dia, p.mes, p.anyo) == (23, 3, 1968)
    assert (p.altura, p.peso, p.nacionalidad) == (187, 84, 22)
    assert p.lugar_nacimiento == "Vélez-Málaga (España)" and p.club == "Real Madrid"
    assert p.internacionalidades == "55"
    assert (p.dorsal, p.posicion_alineacion, p.puesto) == (6, 6, 1)
    assert p.demarcaciones[0] == 15          # medio centro defensivo
    assert sel98.DEMARCACIONES[p.demarcaciones[0]] == "Medio centro defensivo"
    assert (p.media("entradas"), p.media("portero"), p.media("calidad")) == (84, 10, 87)
    assert p.caracteristicas.startswith("* Se trata de uno de los futbolistas")


def test_raul(mundial):
    _, ju, _ = mundial
    p = _jug(ju, 20)
    assert p.apodo == "Raúl" and p.nombre == "RAÚL González Blanco"
    assert (p.dia, p.mes, p.anyo, p.altura, p.peso) == (27, 6, 1977, 180, 68)
    assert (p.dorsal, p.posicion_alineacion, p.puesto) == (10, 7, 3)
    # mismas medias que en PCF 7: VE86 RE87 AG88 CA95 REM85 REG90 PAS85 TIR81 ENT34 POR9
    assert [p.media(m) for m in ("velocidad", "resistencia", "agresividad", "calidad",
                                 "remate", "regate", "pase", "tiro", "entradas", "portero")] \
        == [86, 87, 88, 95, 85, 90, 85, 81, 34, 9]
    assert p.trayectoria and all(len(f) == 5 for f in p.trayectoria)
    assert any(f[0] == "94/95" and f[1] == "Real Madrid" for f in p.trayectoria)


def test_espana_convocatoria(mundial):
    eq, ju, en = mundial
    t = _eq(eq, 22)
    assert t.nombre == "España" and t.pais == 22
    assert len(t.jugadores) == 22
    assert t.jugadores[:3] == [2, 6, 10]      # Cañizares, Alkorta, Hierro…
    conv = sel98.convocatoria(eq, ju, 22)
    assert sorted(p.dorsal for p in conv) == list(range(1, 23))
    assert sorted(p.posicion_alineacion for p in conv) == list(range(1, 23))
    once = sorted(p.apodo for p in conv if p.posicion_alineacion <= 11)
    assert "Zubizarreta" in once and "Raúl" in once and "Hierro" in once
    assert all(p.equipo == 22 for p in conv)
    c = next(c for c in en.records if c.code == t.entrenador)
    assert c.apellidos == "CLEMENTE" and c.equipo == 22
    assert (t.capital, t.fundacion, t.afiliacion_fifa) == ("Madrid", 1913, 1904)
    assert t.historial == [37, 15, 9, 13, 53, 44]
    i = sel98.COMPETICIONES.index("Eurocopa")
    assert t.titulos[i] == 1 and t.subcampeonatos[i] == 1


def test_bolsa_9900(mundial):
    eq, ju, _ = mundial
    t = _eq(eq, sel98.CODIGO_BOLSA)
    assert t.nombre == "Jugadores Españoles" and t.entrenador == 0
    assert len(t.jugadores) == 636
    bolsa = sel98.convocatoria(eq, ju, sel98.CODIGO_BOLSA)
    assert len(bolsa) == 636 and all(p.equipo == 9900 for p in bolsa)
    assert {p.apodo for p in bolsa} >= {"Guardiola", "Busquets", "Tamudo"}
    # nadie está en dos listas y todo jugador está en la de su equipo
    vistos = [c for e in eq.records for c in e.jugadores]
    assert len(vistos) == len(set(vistos)) == len(ju.records)


def test_alargar_convocatoria_y_editar_textos():
    """Pasar un jugador de la bolsa a España y alargar un texto: el contenedor
    recalcula inicio/largo y todo se vuelve a leer bien. (Lectura propia: no toca el fixture.)"""
    _, eq = _leer(SEL98 / "EQ022022.fdi")
    _, ju = _leer(SEL98 / "Ju022022.fdi")
    esp, bolsa = _eq(eq, 22), _eq(eq, 9900)
    guardiola = _jug(ju, 34)
    bolsa.jugadores.remove(34); esp.jugadores.append(34)
    guardiola.equipo = 22
    guardiola.anecdotario = "* Texto nuevo bastante más largo. " * 40
    eq2 = sel98.parse(sel98.serialize(eq), "EQ")
    ju2 = sel98.parse(sel98.serialize(ju), "JUG")
    assert not any(r.opaque for r in eq2.records + ju2.records)
    assert len(_eq(eq2, 22).jugadores) == 23 and _eq(eq2, 22).jugadores[-1] == 34
    assert len(_eq(eq2, 9900).jugadores) == 635
    assert _jug(ju2, 34).equipo == 22 and _jug(ju2, 34).anecdotario.startswith("* Texto nuevo")
    idx = sel98.leer_indice(sel98.serialize(ju2))
    assert all(a[2] + a[3] == b[2] for a, b in zip(idx, idx[1:]))


def test_sedes():
    _, f = _leer(SEL98 / "Sedes98.fdi")
    sd = next(s for s in f.records if s.code == 1315)
    assert (sd.ciudad, sd.estadio, sd.capacidad, sd.pais, sd.anyo) == \
        ("Saint-Denis", "Estadio de Francia", 80000, 24, 1998)
    assert sd.descripcion.startswith("El Estadio de Francia")


def test_camacho():
    _, eq = _leer(CAMACHO / "EQ022022.FDI")
    _, ju = _leer(CAMACHO / "JU022022.FDI")
    _, en = _leer(CAMACHO / "EN022022.FDI")
    esp = _eq(eq, 22)
    c = next(c for c in en.records if c.code == esp.entrenador)
    assert c.code == 77 and c.apellidos == "Camacho" and c.anyo == 1955
    conv = sel98.convocatoria(eq, ju, 22)
    assert len(conv) == 22 and "Valerón" in {p.apodo for p in conv}
    assert len(_eq(eq, 9900).jugadores) == 623
