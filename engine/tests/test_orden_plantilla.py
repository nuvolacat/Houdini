"""La plantilla no se recoloca al cambiar una media DESDE LA FICHA.

Se reportó dos veces en el foro, y eran dos puertas al mismo sitio:

  · 30-ago-2026, desde la parrilla: se arregló congelando el orden con el que llegó la plantilla.
  · 4-sep-2026, desde la ficha: «al cambiar la media de un jugador dentro de su ficha el jugador
    cambia su posición en la lista del equipo». Ahí seguía pasando.

El porqué: la ficha, al guardar, sube un contador `refresh` que va dentro de la `key` de
`TeamView`. Cambiar una `key` en React **remonta** el componente entero, y el orden congelado
vivía en un `useRef`, que muere con él. Al volver a montarse pedía la plantilla otra vez y el
API la devuelve ordenada por puesto y media, así que el jugador saltaba. Desde la parrilla no
pasaba porque allí el guardado solo recarga los datos, sin remontar nada.

Ahora el orden vive fuera del componente y sobrevive al remontaje. Nada de esto toca el fichero:
el orden REAL de la plantilla es la alineación, y esa tiene su propia pantalla.
"""
import os
import re

import pytest

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
APP = os.path.join(RAIZ, "web", "src", "App.tsx")


def _src() -> str:
    if not os.path.exists(APP):
        pytest.skip("sin el frontend")
    with open(APP, encoding="utf-8") as f:
        return f.read()


def _roster(src: str) -> str:
    i = src.index("function RosterCard")
    return src[i:src.index("\n}\n", i)]


def test_el_orden_no_vive_en_un_ref_del_componente():
    """Un `useRef` no sobrevive al remontaje que provoca guardar desde la ficha."""
    cuerpo = _roster(_src())
    assert "_ordenPlantilla" in cuerpo
    assert not re.search(r"ordenRef\s*=\s*useRef", cuerpo)


def test_el_orden_se_guarda_fuera_del_componente():
    src = _src()
    assert re.search(r"^let _ordenPlantilla", src, re.M)
    assert src.index("let _ordenPlantilla") < src.index("function RosterCard")


def test_sigue_recolocandose_al_cambiar_de_equipo_o_de_plantilla():
    """La clave lleva el equipo Y sus punteros: cambiar de equipo, o fichar/quitar a alguien,
    vuelve a ordenar. Es lo único que debe reordenar."""
    cuerpo = _roster(_src())
    m = re.search(r"const claveOrden = ([^;]+);", cuerpo)
    assert m, "no se encuentra la clave del orden"
    assert "tid" in m.group(1) and "pointer" in m.group(1)


def test_la_ficha_sigue_refrescando_el_equipo():
    """El arreglo no puede consistir en dejar de refrescar: el dato nuevo tiene que verse."""
    src = _src()
    assert "onSaved={() => setRefresh((r) => r + 1)}" in src
