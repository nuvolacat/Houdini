"""Cambios de ESTRUCTURA de las ligas en el MANAGER.EXE de PCF 7 (con la extensión).

Dos parches del código, portados del editor HTML de PCF7 v7.9 que compartió la comunidad, con permiso de su autor (mismas
direcciones, mismos bytes; `tests/test_pcf7_estructura.py` los compara con su código original):

· SERIE A CON 20 EQUIPOS. El juego la monta con 18 en `CSerieA::Init`. El parche anula la rutina vieja
  que rellenaba su calendario (pasa a ser un `ret`) y, en su sitio, deja datos: la lista de 20 equipos
  (`LST_OFF`), las 19 fechas de la 2.ª vuelta y el calendario de la 1.ª (190 partidos de 8 bytes:
  local, visitante y fecha). Encima reapunta `Init` a esos datos, cambia 18 → 20 y redimensiona las
  ventanas de clasificación y resultados (20 filas, 10 partidos por jornada) y las marcas de descenso.
  En el modo Manager, la lista genérica de la Serie A añade los dos equipos por una cueva (`K1_OFF`).

· 2.ª B CON 2 GRUPOS («1.ª RFEF»). Los cuatro grupos de 20 pasan a ser dos: todas las rutinas que
  recorren los grupos paran en el II, ascienden directos los dos primeros de cada grupo (sin liguilla),
  los rótulos dicen «1ªRFEF I/II» y, para sustituir a los filiales que bajan, en vez de 5 equipos fijos
  usa una RESERVA de hasta 64 equipos españoles sin competición (`TAB_OFF`).

Diferencias con el original, a propósito:
· La Serie A se reconoce CON CUALQUIER COMPOSICIÓN. El original compara byte a byte la rutina vieja, que
  lleva los equipos como inmediatos, con la del ejecutable de su autor: con otra Serie A (también la de
  fábrica) decía «incompatible». Aquí esos bytes de equipo no cuentan: son las plazas del calendario de la
  Serie A que ya conocemos (`refdata/pcf7_calendario.json`), y TODA la rutina se reescribe igualmente.
· Las fechas siguen el AÑO del mod. El original lleva las de su autor (temporada 2026-27, sacadas de su
  Serie B); aquí se escribe el año de comienzo (agosto-diciembre) y el siguiente (enero-junio), y el día y
  el mes se conservan. El juego coloca cada fecha en su día de la semana al empezar.
"""
from __future__ import annotations

import base64
import json
import struct
from functools import lru_cache
from pathlib import Path

_REF = Path(__file__).resolve().parent.parent / "refdata"
TAM = 4939776                         # MANAGER.EXE de PCF 7 con la extensión
ITALIA, ESPANA = 36, 22


def _rd(b, o: int) -> int:
    return b[o] | (b[o + 1] << 8)


def _wr(b: bytearray, o: int, v: int) -> None:
    b[o] = v & 0xFF
    b[o + 1] = (v >> 8) & 0xFF


@lru_cache(maxsize=None)
def _datos(nombre: str) -> dict:
    d = json.loads((_REF / nombre).read_text(encoding="utf-8"))
    for r in d["regs"]:
        r["old"] = base64.b64decode(r["old"])
        r["nw"] = base64.b64decode(r["nw"]) if r.get("nw") else None
    return d


def _es_pcf7(mb: bytes) -> bool:
    return len(mb) == TAM and mb[:2] == b"MZ"


# ── SERIE A CON 20 EQUIPOS ─────────────────────────────────────────────────────────────────────────
LST_OFF, T1_OFF, K1_OFF, OLDTAB_OFF = 0x155A00, 0x155AA0, 0x156100, 0x49E294
FECHAS2_OFF = 1399360                 # las 19 fechas de la 2.ª vuelta (4 bytes: año, día, mes)


def _sa() -> dict:
    return _datos("pcf7_seriea20.json")


@lru_cache(maxsize=None)
def _mascara_sa() -> frozenset:
    """Bytes de equipo de la Serie A (plazas de su calendario compilado): no cuentan al reconocer la rutina."""
    try:
        cal = json.loads((_REF / "pcf7_calendario.json").read_text(encoding="utf-8"))
        plazas = cal[str(TAM)][str(OLDTAB_OFF)]
    except Exception:  # noqa: BLE001
        return frozenset()
    return frozenset(o + k for pl in plazas for o in pl for k in (0, 1))


