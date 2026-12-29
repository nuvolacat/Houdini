"""Ajustes del manager.exe de PCF 2001 (`formats/pcf2001_ajustes`).

Cada ajuste se comprueba contra REFERENCIAS sacadas del editor de 2001 (Java) que compartió la comunidad: se
ejecutaron sus clases originales con varios valores sobre copias del manager.exe (y de gfxwin.dll) de PCF 2001 y se
guardaron sus cambios (`tests/data/pcf2001_ajustes/*.json`; offset, nº de bytes y bytes nuevos; los de fábrica no se guardan). Aquí se aplica lo mismo con nuestro código y
tiene que salir IDÉNTICO, byte a byte. `_todos.json` es la cadena de los cinco ajustes del ejecutable aplicados uno
tras otro por el original.
"""
import json
import os
from pathlib import Path

import pytest

from houdini_engine.formats import pcf2000_manager as PM
from houdini_engine.formats import pcf2001_ajustes as A

_RAIZ = Path(__file__).resolve().parents[2]
_DIRS = [_RAIZ / "gamedata" / "PCF2001", Path(os.environ.get("HOUDINI_GAMEDATA") or _RAIZ / "gamedata") / "PCF2001"]
DATOS = Path(__file__).parent / "data" / "pcf2001_ajustes"
REFERENCIAS = sorted(p for p in DATOS.glob("*.json") if not p.stem.startswith("_"))


def _fichero(nombre: str) -> bytes:
    for d in _DIRS:
        p = d / nombre
        if p.exists():
            return p.read_bytes()
    pytest.skip("sin gamedata de PCF 2001")


def _exe() -> bytes:
    return _fichero("manager.exe")


def _dll() -> bytes:
    return _fichero("gfxwin.dll")


def _cambios(a: bytes, b: bytes) -> list:
    out, i = [], 0
    while i < len(a):
        if a[i] != b[i]:
            j = i
            while j < len(a) and a[j] != b[j]:
                j += 1
            out.append([i, j - i, b[i:j].hex()])   # (offset, nº de bytes, bytes nuevos)
            i = j
        else:
            i += 1
    return out


def _sin_dia_b(cambios: list) -> list:
    """Los cambios sin los de la función gemela B del día de la semana, que el editor de 2001 no corrige y nosotros
    sí (en sitio, con el mismo `k`: ver `pcf2001_ajustes.anio` y `test_dia_semana_v56`)."""
    b = A.anio.DIA_B_SITIO
    return [c for c in cambios if not b <= c[0] < b + 15]


def _objetivo(clave: str) -> bytes:
    return _dll() if getattr(A.MODULOS[clave], "DLL", None) else _exe()


@pytest.mark.parametrize("ref", REFERENCIAS, ids=[p.stem for p in REFERENCIAS])
def test_igual_que_el_editor_original(ref):
    d = json.loads(ref.read_text())
    mb = _objetivo(d["clave"])
    mod = A.MODULOS[d["clave"]]
    assert mod.campos(mb) is not None, "el ajuste debería reconocer el fichero de PCF 2001"
    for caso in d["casos"]:
        nuevo = mod.aplicar(mb, caso["valores"])
        assert len(nuevo) == len(mb)
        assert _sin_dia_b(_cambios(mb, nuevo)) == caso["cambios"], f"{d['clave']} con {caso['valores']}"


def test_desplazamiento_del_dia_de_la_semana_igual_que_el_original():
    """El `k` que suma al año la rutina del día de la semana, para los 101 años, como lo calcula el original."""
    d = json.loads((DATOS / "anio.json").read_text())
    for anio, (k, temporadas) in d["desplazamientos"].items():
        assert A.anio.mejor_desplazamiento(int(anio)) == k, anio
        assert A.anio.temporadas_cubiertas(int(anio), k) == temporadas, anio


def test_todos_en_cadena_igual_que_el_original():
    """Los cinco ajustes del ejecutable aplicados por el original uno tras otro = nuestro `aplicar` del paquete
    (salvo el VirtualSize de .text y .rdata, que el nuestro amplía para cubrir las cuevas)."""
    d = json.loads((DATOS / "_todos.json").read_text())
    mb = _exe()
    nuevo = A.aplicar(mb, d["valores"])
    solo_cuerpo = [c for c in _sin_dia_b(_cambios(mb, nuevo)) if c[0] >= 0x400]
    assert solo_cuerpo == d["cambios"]
    for clave, valores in d["valores"].items():
        leidos = {c["clave"]: c["valor"] for c in A.MODULOS[clave].campos(nuevo)}
        for k, v in valores.items():
            assert leidos[k] == v, f"{clave}.{k}"


