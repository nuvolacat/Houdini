"""La bandera de DOBLE TEMPORADA del catálogo tiene que corresponderse con el fichero.

Un usuario montó un mod de PCF 6.0 **base** (solo España actualizada) y el juego se le cerraba
al entrar en el modo manager, mientras cargaba la base de datos (1-sep-2026).

La causa estaba en `gamedata/games.json`: al habilitar las ediciones ORIGINALES de 5.0 y 6.0 se
copió la entrada de la Oro, y con ella su `"season": "97"`. Esa bandera dice «este fichero lleva
DOS temporadas dentro», que es cierto en la Oro —965 bloques: 481 de formato v5 y 484 de v6— y
falso en la base, que tiene 484 y todos v6.

El daño no era cosmético: la descarga OMITE a propósito el fichero principal en las ediciones de
doble temporada (en la Oro son 7 MB que revientan el juego, y los DBC cubren lo editado). Con la
bandera mal puesta, el mod de 6.0 base se bajaba **sin `EQ022022.PKF`**: solo los DBC.

El invariante que se comprueba aquí es el que había que haber comprobado entonces: una edición
declara `season` si y solo si su fichero MEZCLA versiones de bloque.
"""
import json
import os

import pytest

from houdini_engine.formats import equipos_pkf as E

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
CATALOGO = os.path.join(RAIZ, "gamedata", "games.json")


def _ediciones():
    if not os.path.exists(CATALOGO):
        pytest.skip("sin gamedata")
    with open(CATALOGO, encoding="utf-8") as f:
        d = json.load(f)
    juegos = d if isinstance(d, list) else d.get("games", [])
    out = []
    for g in juegos:
        f_ = g.get("file") or ""
        ruta = os.path.join(RAIZ, "gamedata", f_)
        if f_.lower().endswith(".pkf") and os.path.exists(ruta):
            out.append((g, ruta))
    if not out:
        pytest.skip("sin ficheros de juego en gamedata")
    return out


def _versiones(ruta):
    with open(ruta, "rb") as f:
        pf = E.parse(f.read())
    return {t.version for t in pf.teams if t.version is not None}


def test_la_bandera_de_temporada_coincide_con_el_fichero():
    """LA REGRESIÓN: 6.0 base declaraba temporada sin ser de doble temporada."""
    for g, ruta in _ediciones():
        vs = _versiones(ruta)
        dual = len(vs) > 1
        declarada = bool(g.get("season"))
        assert declarada == dual, (
            f"{g['id']}: el catálogo dice season={g.get('season')!r} y el fichero tiene "
            f"{len(vs)} versión(es) de bloque {sorted(str(v) for v in vs)}. "
            "Una edición declara `season` SOLO si mezcla dos temporadas; si no, su descarga "
            "se queda sin el fichero principal.")


def test_la_edicion_de_oro_sigue_siendo_la_doble():
    """Y el caso que sí la lleva, para que no se quite por error: 481 v5 + 484 v6 = 965."""
    for g, ruta in _ediciones():
        if g["id"] == "pcf6oro":
            assert len(_versiones(ruta)) == 2 and g.get("season") == "97"
            break
