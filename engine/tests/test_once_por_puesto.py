"""Once coherente con la táctica dibujada (petición del foro): `tactics.lineas_huecos` da la
línea de cada hueco y `tactics.recoloca_once` pone a cada titular en un hueco de la suya moviendo lo menos posible."""
from types import SimpleNamespace as NS

import pytest

from houdini_engine import refdata
from houdini_engine import tactics as T
from houdini_engine.formats import pcf7 as F7


def _conteo(nombre):
    p = [int(x) for x in nombre.split()[0].split("-")]
    return p[0], sum(p[1:-1]), p[-1]


def _once_en_orden(conteo):
    d, m, f = conteo
    return [0] + [1] * d + [2] * m + [3] * f


def _fdi():
    for var in ("pcf7", "2000", "2001"):
        for pr in F7.fdi_tactic_presets(var):
            yield var, pr


@pytest.mark.parametrize("var,pr", list(_fdi()), ids=lambda x: x if isinstance(x, str) else x.get("name"))
def test_formaciones_fdi_once_por_media_queda_en_su_sitio(var, pr):
    """El once «portero, defensas, medios, delanteros» por orden de slot (lo que hacen «Once por media» y la
    actualización) sobre cada formación de serie: tras recolocar, todos en un hueco de su línea y con la línea
    que dice el nombre de la formación."""
    forma = F7.tactic_shape(NS(tactica=bytes.fromhex(pr["hex"])), *F7.field_dims(var))
    conteo = _conteo(pr["name"])
    tipos = _once_en_orden(conteo)
    lineas = T.lineas_huecos([q["dx"] for q in forma], tipos, None, conteo)
    assert lineas[0] == 0 and (lineas.count(1), lineas.count(2), lineas.count(3)) == conteo
    orden = T.recoloca_once(tipos, lineas)
    assert sorted(orden) == list(range(11))
    nuevos = [tipos[j] for j in orden]
    assert nuevos == lineas


def test_2001_442_el_once_en_orden_de_slot_deja_medios_de_delantero():
    """El caso del foro: en el 4-4-2 de 2001 los huecos 6 y 8 son de delantero y el 9 y 10 de medio."""
    pr = next((p for p in F7.fdi_tactic_presets("2001") if p["name"] == "4-4-2"), None)
    if pr is None:
        pytest.skip("las tácticas de 2000/2001 no se incluyen en este repositorio")
    forma = F7.tactic_shape(NS(tactica=bytes.fromhex(pr["hex"])), *F7.field_dims("2001"))
    tipos = _once_en_orden((4, 4, 2))
    lineas = T.lineas_huecos([q["dx"] for q in forma], tipos, None, (4, 4, 2))
    assert sum(1 for t, ln in zip(tipos, lineas) if t != ln) == 4
    orden = T.recoloca_once(tipos, lineas)
    assert sum(1 for h, j in enumerate(orden) if h != j) == 4          # solo se mueven los cuatro mal puestos


def test_v56_lineas_fijas_por_demarcaciones():
    t = next(t for t in refdata.tactics() if t["Nom"] == "4-3-3")
    fijas = [0] + [1 if 2 <= t[f"Dem{i}"] <= 6 else 3 if t[f"Dem{i}"] in (9, 12, 14) else 2 for i in range(2, 12)]
    assert T.lineas_huecos([0] * 11, [0] * 11, fijas) == fijas


def test_sin_formacion_reparte_por_la_composicion_y_respeta_empates():
    prof = [0, .1, .1, .1, .1, .3, .3, .3, .3, .3, .3]              # cuatro atrás y seis a la misma altura
    tipos = [0, 1, 1, 1, 1, 2, 3, 2, 3, 2, 2]                       # 4-4-2 con los delanteros entre los medios
    lineas = T.lineas_huecos(prof, tipos)
    assert lineas == tipos                                          # empate: nadie queda mal por la altura igual
    assert T.recoloca_once(tipos, lineas) == list(range(11))


def test_mas_defensas_que_huecos_y_portero_de_campo():
    lineas = [0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3]
    tipos = [1, 1, 1, 1, 1, 2, 2, 2, 0, 3, 1]                       # portero en un hueco de medio y 6 defensas
    orden = T.recoloca_once(tipos, lineas)
    assert sorted(orden) == list(range(11))
    nuevos = [tipos[j] for j in orden]
    assert nuevos[0] == 0                                           # el portero vuelve a la portería
    assert nuevos[1:5] == [1, 1, 1, 1] and nuevos[9:] == [3, 1] or nuevos[9:].count(3) == 1


def test_entradas_cortas_no_rompen():
    assert T.lineas_huecos([], []) == []
    assert T.recoloca_once([1, 2], [1, 2]) == [0, 1]
