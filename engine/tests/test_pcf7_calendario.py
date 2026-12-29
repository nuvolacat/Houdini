"""El calendario compilado de las ligas extranjeras de PCF 7 Plus (foro)."""
import json
import pathlib
import struct

from houdini_engine.formats import pcf7_manager as M

TAM = 4939776
REF = pathlib.Path(M.__file__).parent.parent / "refdata" / "pcf7_calendario.json"


def test_el_mapa_cubre_las_doce_ligas_extranjeras():
    d = json.loads(REF.read_text(encoding="utf-8"))[str(TAM)]
    extranjeras = {off: n for pais, _l, off, n in M.DIVISIONS if pais != 22}
    assert set(map(int, d)) == set(extranjeras)
    for off, plazas in d.items():
        assert len(plazas) == extranjeras[int(off)]
        assert all(plazas), "todas las plazas tienen partidos compilados"
        for offs in plazas:
            assert all(0x1000 <= o < 0x400000 for o in offs), "los inmediatos están en el código"


def test_pon_plaza_lleva_el_club_a_su_calendario():
    cal = M._calendario()
    off = 0x49D994                      # Premier League
    plazas = cal[off]
    b = bytearray(TAM)
    viejos = list(range(301, 321))
    struct.pack_into("<20H", b, off, *viejos)
    for i, offs in enumerate(plazas):
        for co in offs:
            struct.pack_into("<H", b, co, viejos[i])
    M._pon_plaza(b, off, 3, 999)
    assert struct.unpack_from("<H", b, off + 6)[0] == 999
    assert all(struct.unpack_from("<H", b, co)[0] == 999 for co in plazas[3])
    assert all(struct.unpack_from("<H", b, co)[0] == viejos[4] for co in plazas[4]), "las demás plazas no se tocan"
