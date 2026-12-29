"""Tablas de grupos de Europa 2000 en manager.exe: leer, cambiar dentro del molde y nada más."""
import os
from pathlib import Path

import pytest

from houdini_engine.formats import sel2000_grupos as G

EXE = Path(os.environ.get("HOUDINI_GAMEDATA") or Path(__file__).resolve().parents[2] / "gamedata") / "PCSE2000" / "manager.exe"
pytestmark = pytest.mark.skipif(not EXE.is_file(), reason="sin Europa 2000")


@pytest.fixture(scope="module")
def exe():
    return EXE.read_bytes()


def test_lee_las_del_cd(exe):
    g = G.lee(exe)
    assert g == G.del_cd()
    assert G.es_el_del_cd(exe) and len(g.todas()) == 51
    assert G.escribe(exe, g) == exe                      # sin cambios, exe idéntico


def test_sustituir_dentro_del_molde(exe):
    g = G.sustituye(G.lee(exe), {50: 51, 58: 51 + 100})  # Rusia → Serbia (51), Yugoslavia → otro código
    nuevo = G.escribe(exe, g)
    assert G.lee(nuevo).grupos[3] == [24, 56, 51, 33, 114, 75]
    assert 151 in G.lee(nuevo).final and 58 not in G.lee(nuevo).final
    assert G.solo_tablas(exe, nuevo) and len(nuevo) == len(exe)
    assert G.escribe(nuevo, G.del_cd()) == exe           # vuelta al CD, byte a byte


def test_reglas(exe):
    g = G.lee(exe)
    sin_espana = G.sustituye(g, {22: 99})
    with pytest.raises(ValueError, match="España"):
        G.escribe(exe, sin_espana)
    repetida = G.sustituye(g, {36: 18})
    with pytest.raises(ValueError, match="dos veces"):
        G.escribe(exe, repetida)
    mal = g.copia()
    mal.grupos[0].append(mal.grupos[1].pop())
    with pytest.raises(ValueError, match="grupos"):
        G.comprueba(mal)
    with pytest.raises(ValueError, match="base"):
        G.comprueba(g, existentes={1, 2})
    with pytest.raises(ValueError):
        G.lee(b"\0" * len(exe))
    otro = bytearray(exe)
    otro[100] ^= 1
    assert not G.solo_tablas(exe, bytes(otro))
