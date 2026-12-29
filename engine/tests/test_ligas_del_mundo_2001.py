"""Ajustes de PCF 2001 inspirados en el mod «Ligas del Mundo» (queque): plazas europeas por país y premios europeos.

Código y valores propios: se comprueba que cada ajuste lee lo de fábrica, escribe SOLO sus bytes, vuelve atrás y no
se mezcla con los demás ajustes ni con lo que ya escribe Houdini."""
from __future__ import annotations

import struct
import os
from pathlib import Path

import pytest

from houdini_engine.formats import pcf2001_ajustes as A
from houdini_engine.formats.pcf2001_ajustes import plazas_europeas as PE, premios_europeos as PR

_RAIZ = Path(__file__).resolve().parents[2]
_DIRS = [_RAIZ / "gamedata" / "PCF2001", Path(os.environ.get("HOUDINI_GAMEDATA") or _RAIZ / "gamedata") / "PCF2001"]


def _exe() -> bytes:
    for d in _DIRS:
        p = d / "manager.exe"
        if p.exists():
            return p.read_bytes()
    pytest.skip("sin gamedata de PCF 2001")


def _difs(a: bytes, b: bytes) -> list[int]:
    return [i for i in range(len(a)) if a[i] != b[i]]


def _valores(mb: bytes, mod) -> dict:
    return {c["clave"]: c["valor"] for c in mod.campos(mb)}


# ── plazas europeas ────────────────────────────────────────────────────────────────────────────────────────────
def test_plazas_de_fabrica():
    v = _valores(_exe(), PE)
    assert len(v) == 117                                   # 119 bloques menos los 2 `xor eax,eax`
    assert v["ce_26"] == 2 and v["uefa_26"] == 7 and v["int_26"] == 6      # Grecia (regla propia en UEFA/Intertoto)
    assert v["ce_18"] == 3                                  # Dinamarca, 3 en Copa de Europa
    assert v["ce_47"] == 5 and v["uefa_47"] == 8               # Portugal: regla propia del juego
    assert all(0 <= x <= 10 for x in v.values())


def test_plazas_escribe_solo_su_byte_y_vuelve():
    mb = _exe()
    nuevo = PE.aplicar(mb, {"uefa_19": 4, "ce_26": 3})
    d = _difs(mb, nuevo)
    assert len(d) == 2
    v = _valores(nuevo, PE)
    assert v["uefa_19"] == 4 and v["ce_26"] == 3
    fab = {c["clave"]: c["fabrica"] for c in PE.campos(mb)}
    atras = PE.aplicar(nuevo, {"uefa_19": fab["uefa_19"], "ce_26": fab["ce_26"]})
    assert atras == mb


def test_plazas_regla_del_juego_se_puede_cambiar_y_recuperar():
    mb = _exe()
    fab = _valores(mb, PE)["uefa_26"]
    assert fab > PE.MAX
    tres = PE.aplicar(mb, {"uefa_26": 3})
    assert _valores(tres, PE)["uefa_26"] == 3
    assert PE.aplicar(tres, {"uefa_26": fab}) == mb
    with pytest.raises(ValueError):
        PE.aplicar(mb, {"uefa_19": 9})


def test_plazas_desconocido_no_se_toca():
    mb = bytearray(_exe())
    o = PE._TABLA[5][2]
    mb[o - 1] = 0x90
    assert PE.campos(bytes(mb)) is None


# ── premios europeos ───────────────────────────────────────────────────────────────────────────────────────────
def test_premios_de_fabrica_y_al_doble():
    mb = _exe()
    assert _valores(mb, PR) == {"ce": 1.0, "uefa": 1.0}
    doble = PR.aplicar(mb, {"ce": 2.0})
    assert _valores(doble, PR) == {"ce": 2.0, "uefa": 1.0}
    assert len(_difs(mb, doble)) <= 4 * 20
    final = struct.unpack_from("<f", doble, 0x21C3F0)[0]
    assert final == 2120e6
    assert PR.aplicar(doble, {"ce": 1.0}) == mb


def test_premios_uefa_por_separado():
    mb = _exe()
    n = PR.aplicar(mb, {"uefa": 1.5})
    assert _valores(n, PR) == {"ce": 1.0, "uefa": 1.5}
    assert struct.unpack_from("<f", n, 0x2285EA)[0] == 600e6


# ── juntos ─────────────────────────────────────────────────────────────────────────────────────────────────────
def test_con_los_demas_ajustes_no_se_pisan():
    mb = _exe()
    pedido = {"plazas_europeas": {"ce_50": 3, "int_44": 0}, "premios_europeos": {"ce": 2.0, "uefa": 2.0},
              "salarios": {"multiplicador": 2.0}, "anio": {"anio": 2026}}
    todo = A.aplicar(mb, pedido)
    assert _valores(todo, PE)["ce_50"] == 3 and _valores(todo, PE)["int_44"] == 0
    assert _valores(todo, PR) == {"ce": 2.0, "uefa": 2.0}
    solo = A.aplicar(mb, {"salarios": {"multiplicador": 2.0}, "anio": {"anio": 2026}})
    for i in _difs(mb, solo):
        assert todo[i] == solo[i]


def test_info_los_ofrece():
    claves = {g["clave"] for g in A.info(_exe())}
    assert {"plazas_europeas", "premios_europeos"} <= claves


# ── Copa de la Liga: fechas de fin de temporada ─────────────────────────────────────────────────────────────────
from houdini_engine.formats.pcf2001_ajustes import fin_temporada as FT  # noqa: E402


