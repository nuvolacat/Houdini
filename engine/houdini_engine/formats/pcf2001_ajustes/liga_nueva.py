"""Liga nueva de prueba: Rusia (país 50) con dos divisiones, en PCF 2001.

Código propio de Houdini (`pcf2001_ligas`): copia las dos ligas de Portugal (1018 y 1019, con sus dos clases cada
una) a una sección nueva del ejecutable y las registra como 1027 «Rusia 1» y 1028 «Rusia 2» (fábrica de
competiciones, listas de creación de partida, país activable, selector de inicio y las comprobaciones del ID de liga
que se conocen). La idea de añadir ligas parte del trabajo de queque (mod «Ligas del Mundo»); el código no.

Equipos: los RUSOS que tenga el mod, de mejor a peor media (Houdini los pasa al descargar en `valores["equipos"]`):
los 18 primeros a la 1ª y los siguientes a la 2ª. De fábrica hay 9; con «Actualizar todo» + «Ampliar» la fuente trae
los de la 1ª actual. Lo que falte hasta 36 se completa con RELLENO de países sin liga jugable (Polonia, República
Checa, Hungría), nunca de una liga jugable: el día que la fuente traiga la 2ª rusa, el relleno desaparece solo.
Apagado por defecto. Las partidas guardadas antes de activarlo no sirven: hace falta partida nueva.
"""
from __future__ import annotations

import struct

from ._comun import es_2001, exige_pe
from ..pcf7_ajustes.pe import ErrorExe

CLAVE = "liga_nueva"
TITULO = "Liga nueva (prueba): Rusia"
DESCRIPCION = ("Añade Rusia con dos divisiones de 18, que funcionan como las de Portugal. Juegan los clubes rusos del "
               "mod, de mejor a peor: para tener los de la liga actual, haz «Actualizar todo» con «Ampliar la base "
               "de datos». Las plazas que falten se completan con clubes de Polonia, República Checa y Hungría. Hace "
               "falta empezar partida nueva: las guardadas antes de activarlo no se pueden cargar. Bandera y "
               "gráficos de la liga, de momento, los de Portugal.")

PAIS = 50
IDS = {1018: 1027, 1019: 1028}
NOMBRES = {1018: "RUSIA1", 1019: "RUSIA2"}
POR_LIGA = 18
RUSOS_FABRICA = list(range(751, 760))
# relleno, en este orden: 12 polacos, 12 checos y 3 húngaros (ninguno de liga jugable)
RELLENO = (list(range(1051, 1063)) + list(range(1451, 1463)) + [1701, 1702, 1703])
SECCION = b".hdnliga"


def reparto(rusos: list[int] | None = None) -> dict[int, list[int]]:
    """{1018: 18 códigos, 1019: 18}: los rusos dados (de mejor a peor) y, hasta 36, el relleno. Sin repetir."""
    lista: list[int] = []
    for c in list(rusos if rusos else RUSOS_FABRICA) + RELLENO:
        if c not in lista:
            lista.append(int(c))
    if len(lista) < 2 * POR_LIGA:
        raise ValueError("no hay equipos suficientes para las dos divisiones")
    return {1018: lista[:POR_LIGA], 1019: lista[POR_LIGA:2 * POR_LIGA]}


def equipos(rusos: list[int] | None = None) -> list[int]:
    return [c for l in reparto(rusos).values() for c in l]


def _puesta(mb: bytes) -> bool:
    return SECCION in mb[:0x1000]


def _reconocido(mb: bytes) -> bool:
    if not es_2001(mb):
        return False
    if _puesta(mb):
        return True
    from ..pcf2001_ligas import clonador as C, registro as R
    o = C._off(mb, R.FABRICA)
    return o is not None and mb[o:o + 21] == R.FABRICA_BYTES


def campos(mb: bytes) -> list[dict] | None:
    exige_pe(mb)
    if not _reconocido(mb):
        return None
    return [{"clave": "activa", "tipo": "bool", "label": "Añadir la liga de Rusia (prueba técnica)",
             "valor": _puesta(mb), "fabrica": False,
             "help": "Apagado por defecto. Hace falta partida nueva; las guardadas antes no se pueden cargar."}]


# Plazas europeas de los países sin liga (reparto de fin de temporada, 0x619448…): el exe pide un SEGUNDO club de Copa de
# Europa a 6 países con `push país; call 0x6017b0` y lo añade a la lista que crece (ebp+0xbe4). Uno de ellos es Rusia:
# con liga propia, sus plazas salen de su clasificación y ese club sobraba (o salía repetido). Se salta su bloque entero
# (la llamada y el añadido), de 0x61948D a 0x6194C9; los otros 5 países siguen igual.
CE_EXTRA_RUSIA = 0x61948D
CE_EXTRA_RUSIA_BYTES = bytes.fromhex(
    "8d4424126aff506a328bcbe81383feff8b4604408944245803c050568944241cffd78b4c24608b16668b44241a894e048b4c241c83c408"
    "6689440afe")


