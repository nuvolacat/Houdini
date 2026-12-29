"""Comunitarios (`formats/pcf7_ajustes/comunitarios`): lo que el test genérico no cubre.

La referencia `tests/data/pcf7_ajustes/comunitarios.json` sale del núcleo original del editor HTML de PCF7
v7.6 compartido por la comunidad: además de los bytes del lector, guarda el comunitarios.txt que generó
para cada lista de países (`comunitarios_txt`), la lista interna que leyó del ejecutable y los atajos
UE27/EEE/ACP resueltos contra la lista de países del juego.
"""
import json

import pytest

from houdini_engine.formats import pcf7_ajustes as A
from houdini_engine.formats import pcf7_manager as PM
from houdini_engine.formats.pcf7_ajustes import comunitarios as M
from houdini_engine.formats.pcf7_ajustes.pe import ErrorExe

from test_pcf7_ajustes import DATOS, _cambios, _exe

REF = json.loads((DATOS / "comunitarios.json").read_text())


def test_comunitarios_txt_igual_que_el_editor_original():
    mb = _exe()
    casos = [c for c in REF["casos"] if "comunitarios_txt" in c]
    assert casos
    for caso in casos:
        f = M.ficheros(mb, caso["valores"])
        assert f["comunitarios.txt"].decode("utf-8") == caso["comunitarios_txt"], caso["valores"]
        # y el juego entiende exactamente esos países
        assert M.leer_txt(caso["comunitarios_txt"]) == sorted(set(caso["valores"]["paises"]))
    # por el registro también sale
    assert A.ficheros(mb, {"comunitarios": {"paises": [22, 2]}}) == {"comunitarios.txt": b"; comunitarios\n2 22\n"}
    assert M.ficheros(mb, {"leer": True}) == {}


def test_detecta_lo_mismo_que_el_editor_original():
    mb = _exe()
    leer, paises = M.campos(mb)
    det = REF["detectado"]
    assert leer["valor"] is det["analizar"]["leeTxt"] is False
    assert paises["valor"] == paises["fabrica"] == det["analizar"]["porDefecto"]
    assert paises["tipo"] == "paises"
    assert {o["valor"] for o in paises["opciones"]} >= set(det["analizar"]["porDefecto"])
    tit = {"ue27": "UE27", "eee": "EEE (Islandia, Liechtenstein, Noruega)", "acp": "Acuerdo de Samoa (ACP)"}
    for k, codigos in REF["presets"].items():
        assert paises["presets"][tit[k]] == codigos, k


def test_instalar_y_quitar_vuelve_a_fabrica():
    mb = _exe()
    con = M.aplicar(mb, {"leer": True})
    assert M.campos(con)[0]["valor"] is True
    assert M.aplicar(con, {"leer": True}) == con           # ya instalado: nada que hacer
    assert M.aplicar(con, {"paises": [22]}) == con          # la lista va en el .txt, no en el programa
    assert M.aplicar(con, {"leer": False}) == mb             # quitar = inverso exacto
    assert M.aplicar(mb, {"leer": False}) == mb


def test_convive_con_los_arreglos_de_houdini_en_cualquier_orden():
    mb = _exe()
    instalado = M.aplicar(mb, {"leer": True})
    # arreglos después del lector: se aplican todos y el lector sigue ahí, en el mismo sitio
    despues, hechos = PM.arregla_fallos(instalado)
    assert len(hechos) == len(PM.arregla_fallos(mb)[1])
    assert M._estado(M.Exe(despues))["base"] == M.PREFERIDA
    assert M.aplicar(despues, {"leer": False}) == PM.arregla_fallos(mb)[0]   # quitarlo deja solo los arreglos
    # arreglos antes del lector: mismo sitio y mismos bytes
    antes = PM.arregla_fallos(mb)[0]
    assert _cambios(antes, M.aplicar(antes, {"leer": True})) == _cambios(mb, instalado)


def test_lista_demasiado_larga_o_codigos_raros():
    mb = _exe()
    with pytest.raises(ErrorExe):
        M.ficheros(mb, {"paises": list(range(10000, 10300))})   # > 1024 bytes: el juego no lo leería
    with pytest.raises(ErrorExe):
        M.ficheros(mb, {"paises": [-1]})
    with pytest.raises(ErrorExe):
        M.aplicar(mb, {"paises": ["españa"]})