def _igual(mb: bytes, off: int, patron: bytes, mascara=frozenset()) -> bool:
    if off + len(patron) > len(mb):
        return False
    return all(mb[off + i] == x or (off + i) in mascara for i, x in enumerate(patron))


def _gen_ok(mb: bytes) -> bool:
    return all(mb[o - 5] == 0x66 and mb[o - 4] == 0xC7 and mb[o - 3] == 0x44 and mb[o - 1] == 0xFE
               for o in _sa()["gen"])


def serie_a_estado(mb: bytes) -> str:
    """'original' (18 equipos), 'modificado' (20) o 'incompatible' (otro ejecutable, o tocado de otra forma)."""
    if not _es_pcf7(mb) or not _gen_ok(mb):
        return "incompatible"
    regs = _sa()["regs"]
    fijos = [r for r in regs if r["nw"] is not None and r["off"] != FECHAS2_OFF]
    if all(_igual(mb, r["off"], r["nw"]) for r in fijos):
        return "modificado"
    m = _mascara_sa()
    if all(_igual(mb, r["off"], r["old"], m) for r in regs):
        return "original"
    return "incompatible"


def serie_a_ids(mb: bytes) -> list[int] | None:
    """Los 20 equipos de la Serie A de un ejecutable con el parche, en su orden."""
    if serie_a_estado(mb) != "modificado":
        return None
    return [_rd(mb, LST_OFF + 2 * i) for i in range(20)]


def valida_serie_a(ids) -> list[str]:
    e, vistos = [], {}
    if len(ids) != 20:
        e.append("Hacen falta 20 equipos.")
    for i, v in enumerate(ids):
        if not (isinstance(v, int) and 1 <= v <= 65535):
            e.append(f"Posición {i + 1}: equipo no válido.")
        elif v in vistos:
            e.append(f"El equipo {v} está repetido (posiciones {vistos[v]} y {i + 1}).")
        else:
            vistos[v] = i + 1
    return e


def _con_anio(fecha: int, anio: int | None) -> int:
    """Fecha de 32 bits (año u16, día, mes) con el año del mod: de julio a diciembre el de comienzo y de enero
    a junio el siguiente. `anio=None` la deja como la trae el parche."""
    if anio is None:
        return fecha
    mes = (fecha >> 24) & 0xFF
    return (fecha & 0xFFFF0000) | ((anio if mes >= 7 else anio + 1) & 0xFFFF)