def test_cuevas_cubiertas_por_el_virtualsize():
    from houdini_engine.formats.pcf7_ajustes.pe import Exe
    mb = _exe()
    nuevo = A.aplicar(mb, json.loads((DATOS / "_todos.json").read_text())["valores"])
    s = {x["nombre"]: x for x in Exe(nuevo).secciones}
    assert s[".text"]["vs"] >= 6721504 + 14 - s[".text"]["raw"]
    assert s[".rdata"]["vs"] > 7480320 - s[".rdata"]["raw"]
    assert all(x["vs"] <= max(x["rs"], Exe(mb).secciones[i]["vs"]) for i, x in enumerate(Exe(nuevo).secciones))


def test_todos_los_ajustes_reconocen_pcf2001():
    for clave, mod in A.MODULOS.items():
        assert mod.campos(_objetivo(clave)) is not None, clave


def test_pcf2000_no_se_reconoce():
    """El manager.exe y la gfxwin.dll de PCF 2000 son otros programas: ningún ajuste se ofrece ni escribe."""
    for d in _DIRS:
        exe, dll = d.parent / "PCF2000" / "manager.exe", d.parent / "PCF2000" / "gfxwin.dll"
        if exe.exists() and dll.exists():
            break
    else:
        pytest.skip("sin gamedata de PCF 2000")
    mb, gfx = exe.read_bytes(), dll.read_bytes()
    assert A.info(mb, dlls={"gfxwin.dll": gfx}) == []
    puesto = {"anio": {"anio": 2026}, "comunitarios": {"paises": [22]}, "salarios": {"multiplicador": 2.0},
              "extracomunitarios": {"ESPANA_plantilla": 3}, "comunitarios_liga": {"ESPANA": [3]}}
    assert A.aplicar(mb, puesto) == mb
    assert A.aplicar_dlls({"gfxwin.dll": gfx}, {"gfxwin": {"corregir": True}}) == {}


def test_un_ejecutable_desconocido_no_se_toca():
    raro = bytes(8_000_000)
    for mod in A.MODULOS.values():
        with pytest.raises(ValueError):
            mod.campos(raro)
    # un MZ con los huecos ocupados o el código cambiado tampoco
    mb = bytearray(_exe())
    mb[808234] ^= 0xFF                          # función de comunitarios
    mb[4281818] ^= 0xFF                         # rutina del día de la semana
    for clave in ("comunitarios", "anio", "salarios"):
        assert A.MODULOS[clave].campos(bytes(mb)) is None, clave


def test_gfxwin_va_y_vuelve():
    dll = _dll()
    puesta = A.aplicar_dlls({"gfxwin.dll": dll}, {"gfxwin": {"corregir": True}})["gfxwin.dll"]
    assert A.gfxwin.estado(puesta) is True
    quitada = A.gfxwin.aplicar(puesta, {"corregir": False})
    assert _cambios(dll, quitada) == [c for c in _cambios(dll, quitada) if c[0] < 0x400]   # solo el VirtualSize


def _arreglos_houdini(mb: bytes) -> bytes:
    """Lo que Houdini ya escribe en el manager.exe de 2001 (`pcf2000.mod_file_map`): nombres de competición,
    divisiones (y su calendario compilado), economía (merchandising, precios, fechas de pretemporada, ojeador),
    continentes, copas europeas y promedios."""
    nombres = {"primera/name": "Liga Houdini"}
    mb = PM.apply_competitions(mb, nombres)
    divs = PM.read_divisions(mb, "2001")
    p, l, codes = divs[0]
    mb = PM.set_divisions(mb, "2001", [(p, l, codes[::-1])])
    mb = PM.apply_extras(mb, "2001", {"prices": {"0": 9999}, "dates": {"0": {"day": 2, "month": 7}},
                                       "merch": {}, "scout": True})
    cont = PM.read_continents(mb)
    k = sorted(cont)[0]
    mb = PM.set_continents(mb, {k: list(reversed(cont[k]))})
    ec = PM.eurocups_read(mb)[0]
    mb = PM.eurocups_write(mb, {ec["key"]: list(reversed(ec["pointers"]))})
    prom = PM.promedios_read(mb)[0]
    mb = PM.promedios_write(mb, [{**prom, "pts": prom["pts"] + 1}])
    return mb


