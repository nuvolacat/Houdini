"""Cambio de año en el MANAGER.EXE de 5.0 Oro y 6.0 Oro: solo se tocan años, nunca código."""
import os
from pathlib import Path

import pytest

from houdini_engine.formats import manager_text as M

_GD = Path(os.environ.get("HOUDINI_GAMEDATA", Path(__file__).resolve().parents[2] / "gamedata"))


def _exe(ed):
    for n in ("manager.exe", "MANAGER.EXE"):
        p = _GD / ed / n
        if p.is_file():
            return p.read_bytes()
    pytest.skip(f"sin el manager.exe de {ed}")


def test_mov_a_la_pila_con_sib_no_es_un_ano():
    # 8b 54 24 10 | 89 94 24 cc 07 00 00 = mov edx,[esp+0x10] ; mov [esp+0x7cc], edx (0x7CC = 1996)
    d = bytes.fromhex("8b54241089942" "4cc070000")
    assert M._is_code_displacement(d, 7)
    assert 7 not in M._year_offsets(d, 1996)


@pytest.mark.parametrize("ed,base,n", [("pcf5oro", 1996, 830), ("pcf6oro", 1997, 68)])
def test_sitios_de_ano(ed, base, n):
    d = _exe(ed)
    assert M.year_validated(d) and M.detect_base_year(d) == base
    offs = [o for y in (base, base + 1) for o in M._year_offsets(d, y)]
    assert len(offs) == n
    if ed == "pcf5oro":
        assert 0xEB36 not in offs        # mov [esp+0x7cc], edx: hueco de pila, no el año
        b = bytearray(d)
        M.shift_years(b, 30, base)
        assert b[0xEB33:0xEB3A] == d[0xEB33:0xEB3A]