def test_fechas_de_fabrica():
    v = _valores(_exe(), FT)
    assert v["adelantar"] is False
    assert v["r1_ida"] == "15/05" and v["r8_vuelta"] == "23/07"
    assert [v[FT._clave(i)] for i in range(16)] == [FT._texto(*f) for f in FT.FABRICA]


def test_adelantar_toca_solo_dia_y_mes_y_vuelve():
    mb = _exe()
    n = FT.aplicar(mb, {"adelantar": True})
    v = _valores(n, FT)
    assert v["adelantar"] is True and v["r8_vuelta"] == "15/06"
    for i in _difs(mb, n):
        rel = (i - FT.PRIMERO) % FT.PASO
        assert FT.PRIMERO <= i < FT.PRIMERO + FT.PASO * FT.N and rel in (6, 13), hex(i)
    assert FT.aplicar(n, {"adelantar": False}) == mb


def test_fecha_suelta_y_validacion():
    mb = _exe()
    n = FT.aplicar(mb, {"r3_vuelta": "07/06"})
    assert _valores(n, FT)["r3_vuelta"] == "07/06" and len(_difs(mb, n)) == 2
    for malo in ("31/06", "hoy", "0/5"):
        with pytest.raises(ValueError):
            FT.aplicar(mb, {"r1_ida": malo})


def test_ninguna_fecha_antes_del_15_de_mayo():
    """Con la Copa de la Liga empezando el 08/05 (el calendario de la 1.26.1224.0955) el exe de Windows se para en la
    jornada 33 («La aplicación no puede continuar»); empezando el 15/05, como de fábrica, la temporada sigue."""
    assert min((m, d) for d, m in FT.ADELANTADO) == (5, 15)
    assert FT.ADELANTADO[-1] == (15, 6)
    assert min((m, d) for d, m in FT.FABRICA) == (5, 15)
    mb = _exe()
    for malo in ("08/05", "14/05", "01/04"):
        with pytest.raises(ValueError, match="15/05"):
            FT.aplicar(mb, {"r1_ida": malo})
    with pytest.raises(ValueError, match="15/05"):
        FT.normaliza({}, {"r2_ida": "10/05"})
    assert _valores(FT.aplicar(mb, {"r1_ida": "15/05"}), FT)["r1_ida"] == "15/05"


def test_calendario_propio_en_orden_y_con_huecos():
    """Ronda a ronda: las 4 primeras, de dos en dos con las mismas fechas (dos grupos en paralelo, como de fábrica); el
    resto, seguidas y sin solapes, con al menos 2 días entre partidos (de fábrica también hay un hueco de 2)."""
    import datetime as dt
    a = FT.ADELANTADO
    assert a[0:4] == a[4:8]
    serie = [dt.date(2001, m, d) for d, m in a[0:4] + a[8:]]
    assert all((y - x).days >= 2 for x, y in zip(serie, serie[1:]))


def test_partida_con_el_calendario_viejo_sale_marcada_y_se_rehace():
    """Un exe con el calendario viejo (desde el 08/05) enseña la casilla marcada; volver a aplicarla pone el bueno."""
    mb = _exe()
    viejo = bytearray(mb)
    for i, (d, m) in enumerate(FT.ADELANTADO_VIEJO):
        o = FT._sitio(i)
        viejo[o + 6], viejo[o + 13] = d, m
    viejo = bytes(viejo)
    assert _valores(viejo, FT)["adelantar"] is True
    n = FT.aplicar(viejo, {"adelantar": True})
    assert _valores(n, FT)["r1_ida"] == "15/05" and n == FT.aplicar(mb, {"adelantar": True})


def test_fechas_con_el_anio_cambiado():
    """El año de esas fechas lo mueve «Año de comienzo»: los dos ajustes conviven sin pisarse."""
    mb = _exe()
    todo = A.aplicar(mb, {"anio": {"anio": 2026}, "fin_temporada": {"adelantar": True}})
    v = _valores(todo, FT)
    assert v["adelantar"] is True
    solo = A.aplicar(mb, {"anio": {"anio": 2026}})
    for i in _difs(mb, solo):
        assert todo[i] == solo[i]


def test_info_ensena_las_fechas_que_quedarian():
    """La casilla es un preajuste: `info` tiene que enseñar las 16 fechas nuevas, no solo la casilla marcada."""
    mb = _exe()
    g = next(x for x in A.info(mb, {"fin_temporada": {"adelantar": True}}) if x["clave"] == "fin_temporada")
    v = {c["clave"]: c for c in g["campos"]}
    assert v["adelantar"]["valor"] is True and v["r8_vuelta"]["valor"] == "15/06" and v["r8_vuelta"]["custom"]
    assert v["r8_vuelta"]["detectado"] == "23/07"


def test_normaliza_casilla_y_fechas_sueltas():
    # como la API: primero guarda lo pedido y luego llama a `normaliza` con lo guardado y lo pedido
    f = FT.normaliza({"adelantar": True, "r3_ida": "01/05"}, {"adelantar": True})
    assert f == {"adelantar": True}
    f = FT.normaliza({**f, "r2_ida": "1/6"}, {"r2_ida": "1/6"})
    assert f == {"adelantar": True, "r2_ida": "01/06"}
    # la API ya ha quitado «adelantar» (vuelve a lo de fábrica) antes de llamar: quedan solo las sueltas
    assert FT.normaliza({"r2_ida": "01/06"}, {"adelantar": False}) == {}
    assert FT.normaliza({"r1_ida": "15/05"}, {"r1_ida": "15/05"}) == {}                 # igual que de fábrica: no cuenta
