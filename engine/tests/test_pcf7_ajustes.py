"""Ajustes del MANAGER.EXE de PCF7 (`formats/pcf7_ajustes`).

Cada ajuste se comprueba contra REFERENCIAS sacadas del editor HTML de PCF7 v7.6 que compartió la
comunidad: se ejecutó su código original con varios valores sobre el MANAGER.EXE de PCF7 con la
extensión y se guardaron sus cambios (`tests/data/pcf7_ajustes/*.json`; offset, nº de bytes y bytes nuevos; los de fábrica no se guardan). Aquí se aplica
lo mismo con nuestro código y tiene que salir IDÉNTICO, byte a byte.
"""
import json
import os
from pathlib import Path

import pytest

from houdini_engine.formats import pcf7_ajustes as A
from houdini_engine.formats import pcf7_manager as PM

_RAIZ = Path(__file__).resolve().parents[2]
_CANDIDATOS = [_RAIZ / "gamedata" / "FUTBOL7" / "MANAGER.EXE",
               Path(os.environ.get("HOUDINI_GAMEDATA") or _RAIZ / "gamedata") / "FUTBOL7" / "MANAGER.EXE"]
DATOS = Path(__file__).parent / "data" / "pcf7_ajustes"


def _exe() -> bytes:
    for p in _CANDIDATOS:
        if p.exists():
            return p.read_bytes()
    pytest.skip("sin gamedata de PCF7")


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


REFERENCIAS = sorted(DATOS.glob("*.json"))


@pytest.mark.parametrize("ref", REFERENCIAS, ids=[p.stem for p in REFERENCIAS])
def test_igual_que_el_editor_original(ref):
    mb = _exe()
    d = json.loads(ref.read_text())
    mod = A.MODULOS[d["clave"]]
    assert mod.campos(mb) is not None, "el ajuste debería reconocer el MANAGER.EXE de PCF7"
    for caso in d["casos"]:
        valores = caso["valores"]
        if d["clave"] == "anio" and "dia_semana" not in valores:
            valores = {**valores, "dia_semana": False}    # el editor original no corrige el día de la semana
        nuevo = mod.aplicar(mb, valores)
        assert len(nuevo) == len(mb)
        assert _cambios(mb, nuevo) == caso["cambios"], f"{d['clave']} con {caso['valores']}"


def test_todos_los_ajustes_reconocen_el_manager_de_pcf7():
    mb = _exe()
    for clave, mod in A.MODULOS.items():
        assert mod.campos(mb) is not None, clave


def test_un_ejecutable_desconocido_no_se_toca():
    raro = bytes(1_000_000)
    for mod in A.MODULOS.values():
        with pytest.raises(ValueError):
            mod.campos(raro)


