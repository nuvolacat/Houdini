"""Logros de PC Basket 4.5 con partidas guardadas hechas a mano según el formato (no hay partidas reales en el CD)."""
from houdini_engine.formats import pcbasket45_logros as L


def _partida(humano=3, manager=b"Jordi"):
    d = bytearray(L.RESULTADOS + L.JORNADAS * L.N_ACB + 4)
    d[0:4] = (1996).to_bytes(4, "little")
    d[L.TITULOS:L.TITULOS + 4] = L.TITULOS_1996
    for t in range(L.N_EQUIPOS):
        b = L.EQUIPOS + t * L.LARGO_EQUIPO
        nombre = manager if t == humano else b" Ordenador "
        d[b + L.MANAGER:b + L.MANAGER + len(nombre)] = nombre
        for k in range(12):
            p = b + L.PLANTILLA + k * L.LARGO_JUGADOR
            d[p], d[p + 1] = k, t
    # calendario: jornada r, partido k → equipos 2k y 2k+1 (basta para contar)
    for r in range(L.JORNADAS):
        for k in range(L.POR_JORNADA):
            c = L.CALENDARIO + r * L.N_ACB + 2 * k
            d[c], d[c + 1] = 2 * k, 2 * k + 1
    pos = L.PLAYOFFS
    for n in (3, 3, 3, 3, 5, 5, 5):
        d[pos + 2:pos + 2 + 4 * n] = b"\xff" * (4 * n)
        pos += 2 + 4 * n
    d[-4:] = bytes([0xFF, 0xFF, 0, L.MARCA_EUROPA])
    return d


def _juega(d, ganar_todo=True, jornadas=L.JORNADAS):
    for r in range(jornadas):
        for k in range(L.POR_JORNADA):
            sc = L.RESULTADOS + r * L.N_ACB + 2 * k
            d[sc], d[sc + 1] = (70, 80) if ganar_todo else (80, 70)      # gana el visitante (2k+1): el 3 gana


def test_sin_humano_no_hay_logros():
    assert L.evalua(bytes(_partida(manager=b" Ordenador "))) == set()
    assert L.evalua(b"corta") == set()


def test_victoria_fichaje_y_venta():
    d = _partida()
    assert L.evalua(bytes(d)) == set()
    _juega(d, jornadas=1)
    assert L.evalua(bytes(d)) == {"primera_victoria"}
    # el humano (3) ficha al jugador 0 del equipo 5 y el 7 se queda uno suyo
    b = L.EQUIPOS + 3 * L.LARGO_EQUIPO + L.PLANTILLA
    d[b + 1] = 5
    b7 = L.EQUIPOS + 7 * L.LARGO_EQUIPO + L.PLANTILLA
    d[b7 + 1] = 3
    assert {"fichaje", "venta"} <= L.evalua(bytes(d))
    d[b + 1] = L.ESTRELLAS_NBA
    assert "sueno_americano" in L.evalua(bytes(d))


def test_temporada_entera_playoffs_y_titulos():
    d = _partida(humano=8)              # Leyma Coruña: equipo 8 (local en su partido): pierde siempre aquí
    _juega(d, ganar_todo=False)         # gana el local: 8 gana todo
    r = L.evalua(bytes(d))
    assert "mano_hierro" in r and "primera_victoria" in r
    d[L.TITULOS:L.TITULOS + 4] = bytes([0, 8, 0, 3])           # temporada siguiente: campeón el 8
    d[-4:] = bytes([8, 2, 0, L.MARCA_EUROPA])                    # y de Europa
    r = L.evalua(bytes(d))
    assert {"liga", "liga_coruna", "europa", "europa_coruna", "playoffs"} <= r


def test_lideres_al_terminar():
    d = _partida(humano=3)
    _juega(d)
    p = L.EQUIPOS + 3 * L.LARGO_EQUIPO + L.PLANTILLA + L.ESTAD_LIGA
    d[p + 2 * L.E_T3] = 200                     # 600 puntos
    d[p + 2 * L.E_TAP] = 90
    d[p + 2 * L.E_REB] = 250
    r = L.evalua(bytes(d))
    assert {"max_anotador", "max_taponador", "max_reboteador"} <= r
    assert len(L.LOGROS) == 13