def test_no_pisan_los_arreglos_de_houdini():
    """En la descarga los ajustes van DESPUÉS de lo que ya escribe Houdini. Con cada caso encima: los bytes de
    Houdini siguen intactos y volver a pasar lo de Houdini no cambia nada."""
    mb = _exe()
    arreglado = _arreglos_houdini(mb)
    nuestros = _cambios(mb, arreglado)
    assert nuestros
    for ref in REFERENCIAS:
        d = json.loads(ref.read_text())
        if getattr(A.MODULOS[d["clave"]], "DLL", None):
            continue
        for caso in d["casos"]:
            puesto = {d["clave"]: caso["valores"]}
            nuevo = A.aplicar(arreglado, puesto)
            assert A.MODULOS[d["clave"]].campos(arreglado) is not None, d["clave"]
            for off, _viejo, hecho in nuestros:
                assert nuevo[off:off + len(hecho) // 2].hex() == hecho, \
                    f"{d['clave']} con {caso['valores']} pisa lo de Houdini en {off}"
            assert _arreglos_houdini_otra_vez(nuevo) == nuevo, f"{d['clave']}: lo de Houdini ya no consta"
            # y el ajuste es el mismo que sobre el ejecutable de fábrica
            assert [c for c in _cambios(arreglado, nuevo) if c[0] >= 0x400] == \
                [c for c in _cambios(mb, A.aplicar(mb, puesto)) if c[0] >= 0x400]


def _arreglos_houdini_otra_vez(mb: bytes) -> bytes:
    """Lo mismo que `_arreglos_houdini` pero con valores fijos (no relativos a lo que hay): repetirlo no cambia nada
    si los bytes de Houdini siguen en su sitio."""
    orig = _exe()
    nombres = {"primera/name": "Liga Houdini"}
    mb = PM.apply_competitions(mb, nombres)
    p, l, codes = PM.read_divisions(orig, "2001")[0]
    mb = PM.set_divisions(mb, "2001", [(p, l, codes[::-1])])
    mb = PM.apply_extras(mb, "2001", {"prices": {"0": 9999}, "merch": {}, "scout": True})
    cont = PM.read_continents(orig)
    k = sorted(cont)[0]
    mb = PM.set_continents(mb, {k: list(reversed(cont[k]))})
    ec = PM.eurocups_read(orig)[0]
    mb = PM.eurocups_write(mb, {ec["key"]: list(reversed(ec["pointers"]))})
    prom = PM.promedios_read(orig)[0]
    mb = PM.promedios_write(mb, [{**prom, "pts": prom["pts"] + 1}])
    return mb


def test_todos_a_la_vez_no_se_pisan():
    """Todos los ajustes juntos, en una pasada y encima de lo de Houdini (como en la descarga): cada uno vuelve a
    leerse con lo que se le pidió y lo de Houdini sigue intacto. Comparten la zona del final de .text (comunitarios
    6718659, por liga 6719683, cupos 6720707, día de la semana 6721504): aquí se vería si uno cae encima de otro."""
    mb = _exe()
    arreglado = _arreglos_houdini(mb)
    pedido = {}
    for ref in REFERENCIAS:
        d = json.loads(ref.read_text())
        if getattr(A.MODULOS[d["clave"]], "DLL", None):
            continue
        caso = max(d["casos"], key=lambda c: (len(c["cambios"]), len(c["valores"])))
        pedido[d["clave"]] = caso["valores"]
    nuevo = A.aplicar(arreglado, pedido)
    assert _arreglos_houdini_otra_vez(nuevo) == nuevo
    for clave, valores in pedido.items():
        leidos = {c["clave"]: c["valor"] for c in A.MODULOS[clave].campos(nuevo) or []}
        assert leidos, f"{clave} ya no se reconoce con todo aplicado"
        for k, v in valores.items():
            assert leidos[k] == (sorted(set(v)) if isinstance(v, list) else v), f"{clave}.{k}"
    # cada ajuste escribe exactamente lo mismo que si fuera solo
    for clave, valores in pedido.items():
        solo = [c for c in _cambios(mb, A.MODULOS[clave].aplicar(mb, valores))]
        for off, _v, puesto in solo:
            assert nuevo[off:off + len(puesto) // 2].hex() == puesto, f"{clave} pisado en {off}"


def test_info_con_lo_puesto_en_el_mod():
    mb, dll = _exe(), _dll()
    info = A.info(mb, {"anio": {"anio": 2026}, "gfxwin": {"corregir": True}}, dlls={"GFXWIN.DLL": dll},
                  nombres={22: "España (juego)"})
    por = {g["clave"]: g for g in info}
    assert set(por) == set(A.MODULOS)
    c = por["anio"]["campos"][0]
    assert (c["valor"], c["detectado"], c["custom"]) == (2026, 2000, True)
    assert por["gfxwin"]["campos"][0]["valor"] is True
    pais = next(o for o in por["comunitarios"]["campos"][0]["opciones"] if o["valor"] == 22)
    assert pais["texto"] == "España (juego)"
    cupos = {c["clave"]: c["valor"] for c in por["extracomunitarios"]["campos"]}
    assert cupos["ESPANA_plantilla"] == 5 and cupos["ESPANA_alineados"] == 3
    assert cupos["INGLATERRA_plantilla"] == A.extracomunitarios.SIN_LIMITE


def test_un_solo_campo_de_cupo_conserva_el_otro():
    """La pantalla manda un campo cada vez: pedir solo los alineados deja la plantilla como estaba."""
    mb = _exe()
    nuevo = A.extracomunitarios.aplicar(mb, {"ESPANA_alineados": 4})
    assert A.extracomunitarios.estado(nuevo) == {"ESPANA": (5, 4)}
    nuevo = A.extracomunitarios.aplicar(nuevo, {"PORTUGAL_plantilla": 7})
    assert A.extracomunitarios.estado(nuevo) == {"ESPANA": (5, 4), "PORTUGAL": (7, 4)}