def test_no_pisan_los_arreglos_de_houdini():
    """En la descarga, los arreglos de Houdini (`pcf7_manager.ARREGLOS`) se aplican ANTES que los ajustes, que
    buscan su hueco a partir del VirtualSize ya ampliado. Aplicado cada caso encima del ejecutable arreglado: los
    bytes de los arreglos siguen intactos y volver a pasar los arreglos no cambia nada."""
    mb = _exe()
    arreglado, hechos = PM.arregla_fallos(mb)
    assert hechos
    nuestros = [c for c in _cambios(mb, arreglado)]
    for ref in REFERENCIAS:
        d = json.loads(ref.read_text())
        mod = A.MODULOS[d["clave"]]
        for caso in d["casos"]:
            nuevo = A.aplicar(arreglado, {d["clave"]: caso["valores"]})
            for off, _viejo, puesto in nuestros:
                assert nuevo[off:off + len(puesto) // 2].hex() == puesto or off < 0x400, \
                    f"{d['clave']} con {caso['valores']} pisa un arreglo de Houdini en 0x{off:x}"
            assert PM.arregla_fallos(nuevo)[1] == [], f"{d['clave']}: tras el ajuste, los arreglos ya no constan"


def test_todos_a_la_vez_no_se_pisan():
    """Todos los ajustes juntos, en una sola pasada y encima de los arreglos (como en la descarga): cada uno
    vuelve a leerse con lo que se le pidió. Varios usan huecos fijos al final de .text y extracomunitarios busca
    el suyo: aquí se vería si uno cae encima de otro."""
    mb = _exe()
    arreglado, _ = PM.arregla_fallos(mb)
    pedido = {}
    for ref in REFERENCIAS:
        d = json.loads(ref.read_text())
        caso = max(d["casos"], key=lambda c: (len(c["cambios"]), len(c["valores"])))
        pedido[d["clave"]] = {k: v for k, v in caso["valores"].items() if (d["clave"], k) not in A.OCULTOS}
    nuevo = A.aplicar(arreglado, pedido)
    assert PM.arregla_fallos(nuevo)[1] == []
    for clave, valores in pedido.items():
        leidos = {c["clave"]: c["valor"] for c in A.MODULOS[clave].campos(nuevo) or []}
        assert leidos, f"{clave} ya no se reconoce con todo aplicado"
        for k, v in valores.items():
            if k in leidos and not isinstance(v, list):
                assert leidos[k] == v or (isinstance(v, float) and abs(leidos[k] - v) < 1e-3), \
                    f"{clave}.{k}: pedido {v}, leído {leidos[k]}"


def test_dia_de_la_semana_va_y_vuelve():
    """«Corregir el día de la semana» (`anio.dia_semana`, en pruebas y desmarcada por defecto): con el año cambiado reescribe en sitio los 15
    bytes del ajuste de mes de Zeller de las DOS funciones gemelas sumando `k` al año (mismo criterio que el editor
    de 2001, con base 1999); sin él, vuelven los de fábrica. No toca nada más ni lo que escribe el ajuste del año."""
    from houdini_engine.formats.pcf2001_ajustes.anio import mejor_desplazamiento, temporadas_cubiertas
    an = A.MODULOS["anio"]
    mb = _exe()
    assert an.dia_semana(mb) == 0
    solo_anio = an.aplicar(mb, {"anio": 2026, "dia_semana": False})
    con_dia = an.aplicar(mb, {"anio": 2026, "dia_semana": True})
    # desde el 15-dic-2026 NO se aplica sola (lo reportó la comunidad): cambiar solo el año deja la rutina de fábrica
    assert an.aplicar(mb, {"anio": 2026}) == solo_anio
    k = mejor_desplazamiento(2026, 1999)
    assert k != 0 and temporadas_cubiertas(2026, k, 1999) == 60
    cambiado = _cambios(solo_anio, con_dia)
    assert cambiado and all(any(s <= c[0] < s + 15 for s in an.DIA_SITIOS) for c in cambiado)
    for s in an.DIA_SITIOS:
        assert con_dia[s:s + 15] == bytes(
            [0x0F, 0xBF, 0x36, 0x83, 0xC6, k & 0xFF, 0x3C, 0x03, 0x7D, 0x04, 0x83, 0xC0, 0x0C, 0x4E, 0x40])
    assert an.dia_semana(con_dia) == k
    leidos = {c["clave"]: c["valor"] for c in an.campos(con_dia)}
    assert leidos == {"anio": 2026, "dia_semana": True}
    assert an.aplicar(con_dia, {"dia_semana": False}) == solo_anio
    # con el año de fábrica no hay nada que corregir
    assert an.aplicar(mb, {"dia_semana": True}) == mb
    # un ejecutable con solo la A corregida (antes de corregir también la B) se reconoce y se completa
    solo_a = bytearray(con_dia)
    solo_a[an.DIA_B_SITIO:an.DIA_B_SITIO + 15] = an.DIA_ORIGINAL
    assert an.dia_semana(bytes(solo_a)) == k
    assert an.aplicar(bytes(solo_a), {"dia_semana": True}) == con_dia
    # la B con otro k que la A: no se reconoce
    otra = bytearray(con_dia)
    otra[an.DIA_B_SITIO + 5] = (k + 1) & 0xFF
    assert an.dia_semana(bytes(otra)) is None


def test_dia_de_la_semana_no_pisa_los_arreglos_ni_otros_ajustes():
    mb = _exe()
    arreglado, _ = PM.arregla_fallos(mb)
    an = A.MODULOS["anio"]
    nuevo = A.aplicar(arreglado, {"anio": {"anio": 2030, "dia_semana": True}})
    assert PM.arregla_fallos(nuevo)[1] == []
    fuera = [c for c in _cambios(A.aplicar(arreglado, {"anio": {"anio": 2030}}), nuevo)
             if not any(s <= c[0] < s + 15 for s in an.DIA_SITIOS)]
    assert fuera == []
    for ref in REFERENCIAS:
        d = json.loads(ref.read_text())
        for caso in d["casos"]:
            for off, n, _nuevos in caso["cambios"]:
                for s in an.DIA_SITIOS:
                    assert off + n <= s or off >= s + 15, d["clave"]
    # los arreglos de fallos tampoco escriben en las dos funciones
    for s in an.DIA_SITIOS:
        assert arreglado[s:s + 15] == mb[s:s + 15]