def _quita_ce_extra_rusia(mb: bytes) -> bytes:
    from ..pcf2001_ligas.clonador import _off
    o = _off(mb, CE_EXTRA_RUSIA)
    n = len(CE_EXTRA_RUSIA_BYTES)
    if mb[o:o + n] != CE_EXTRA_RUSIA_BYTES:
        raise ErrorExe("Liga nueva: el reparto de plazas europeas no es el conocido (0x61948d).")
    b = bytearray(mb)
    b[o:o + n] = b"\xeb" + bytes([n - 2]) + b"\x90" * (n - 2)      # jmp corto al bloque siguiente
    return bytes(b)


# Clubes del país nuevo repetidos en Europa: las casillas fijas de los países sin liga (Copa de Europa, Intertoto y
# UEFA) las sigue llenando el exe con un club al azar de ese país (0x601880), que solo descarta los que él mismo ya
# eligió (0x6017d0). Los clasificados por la liga nueva van por otro camino (las listas ebp+0xbe4 / +0xbec y el
# conjunto de clasificados ebp+4), así que el azar podía coger uno de ellos. Se desvía 0x6017d0: si el club es del
# país nuevo y ya está clasificado (conjunto ebp+4 o listas 0xbe4/0xbec), cuenta como elegido y el exe pasa a otro
# club de ese país. Los demás países siguen exactamente igual.
ELEGIDO = 0x6017D0
ELEGIDO_BYTES = bytes.fromhex("515356" "8b7128")           # push ecx / push ebx / push esi / mov esi, [ecx+0x28]
SIN_REPETIDOS_EN = 0x340                                  # dentro del hueco libre de la sección nueva (clon.extra)
TLS_INDICE, CLUB, CLASIFICADO, EN_LISTA = 0xBCFE80, 0x4B3860, 0x6025E0, 0x602370
LUGARES = 0xD54                                           # el objeto de plazas está en partida + 0xd54


def _sin_repetidos(mb: bytes, clon) -> bytes:
    from ..pcf2001_ligas import clonador as C
    from ..pcf2001_ligas.registro import Codigo
    o = C._off(mb, ELEGIDO)
    if mb[o:o + 6] != ELEGIDO_BYTES:
        raise ErrorExe("Liga nueva: el reparto de plazas europeas no es el conocido (0x6017d0).")
    va = clon.extra + SIN_REPETIDOS_EN
    k = Codigo(va)
    k.raw("51" "0fb7442408" "50")                          # push ecx / movzx eax, word [esp+8] (club) / push eax
    k.raw("8b0d" + struct.pack("<I", TLS_INDICE).hex())    # mov ecx, [índice TLS]
    k.raw("648b152c000000" "8b0c8a" "8b492c")              # mov edx, fs:[0x2c] / mov ecx, [edx+ecx*4] / [ecx+0x2c]
    k.call(CLUB)                                          # club(código) -> eax
    k.raw("80b8a4000000" + bytes([PAIS]).hex())            # cmp byte [eax+0xa4], país
    k.raw("59")                                            # pop ecx
    k.jne("original")
    k.raw("51" "0fb7442408" "50")                          # push ecx / club / push club
    k.raw("31d2" "b977010000" "f7f1" "52")                 # cubo = club % 0x177 / push cubo
    k.raw("8b4c2408" "81e9" + struct.pack("<I", LUGARES - 4).hex())  # ecx = partida + 4 (clasificados)
    k.call(CLASIFICADO)
    k.raw("59" "84c0")                                     # pop ecx / test al, al
    k.jne("elegido")
    for lista in (0xBE4, 0xBEC):
        k.raw("51" "0fb7442408" "50")
        k.raw("8d89" + struct.pack("<i", lista - LUGARES).hex())   # lea ecx, [partida + lista]
        k.call(EN_LISTA)
        k.raw("59" "84c0")
        k.jne("elegido")
    k.etiqueta("original")
    k.raw(ELEGIDO_BYTES)
    k.jmp(ELEGIDO + 6)
    k.etiqueta("elegido")
    k.raw("b801000000" "c20400")                           # mov eax, 1 / ret 4
    codigo = k.bytes()
    oc = C._off(mb, va)
    if oc is None or any(mb[oc:oc + len(codigo)]) or SIN_REPETIDOS_EN + len(codigo) > C.EXTRA - 4:
        raise ErrorExe("Liga nueva: no hay sitio para el reparto sin repetidos.")
    b = bytearray(mb)
    b[oc:oc + len(codigo)] = codigo
    b[o:o + 6] = b"\xe9" + struct.pack("<i", va - (ELEGIDO + 5)) + b"\x90"
    return bytes(b)


def aplicar(mb: bytes, valores: dict) -> bytes:
    if not valores.get("activa"):
        return mb
    if not _reconocido(mb):
        raise ErrorExe("Liga nueva: el ejecutable no es el manager.exe de PCF 2001 que se conoce.")
    if _puesta(mb):
        return mb
    from ..pcf2001_ligas import registro as R
    try:
        nuevo, _clon = R.registra(mb, PAIS, IDS, equipos=reparto(valores.get("equipos")), nombres=NOMBRES)
    except ValueError as e:
        raise ErrorExe(f"Liga nueva: {e}") from e
    return _sin_repetidos(_quita_ce_extra_rusia(nuevo), _clon)