def serie_a_escribe(mb: bytes, ids: list[int], anio: int | None = None) -> bytes:
    """Aplica el parche (si no lo lleva) y escribe los 20 equipos: lista, calendario de la 1.ª vuelta, cueva
    del modo Manager y lista genérica del modo Manager. `anio` = año de comienzo de la temporada (None = el
    del parche, 2026). ValueError si el ejecutable no se reconoce o la lista no vale."""
    estado = serie_a_estado(mb)
    if estado == "incompatible":
        raise ValueError("Este MANAGER.EXE no admite la Serie A con 20 equipos (es otra versión o está "
                         "modificado de otra forma).")
    err = valida_serie_a(ids)
    if err:
        raise ValueError(err[0])
    d = _sa()
    b = bytearray(mb)
    for r in d["regs"]:
        if r["nw"] is not None:
            b[r["off"]:r["off"] + r["len"]] = r["nw"]
    # 2.ª vuelta: 19 fechas de 4 bytes, con el año del mod
    for i in range(19):
        o = FECHAS2_OFF + 4 * i
        f = struct.unpack_from("<I", b, o)[0]
        struct.pack_into("<I", b, o, _con_anio(f, anio))
    pares = base64.b64decode(d["pairs"])
    for i in range(20):
        _wr(b, LST_OFF + 2 * i, ids[i])
    for k in range(190):
        o = T1_OFF + 8 * k
        _wr(b, o, ids[pares[2 * k]])
        _wr(b, o + 2, ids[pares[2 * k + 1]])
        struct.pack_into("<I", b, o + 4, _con_anio(d["dates"][k // 10], anio))
    b[K1_OFF:K1_OFF + 75] = base64.b64decode(d["k1"])
    for i, s in enumerate(d["slots"]):
        _wr(b, K1_OFF + s, ids[17 + i])
    for i, o in enumerate(d["gen"]):
        _wr(b, o, ids[i])
    return bytes(b)


def serie_a_sincroniza(b: bytearray) -> None:
    """Con el parche puesto, lleva los equipos de la lista (`LST_OFF`, ya escrita) a sus copias: calendario de
    la 1.ª vuelta, cueva y lista genérica del modo Manager, y la tabla vieja de 18 (la siguen leyendo otras
    partes del juego, como las copas). Las fechas no se tocan."""
    if serie_a_estado(bytes(b)) != "modificado":
        return
    d = _sa()
    ids = [_rd(b, LST_OFF + 2 * i) for i in range(20)]
    if valida_serie_a(ids):
        return
    pares = base64.b64decode(d["pairs"])
    for k in range(190):
        _wr(b, T1_OFF + 8 * k, ids[pares[2 * k]])
        _wr(b, T1_OFF + 8 * k + 2, ids[pares[2 * k + 1]])
    for i, s in enumerate(d["slots"]):
        _wr(b, K1_OFF + s, ids[17 + i])
    for i, o in enumerate(d["gen"]):
        _wr(b, o, ids[i])
    for i in range(18):
        _wr(b, OLDTAB_OFF + 2 * i, ids[i])


# ── 2.ª B CON 2 GRUPOS (1.ª RFEF) ──────────────────────────────────────────────────────────────────
PRIMERA, SEGUNDA, RFEF = (0x49F058, 20), (0x49F190, 22), (0x49F254, 40)


def _rf() -> dict:
    return _datos("pcf7_rfef.json")


def rfef_estado(mb: bytes) -> str:
    if not _es_pcf7(mb):
        return "incompatible"
    regs = _rf()["regs"]
    if all(_igual(mb, r["off"], r["nw"]) for r in regs if not r.get("param")):
        return "modificado"
    if all(_igual(mb, r["off"], r["old"]) for r in regs):
        return "original"
    return "incompatible"


def _lista(mb, tabla) -> list[int]:
    off, n = tabla
    return [_rd(mb, off + 2 * i) for i in range(n)]


def rfef_con_competicion(mb: bytes) -> set[int]:
    """Equipos de Primera, Segunda y los dos grupos: los que NO pueden estar en la reserva."""
    return {c for t in (PRIMERA, SEGUNDA, RFEF) for c in _lista(mb, t) if c}


def rfef_reserva(mb: bytes) -> list[int]:
    d = _rf()
    return [v for v in (_rd(mb, d["tabOff"] + 2 * i) for i in range(d["tabN"])) if v]


def rfef_reserva_de(mb: bytes, espanoles: list[int]) -> list[int]:
    """La reserva como la hace el original: clubes españoles (ficha completa, sin «Estrellas…») que no
    juegan en Primera, Segunda ni en los dos grupos, por código y hasta 64. `espanoles` ya viene filtrado."""
    comp = rfef_con_competicion(mb)
    return sorted({c for c in espanoles if 1 <= c <= 65535 and c not in comp})[:_rf()["tabN"]]


def rfef_escribe(mb: bytes, reserva: list[int] | None = None) -> bytes:
    """Aplica el parche (si no lo lleva) y escribe la reserva. `reserva=None`: la de serie del parche si se
    aplica ahora, o la que ya tenga si ya lo llevaba."""
    estado = rfef_estado(mb)
    if estado == "incompatible":
        raise ValueError("Este MANAGER.EXE no admite la 2ª B con 2 grupos (es otra versión o está modificado "
                         "de otra forma).")
    d = _rf()
    b = bytearray(mb)
    if estado == "original":
        for r in d["regs"]:
            b[r["off"]:r["off"] + r["len"]] = r["nw"]
    if reserva is not None:
        for i in range(d["tabN"]):
            _wr(b, d["tabOff"] + 2 * i, reserva[i] if i < len(reserva) else 0)
    return bytes(b)


# ── RESERVA DE LA 2.ª B DE 4 GRUPOS (sin el parche de la 1.ª RFEF) ───────────────────────────────────
# Cuando un club baja de Segunda a 2.ª B y su filial juega en 2.ª B, el juego echa al filial y mete en su sitio a
# un equipo de una reserva de 5 que el constructor de la 2.ª B (0x5943e0) escribe con inmediatos:
# `mov word [esi+0xC6C..0xC74], 33/45/59/153/159` (Palamós, Langreo, Lemona, Plasencia y Lalín: los cinco clubes
# españoles de fábrica que no juegan ninguna liga). La rutina de cambio de temporada (0x59913e) NO comprueba que
# el elegido no esté ya en una liga: si el mod ha dado esos códigos a clubes de 1ª, 2ª o 2.ª B, el club queda en
# DOS plazas a la vez. Cuando luego asciende, se vacían las dos y solo se rellena una: un grupo se queda con un
# hueco (código 0) y el juego se cierra al recorrerlo (grupo IV con 18 equipos en la 3.ª temporada).
BOLSA_2B = (0x1944E8, 0x1944F1, 0x1944FA, 0x194503, 0x19450C)     # inmediato u16 de cada `mov word`
_BOLSA_DISP = (0xC6C, 0xC6E, 0xC70, 0xC72, 0xC74)
_GRUPOS_2B = ((0x49F254, 20), (0x49F27C, 20), (0x49F2A4, 20), (0x49F2CC, 20))


def bolsa_2b(mb: bytes) -> list[int] | None:
    """Los 5 equipos de la reserva de la 2.ª B, o None si este ejecutable no la lleva así (otra versión o con
    el parche de la 1.ª RFEF, que la cambia por su tabla de 64)."""
    if not _es_pcf7(mb):
        return None
    out = []
    for o, d in zip(BOLSA_2B, _BOLSA_DISP):
        # 66 C7 86 <disp32> <imm16>
        if mb[o - 7:o - 4] != b"\x66\xC7\x86" or _rd(mb, o - 4) != d or _rd(mb, o - 2) != 0:
            return None
        out.append(_rd(mb, o))
    return out


def con_competicion_4_grupos(mb: bytes) -> set[int]:
    """Equipos de Primera, Segunda y los cuatro grupos de 2.ª B."""
    return {c for t in (PRIMERA, SEGUNDA) + _GRUPOS_2B for c in _lista(mb, t) if c and c != 0xFFFF}


def bolsa_2b_escribe(mb: bytes, espanoles: list[int], filiales=()) -> bytes:
    """Deja en la reserva SOLO clubes españoles sin competición y que no sean filiales: conserva los que ya
    valen, en su sitio, y cambia los demás por los libres que queden (por código); si no hay bastantes, la plaza
    se queda a 0, que el juego trata como vacía (elige al azar entre las que tienen equipo). `espanoles` ya viene
    filtrado (ficha completa, sin «Estrellas…»). Sin la reserva de 5 (otra versión o 1.ª RFEF) no toca nada."""
    actual = bolsa_2b(mb)
    if actual is None:
        return mb
    comp, fil = con_competicion_4_grupos(mb), set(filiales or ())
    validos = {c for c in espanoles if 0 < c < 0xFFFF and c not in comp and c not in fil}
    nueva = [c if c in validos else 0 for c in actual]
    libres = iter(sorted(validos - set(nueva)))
    nueva = [c or next(libres, 0) for c in nueva]
    if nueva == actual:
        return mb
    b = bytearray(mb)
    for o, c in zip(BOLSA_2B, nueva):
        _wr(b, o, c)
    return bytes(b)


# ── DIVISIONES SEGÚN LA ESTRUCTURA ─────────────────────────────────────────────────────────────────
GRUPOS_RFEF = ("1ª RFEF · Grupo I", "1ª RFEF · Grupo II")
# Las etiquetas de siempre de los dos primeros grupos valen como alias (mods y fuentes de antes)
ALIAS_RFEF = {"Segunda B · Grupo I": GRUPOS_RFEF[0], "Segunda B · Grupo II": GRUPOS_RFEF[1]}


def divisiones(mb: bytes | None, base: list[tuple[int, str, int, int]]) -> list[tuple[int, str, int, int]]:
    """Las divisiones (país, etiqueta, offset, plazas) del ejecutable: `base` tal cual, salvo la Serie A
    (20 plazas en su lista nueva) y la 2.ª B (dos grupos «1.ª RFEF») si llevan su parche."""
    if not mb:
        return list(base)
    sa = serie_a_estado(mb) == "modificado"
    rf = rfef_estado(mb) == "modificado"
    if not (sa or rf):
        return list(base)
    out = []
    for p, label, off, n in base:
        if sa and p == ITALIA and off == OLDTAB_OFF:
            out.append((p, label, LST_OFF, 20))
        elif rf and p == ESPANA and off == RFEF[0]:
            out.append((p, GRUPOS_RFEF[0], RFEF[0], 20))
        elif rf and p == ESPANA and off == RFEF[0] + 40:
            out.append((p, GRUPOS_RFEF[1], RFEF[0] + 40, 20))
        elif rf and p == ESPANA and off in (RFEF[0] + 80, RFEF[0] + 120):
            continue                                     # grupos III y IV: ya no existen
        else:
            out.append((p, label, off, n))
    return out


# ── PANTALLA DEL EUROMANAGER CON LA 1.ª RFEF ──────────────────────────────────────────────────────────
# La pantalla de elegir equipo del Euromanager (sin EuroPromanager) reparte sus botones en HUECOS FIJOS: una tabla
# de rectángulos (0x8BF390, 16 bytes) y otra de rótulos (0x89915C) con 2 de Alemania, 4 de Italia, 6 de España
# («Primera», «Segunda», «2B I»…«2B IV»), 4 de Inglaterra y 2 de Francia. La rutina (0x4973C0) recorre los cinco
# países y sus ligas, pregunta a cada una cuántos grupos tiene (método +0x54) y gasta un hueco por grupo, uno detrás
# de otro (`add ebp,eax` en 0x497456). Con la 2.ª B a dos grupos España gasta 4 y no 6: Inglaterra empieza dos
# huecos antes («Third» enseña la División 2 francesa) y Francia se queda sin botones.
# Arreglo propio: si el país es España (22, en [ebx+0x2864]) y la liga tiene 2 grupos, que solo puede ser la 2.ª B
# de la 1.ª RFEF (Primera y Segunda tienen 1), se avanzan 4 huecos; los botones III y IV quedan vacíos. Los rótulos
# de los huecos I y II pasan a «1ªRFEF I/II». Va en el hueco de ceros del final de .text (0x82AF80, 64 bytes).
EURO_SALTO, EURO_SALTO_BYTES, EURO_SIGUE = 0x497456, bytes.fromhex("03e8894c2410"), 0x49745C
EURO_CUEVA, EURO_CUEVA_TAM = 0x82AF80, 0x40
EURO_ROTULOS = 0x89915C                     # tabla de punteros a rótulos, por hueco
EURO_HUECOS_2B = (8, 9)                    # «2B I» y «2B II»
EURO_TEXTOS = (b"1\xaaRFEF I\0", b"1\xaaRFEF II\0")


def _euro_codigo() -> bytes:
    import struct as _s
    c = bytearray()
    c += bytes.fromhex("81bb64280000" "16000000")       # cmp dword [ebx+0x2864], 22 (España)
    c += bytes.fromhex("750a")                           # jne normal
    c += bytes.fromhex("83f802")                         # cmp eax, 2
    c += bytes.fromhex("7505")                           # jne normal
    c += bytes.fromhex("83c504")                         # add ebp, 4   (los 4 huecos de la 2.ª B)
    c += bytes.fromhex("eb02")                           # jmp sigue
    c += bytes.fromhex("03e8")                           # normal: add ebp, eax
    c += bytes.fromhex("894c2410")                       # sigue: mov [esp+0x10], ecx
    va = EURO_CUEVA + len(c)
    c += b"\xe9" + _s.pack("<i", EURO_SIGUE - (va + 5))  # jmp 0x49745c
    return bytes(c)


# Botones anchos: con la 2.ª B a dos grupos, los huecos 8 y 9 (que de fábrica son la mitad izquierda y derecha de
# la tercera fila) pasan a ser dos filas enteras, como Primera y Segunda: el 8 se ensancha hasta x=302 y el 9 baja a
# la cuarta fila (209,124)-(302,149). La pantalla elige sola el fondo ancho cuando el botón mide 93 o más. Los
# rectángulos los rellena con inmediatos la rutina 0x496FD0; se cambian tres inmediatos que solo usa ese hueco y,
# para la fila del 9 (registros compartidos con el 8), su `mov [0x8BF424],edx` pasa a llamar a 21 bytes propios.
EURO_ANCHO_IMM = ((0x4970D6, 0x101, 0x12E),   # mov ecx,..  -> derecha del hueco 8
                  (0x4970FC, 0x0FD, 0x0D1),   # mov eax,..  -> izquierda del hueco 9
                  (0x49710B, 0x12D, 0x12E))   # mov ecx,..  -> derecha del hueco 9
EURO_ANCHO_SALTO, EURO_ANCHO_SALTO_BYTES = 0x49714A, bytes.fromhex("891524f48b00")
EURO_ANCHO_CUEVA, EURO_ANCHO_TAM = 0x82ADC0, 0x20   # entre «retirada» (0x82AD50+0x50) y EuroPromanager (0x82AE00)


def _euro_ancho_codigo() -> bytes:
    return bytes.fromhex("c70524f48b00" "7c000000"     # mov dword [0x8bf424], 124   (arriba del hueco 9)
                         "c7052cf48b00" "95000000"     # mov dword [0x8bf42c], 149   (abajo del hueco 9)
                         "c3")                          # ret


def _euro_ancho_estado(mb: bytes) -> str:
    import struct as _s
    o = EURO_ANCHO_SALTO - 0x400000
    c = EURO_ANCHO_CUEVA - 0x400000
    imm = [_s.unpack_from("<I", mb, va - 0x400000)[0] for va, _, _ in EURO_ANCHO_IMM]
    if mb[o:o + 6] == EURO_ANCHO_SALTO_BYTES and not any(mb[c:c + EURO_ANCHO_TAM]) \
            and imm == [v for _, v, _ in EURO_ANCHO_IMM]:
        return "original"
    cod = _euro_ancho_codigo()
    if mb[o] == 0xE8 and _s.unpack_from("<i", mb, o + 1)[0] == EURO_ANCHO_CUEVA - (EURO_ANCHO_SALTO + 5) \
            and mb[o + 5] == 0x90 and mb[c:c + len(cod)] == cod and imm == [v for _, _, v in EURO_ANCHO_IMM]:
        return "ancho"
    return "incompatible"


def _euro_ancho(b: bytearray) -> None:
    import struct as _s
    for va, _, nuevo in EURO_ANCHO_IMM:
        _s.pack_into("<I", b, va - 0x400000, nuevo)
    cod = _euro_ancho_codigo()
    c = EURO_ANCHO_CUEVA - 0x400000
    b[c:c + len(cod)] = cod
    o = EURO_ANCHO_SALTO - 0x400000
    b[o:o + 6] = b"\xe8" + _s.pack("<i", EURO_ANCHO_CUEVA - (EURO_ANCHO_SALTO + 5)) + b"\x90"


def _euro_textos_va() -> list[int]:
    va, out = EURO_CUEVA + 0x28, []
    for t in EURO_TEXTOS:
        out.append(va)
        va += len(t)
    return out


def euromanager_estado(mb: bytes) -> str:
    """«original», «arreglado», «sin_ancho» (arreglo sin los botones anchos) o «incompatible» (no es el MANAGER.EXE
    de PCF 7 que se conoce, o los huecos están usados)."""
    if not _es_pcf7(mb):
        return "incompatible"
    o = EURO_SALTO - 0x400000
    c = EURO_CUEVA - 0x400000
    ancho = _euro_ancho_estado(mb)
    if mb[o:o + 6] == EURO_SALTO_BYTES and not any(mb[c:c + EURO_CUEVA_TAM]) and ancho == "original":
        return "original"
    if mb[o] == 0xE9 and mb[c:c + len(_euro_codigo())] == _euro_codigo():
        # «sin_ancho»: arreglo de la 1.26.1226.1016 o anterior, sin los botones anchos
        return {"ancho": "arreglado", "original": "sin_ancho"}.get(ancho, "incompatible")
    return "incompatible"


def euromanager_rfef(mb: bytes) -> bytes:
    """Aplica el arreglo de la pantalla del Euromanager (se pone junto con la 1.ª RFEF). Idempotente."""
    import struct as _s
    estado = euromanager_estado(mb)
    if estado == "arreglado":
        return mb
    if estado == "incompatible":
        raise ValueError("La pantalla del Euromanager de este MANAGER.EXE no es la conocida.")
    antes = mb
    b = bytearray(mb)
    _euro_ancho(b)
    if estado == "sin_ancho":
        from .pcf7_ajustes import _cubre_cuevas
        return _cubre_cuevas(antes, bytes(b))
    c = EURO_CUEVA - 0x400000
    cod = _euro_codigo()
    b[c:c + len(cod)] = cod
    for va, t in zip(_euro_textos_va(), EURO_TEXTOS):
        b[va - 0x400000:va - 0x400000 + len(t)] = t
    for hueco, va in zip(EURO_HUECOS_2B, _euro_textos_va()):
        _s.pack_into("<I", b, EURO_ROTULOS - 0x400000 + 4 * hueco, va)
    o = EURO_SALTO - 0x400000
    b[o:o + 6] = b"\xe9" + _s.pack("<i", EURO_CUEVA - (EURO_SALTO + 5)) + b"\x90"
    from .pcf7_ajustes import _cubre_cuevas          # el hueco queda pasado el VirtualSize de .text
    return _cubre_cuevas(antes, bytes(b))
