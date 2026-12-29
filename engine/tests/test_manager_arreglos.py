"""Arreglos de fallos del juego original en el MANAGER.EXE de PCF7 que generan los mods (foro)."""
from pathlib import Path

import pytest

from houdini_engine.formats import pcf7_manager as PM

EXE = Path(__file__).resolve().parents[2] / "gamedata" / "FUTBOL7" / "MANAGER.EXE"


def _exe():
    if not EXE.exists():
        pytest.skip("sin gamedata de PCF7")
    return EXE.read_bytes()


def test_se_aplica_al_manager_de_pcf7():
    mb = _exe()
    nuevo, hechos = PM.arregla_fallos(mb)
    assert len(hechos) == len(PM.ARREGLOS), "el MANAGER.EXE de PCF7 debería llevar todos los arreglos"
    off, orig, nuevos, _ = PM.ARREGLOS[0]
    assert nuevo[off:off + len(nuevos)] == nuevos and len(nuevo) == len(mb)
    # solo cambian los bytes de los arreglos (y el VirtualSize de .text, que queda en el mayor de los pedidos)
    partes = [p for a in PM.ARREGLOS for p in (a[0] if isinstance(a[0], list) else [a[:3]])]
    codigo = [(o, v, n) for o, v, n in partes if v is not None]
    vs = max(n for _o, v, n in partes if v is None)
    assert int.from_bytes(nuevo[0x208:0x20C], "little") == vs
    cambios = sum(1 for _o, v, n in codigo for a, b in zip(v, n) if a != b)
    cambios += sum(1 for a, b in zip(mb[0x208:0x20C], nuevo[0x208:0x20C]) if a != b)
    assert sum(1 for a, b in zip(mb, nuevo) if a != b) == cambios


def test_es_idempotente_y_no_toca_otros_ejecutables():
    nuevo, _ = PM.arregla_fallos(_exe())
    otra, hechos = PM.arregla_fallos(nuevo)
    assert otra == nuevo and not hechos
    raro = bytes(1_000_000)
    assert PM.arregla_fallos(raro) == (raro, [])


def test_un_arreglo_de_varias_partes_va_entero_o_no_va():
    """El del equipo que no existe salta a código nuevo al final de .text: si el hueco no está libre, no se toca nada."""
    partes = next(a[0] for a in PM.ARREGLOS if isinstance(a[0], list))
    b = bytearray(5_000_000)
    b[0x208:0x20C] = PM._VS_FABRICA.to_bytes(4, "little")  # la cabecera casa...
    b[partes[0][0]:partes[0][0] + len(partes[0][1])] = partes[0][1]   # ...y el salto también...
    hueco = partes[1][0]
    b[hueco] = 0xCC                                        # ...pero el hueco está ocupado
    nuevo, hechos = PM.arregla_fallos(bytes(b))
    assert nuevo == bytes(b) and not hechos
    b[hueco] = 0
    nuevo, hechos = PM.arregla_fallos(bytes(b))
    assert len(hechos) == 1 and all(nuevo[o:o + len(n)] == n for o, v, n in partes if v is not None)
    assert int.from_bytes(nuevo[0x208:0x20C], "little") == partes[2][2]


def test_convocables_con_club_que_no_existe():
    """El arreglo de 0x4afce7 va aunque el anterior no se pueda aplicar, y deja el VirtualSize
    hasta el final de su código; sobre un EXE que ya lleva el anterior, lo amplía."""
    grupos = [a[0] for a in PM.ARREGLOS if isinstance(a[0], list)]
    ultimo = grupos[-1]
    b = bytearray(5_000_000)
    b[0x208:0x20C] = PM._VS_FABRICA.to_bytes(4, "little")
    b[ultimo[0][0]:ultimo[0][0] + len(ultimo[0][1])] = ultimo[0][1]
    nuevo, hechos = PM.arregla_fallos(bytes(b))
    assert len(hechos) == 1 and int.from_bytes(nuevo[0x208:0x20C], "little") == 0x429938
    b[0x208:0x20C] = (0x429916).to_bytes(4, "little")      # ya con el arreglo anterior
    nuevo, hechos = PM.arregla_fallos(bytes(b))
    assert len(hechos) == 1 and int.from_bytes(nuevo[0x208:0x20C], "little") == 0x429938
    b[0x208:0x20C] = (0x500000).to_bytes(4, "little")      # una cabecera que no es la nuestra: no se toca
    assert PM.arregla_fallos(bytes(b)) == (bytes(b), [])
