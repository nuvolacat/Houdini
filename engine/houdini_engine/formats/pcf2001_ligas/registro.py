"""Registra en el MANAGER.EXE de PCF 2001 las ligas clonadas por `clonador` (en desarrollo; no se ofrece todavía).

Tres desvíos pequeños en el código del juego, cada uno comprobado byte a byte antes de escribir:
  · FÁBRICA de competiciones (0x5e9858, el `switch` de los ID 1000-1026): antes del switch, si el ID es uno de los
    nuevos, se llama una vez a los inicializadores copiados (calendario, nombre…) y se salta a la copia de su caso.
  · LISTAS DE CREACIÓN (partida nueva y partida cargada): la llamada que añade la 1025 añade además las ligas nuevas.
  · PAÍS ACTIVABLE (0x4c3db0, tabla de los países 2..47 que pueden ser jugables): el país nuevo también lo es.
  · CARGAS DEL ID DE LIGA (las 42 del plan, `mov e?x,[reg+0xd8]` seguidas de comparaciones con los ID fijos: «¿es
    segunda división?»…): leen el ID y, si es uno de los nuevos, lo traducen al de su plantilla, para que el juego
    trate Rusia 1 como trata Portugal 1. Las búsquedas de competición por ID no pasan por aquí.
Todo va en el hueco libre de la sección nueva (`Clon.extra`).

  · SELECTOR DE PAÍS de la pantalla de inicio: su tabla pasa de 10 a 11 países, con el nuevo al final.
  · BANDERA del selector: el país nuevo enseña de momento la de su plantilla.
  · MAPA DE MENSAJES de esa pantalla: el clic en la lista desplegable de países también llega al país nuevo.
  · COMUNITARIOS de la liga nueva (método 50 de sus vtables): sus propios jugadores no cuentan como extracomunitarios.
Lo que aún NO hace: la bandera propia del país nuevo, los puntos del coeficiente por campeón
(0x498430), los equipos de verdad (hay que dárselos) y las demás comprobaciones por código de país del juego. Una partida guardada sin las ligas nuevas no se puede cargar con ellas.
"""
from __future__ import annotations

import struct

from . import clonador as C

FABRICA = 0x5E9858
FABRICA_BYTES = bytes.fromhex("0518fcffff83f81a0f8765360000ff2485e8ce5e00")
FABRICA_COLA = 0x5ECECB          # vuelta común del switch (devuelve esi)
FABRICA_TABLA = 0x5ECEE8
ADD = 0x5E97C0                   # contenedor de competiciones: Add(&id), thiscall, ret 4
ULTIMA = 1025                    # la liga tras la que se añaden las nuevas en las listas de creación
LISTAS = ((0x5E7D00, 0x5E8800),)  # zona de las dos listas de creación
ACTIVABLE = 0x4C3DB4
ACTIVABLE_BYTES = bytes.fromhex("83c0fe83f82d7714")
ACTIVABLE_SIGUE = 0x4C3DBC
ACTIVABLE_SI = 0x4C3DCB          # mov al,1 / ret 4
ACTIVABLE_NO = 0x4C3DD0
# Otras lecturas del ID que no son `mov e?x,[reg+0xd8]`: (dirección, bytes originales, lo que hace el trozo antes de
# traducir eax (con el esp corregido por la dirección de vuelta), lo que hace después). Todas dejan el ID en eax.
ESPECIALES = (
    # `switch` de una pantalla por la competición actual (y su gemela): mov eax,[eax+0x68] / mov eax,[eax]
    (0x95BD85, "8b80680000008b00", "8b80680000008b00", ""),
    (0x96787B, "8b80680000008b00", "8b80680000008b00", ""),
    # función que recibe el ID en la pila: mov eax,[esp+0x38] / add eax,-1000 (luego `switch` por la tabla 0x7fbc24)
    (0x7FB82D, "8b4424380518fcffff", "8b44243c", "0518fcffff"),
)


# Cadena «país de la liga → qué división es» (0x4a7641-0x4a77ec; Bélgica es la última): para el país nuevo se sigue
# por la rama de su plantilla (Portugal, 0x4a775d), cuya carga del ID ya traduce 1027/1028.
DIVISION_FIN = 0x4A77CB
DIVISION_FIN_BYTES = "3c0c0f8555010000"          # cmp al,0xc / jne 0x4a7928
DIVISION_BELGICA = 0x4A77D3
DIVISION_NADA = 0x4A7928
DIVISION_PLANTILLA = 0x4A775D                    # tras `cmp al,0x2f / jne` (Portugal)


# Selector de país de la pantalla de inicio («Introduce nombre y equipo»): tabla de los 10 países (0xa71898) que se
# recorre con las flechas. Se pasa a una tabla de 11 en la sección nueva, con el país nuevo al final.
SELECTOR_TABLA = 0xA71898
SELECTOR_PAISES = (22, 36, 30, 2, 24, 3, 47, 19, 27, 12)
SELECTOR_DIR = (   # (instrucción, bytes, desplazamiento de la dirección dentro de ella)
    (0x47A6BA, "a19818a700", 1), (0x47A6D2, "b89c18a700", 1), (0x47A6D7, "3dc018a700", 1),
    (0x47A75E, "8b359818a700", 2), (0x47AAD4, "8b34859818a700", 3), (0x47AAE6, "8b359818a700", 2),
    (0x47AF09, "8b0c859818a700", 3), (0x47AF22, "8b159818a700", 2),
)
SELECTOR_CUENTA = ((0x47AAAB, "837c24100a", 4), (0x47AACF, "83f80a", 2), (0x47AEE0, "837c24100a", 4),
                   (0x47AF04, "83f80a", 2))


# Mapa de mensajes de la pantalla de inicio (0xA711B0: código, primer id, último id, función): la lista desplegable
# de países son los controles 0x1194 (el país elegido) y 0x1195.. (uno por país con liga); el clic solo llegaba hasta el
# 0x119E, el último de los 10 países, así que el nuevo salía en la lista pero no se podía elegir.
SELECTOR_MAPA = 0xA711D0
SELECTOR_MAPA_BYTES = "0100000094110000" + "9e110000" + "f03a4700"
# Las demás pantallas con la misma lista desplegable (Clasificación, Buscar equipo, Las competiciones, fichajes...)
# tienen su propia entrada igual (1, 0x1194, 0x119E, función): mismo arreglo en todas. En ninguno de esos mapas hay otro
# control con el id 0x119F.
SELECTOR_MAPAS = (0xA6EC98, 0xA70488, SELECTOR_MAPA, 0xA78AF8, 0xA78BD0, 0xA78C70, 0xA78D00, 0xA78D48, 0xA89E38,
                  0xA8A2D8, 0xA8A8B8, 0xA8AD10, 0xA8AE90, 0xA8AED8, 0xA8AF88, 0xA8AFD0)


# Bandera del selector (CtlPaisDiv, 0x4d1220): un `switch` por país elige el bitmap. De momento el país nuevo enseña la
# bandera de su plantilla (la propia irá en un bitmap aparte, con su gráfico). El país guardado sigue siendo el nuevo.
BANDERA = 0x4D122D
BANDERA_BYTES = "83c0fe83f82d775f"                # add eax,-2 / cmp eax,0x2d / ja 0x4d1294
BANDERA_SIGUE = 0x4D1235
BANDERA_NADA = 0x4D1294


# ¿Es extracomunitario un país en esta liga? Es el método 50 (+200 bytes) de la vtable de cada clase de liga
# (véase `pcf2001_ajustes.comunitarios_liga`); de fábrica, la consulta general 0x5DB690. En la liga nueva, que copia
# las reglas de su plantilla, los jugadores del propio país nuevo no cuentan como extracomunitarios (como los
# portugueses en Portugal): si no, un equipo ruso no podía alinear a más de 4 rusos. El resto sigue como en la plantilla.
COMUNITARIO_CASILLA = 200
COMUNITARIO_GENERAL = 0x5DB690
COMUNITARIO_ZONA = (0xA688C3, 1024)              # cueva de las excepciones por liga (`comunitarios_liga`)


class Codigo:
    """Ensamblador mínimo para los desvíos (solo lo que hace falta), con etiquetas."""

    def __init__(self, va: int):
        self.va, self.b, self.etiq, self.pend = va, bytearray(), {}, []

    @property
    def aqui(self) -> int:
        return self.va + len(self.b)

    def raw(self, h: str | bytes):
        self.b += bytes.fromhex(h) if isinstance(h, str) else h

    def rel(self, op: str, destino):          # destino: va o nombre de etiqueta
        self.raw(op)
        self.pend.append((len(self.b), destino))
        self.b += b"\0\0\0\0"

    def call(self, d):
        self.rel("e8", d)

    def jmp(self, d):
        self.rel("e9", d)

    def je(self, d):
        self.rel("0f84", d)

    def jne(self, d):
        self.rel("0f85", d)

    def ja(self, d):
        self.rel("0f87", d)

    def etiqueta(self, n: str):
        self.etiq[n] = self.aqui

    def bytes(self) -> bytes:
        for o, d in self.pend:
            destino = self.etiq[d] if isinstance(d, str) else d
            struct.pack_into("<i", self.b, o, destino - (self.va + o + 4))
        return bytes(self.b)


def _llamadas_ultima(exe: bytes) -> list[int]:
    """En las listas de creación: la `call Add` que sigue a `mov dword [esp+x], ULTIMA`."""
    out = []
    pat = struct.pack("<I", ULTIMA)
    for lo, hi in LISTAS:
        o0 = C._off(exe, lo)
        zona = exe[o0:o0 + hi - lo]
        k = zona.find(pat)
        while k >= 0:
            if zona[k - 4:k - 1] == b"\xc7\x44\x24":          # mov dword ptr [esp+x], imm32
                j = k + 4
                for _ in range(4):                            # la call viene a pocas instrucciones
                    j = zona.find(b"\xe8", j)
                    va = lo + j
                    if va + 5 + struct.unpack_from("<i", zona, j + 1)[0] == ADD:
                        out.append(va)
                        break
                    j += 1
            k = zona.find(pat, k + 1)
    return out


def registra(exe: bytes, pais: int, ids: dict[int, int], equipos: dict[int, list[int]] | None = None,
             nombres: dict[int, str] | None = None) -> tuple[bytes, C.Clon]:
    """Clona la plantilla para `pais` con `ids` ({liga plantilla: ID nuevo}), sus `equipos` y `nombres` cortos
    (ver `clonador.clona`) y la registra."""
    if not all(1026 < v < 3000 for v in ids.values()):
        raise ValueError("Los ID de las ligas nuevas van entre 1027 y 2999.")
    if C._off(exe, FABRICA) is None or exe[C._off(exe, FABRICA):C._off(exe, FABRICA) + 21] != FABRICA_BYTES:
        raise ValueError("La fábrica de competiciones no es la conocida (¿otro exe o ya tocado?).")
    if exe[C._off(exe, ACTIVABLE):C._off(exe, ACTIVABLE) + 8] != ACTIVABLE_BYTES:
        raise ValueError("La tabla de países activables no es la conocida.")
    sitios = _llamadas_ultima(exe)
    if len(sitios) != 2:
        raise ValueError(f"Esperaba 2 listas de creación y hay {len(sitios)}.")
    clon_plan = C.plan()
    d, clon = C.clona(exe, clon_plan, pais=pais, ids=ids, equipos=equipos, nombres=nombres)
    d = bytearray(d)
    k = Codigo(clon.extra)
    # 1) fábrica
    k.etiqueta("fabrica")
    k.raw("0518fcffff")                                   # add eax, -1000
    for lid, nuevo in sorted(clon.ids.items()):
        k.raw("3d" + struct.pack("<I", nuevo - 1000).hex())  # cmp eax, nuevo-1000
        k.je(f"caso{lid}")
    k.raw("83f81a")                                       # cmp eax, 0x1a
    k.ja(FABRICA_COLA)
    k.raw("ff2485" + struct.pack("<I", FABRICA_TABLA).hex())
    for lid in sorted(clon.ids):
        k.etiqueta(f"caso{lid}")
        k.call("inicia")
        k.jmp(clon.casos[lid])
    # inicializadores, una sola vez
    k.etiqueta("inicia")
    bandera = clon.extra + C.EXTRA - 4
    k.raw("803d" + struct.pack("<I", bandera).hex() + "00")   # cmp byte [bandera], 0
    k.jne("listo")
    k.raw("c605" + struct.pack("<I", bandera).hex() + "01")   # mov byte [bandera], 1
    k.raw("60")                                           # pushad
    for f in clon.inicializadores:
        k.call(f)
    k.raw("61")                                           # popad
    k.etiqueta("listo")
    k.raw("c3")
    # 2) listas de creación: Add(original) y luego Add(cada nueva)
    k.etiqueta("anade")
    k.raw("51")                                           # push ecx
    k.raw("ff742408")                                     # push dword [esp+8]
    k.call(ADD)
    for nuevo in sorted(clon.ids.values()):
        k.raw("8b0c24")                                   # mov ecx, [esp]
        k.raw("68" + struct.pack("<I", nuevo).hex())      # push nuevo
        k.raw("54")                                       # push esp
        k.call(ADD)
        k.raw("83c404")                                   # add esp, 4
    k.raw("59")                                           # pop ecx
    k.raw("c20400")                                       # ret 4
    # 3) país activable
    k.etiqueta("activable")
    k.raw("3d" + struct.pack("<I", pais).hex())           # cmp eax, pais
    k.je(ACTIVABLE_SI)
    k.raw("83c0fe83f82d")                                 # add eax,-2 / cmp eax,0x2d
    k.ja(ACTIVABLE_NO)
    k.jmp(ACTIVABLE_SIGUE)
    # 4) cargas del ID de liga: un trozo por (registro, base) que lee, traduce y vuelve (los flags, intactos)
    R32 = {"eax": 0, "ecx": 1, "edx": 2, "ebx": 3, "ebp": 5, "esi": 6, "edi": 7}
    trozos = {}
    for c in clon_plan["cargas_id"]:
        clave = (c["reg"], c["base"], c["bytes"])
        if clave in trozos:
            continue
        trozos[clave] = f"alias_{c['reg']}_{c['base']}_{len(trozos)}"
        k.etiqueta(trozos[clave])
        k.raw(c["bytes"])                                  # la carga original
        k.raw("9c")                                        # pushfd
        r = R32[c["reg"]]
        for j, (lid, nuevo) in enumerate(sorted(clon.ids.items())):
            k.raw(("3d" if r == 0 else "81" + format(0xF8 + r, "02x")) + struct.pack("<I", nuevo).hex())
            k.raw("7506")                                  # jne +6 (salta el mov y el jmp corto)
            k.raw(format(0xB8 + r, "02x") + struct.pack("<I", lid).hex())   # mov r, lid  (5 bytes)
            k.raw("90")                                    # relleno: el jne salta 6
        k.raw("9d")                                        # popfd
        k.raw("c3")
    for va, orig, antes, despues in ESPECIALES:
        k.etiqueta(f"especial_{va:x}")
        k.raw(antes)
        k.raw("9c")
        for lid, nuevo in sorted(clon.ids.items()):
            k.raw("3d" + struct.pack("<I", nuevo).hex() + "7506b8" + struct.pack("<I", lid).hex() + "90")
        k.raw("9d")
        k.raw(despues)
        k.raw("c3")
    k.etiqueta("division")
    k.raw("3c0c")                                         # cmp al, 0xc
    k.je(DIVISION_BELGICA)
    k.raw("3c" + format(pais, "02x"))                     # cmp al, pais
    k.je(DIVISION_PLANTILLA)
    k.jmp(DIVISION_NADA)
    k.etiqueta("bandera")
    k.raw("3d" + struct.pack("<I", pais).hex())           # cmp eax, pais
    k.raw("7505")                                         # jne +5
    k.raw("b8" + struct.pack("<I", clon_plan["pais"]).hex())   # mov eax, país de la plantilla
    k.raw("83c0fe83f82d")                                 # add eax,-2 / cmp eax,0x2d
    k.ja(BANDERA_NADA)
    k.jmp(BANDERA_SIGUE)
    comunitario = {}
    for i, (vo, vn) in enumerate(sorted(clon.vtables.items())):
        o = C._off(bytes(d), vn + COMUNITARIO_CASILLA)
        antes = struct.unpack_from("<I", d, o)[0]
        if COMUNITARIO_ZONA[0] <= antes < COMUNITARIO_ZONA[0] + COMUNITARIO_ZONA[1]:
            antes = COMUNITARIO_GENERAL      # las excepciones que el usuario puso a la plantilla no se heredan
        k.etiqueta(f"comunitario{i}")
        k.raw("8b442404")                                 # mov eax, [esp+4]  (país)
        k.raw("25ffff0000")                               # and eax, 0xffff
        k.raw("3d" + struct.pack("<I", pais).hex())       # cmp eax, pais
        k.jne(antes)                                      # otro país: lo que diga la plantilla
        k.raw("31c0c20400")                               # xor eax, eax / ret 4  (no es extracomunitario)
        comunitario[vn] = (f"comunitario{i}", antes)
    k.etiqueta("selector")
    for p_ in SELECTOR_PAISES + (pais,):
        k.raw(struct.pack("<I", p_))
    codigo = k.bytes()
    if len(codigo) > C.EXTRA - 4:
        raise ValueError("No cabe el código del registro.")
    o = C._off(bytes(d), clon.extra)
    d[o:o + len(codigo)] = codigo
    for vn, (etq, _a) in comunitario.items():
        struct.pack_into("<I", d, C._off(bytes(d), vn + COMUNITARIO_CASILLA), k.etiq[etq])

    def salto(va: int, destino: int, largo: int):
        oo = C._off(bytes(d), va)
        d[oo:oo + largo] = b"\xe9" + struct.pack("<i", destino - (va + 5)) + b"\x90" * (largo - 5)

    for c in clon_plan["cargas_id"]:
        oo = C._off(bytes(d), c["en"])
        if bytes(d[oo:oo + 6]).hex() != c["bytes"]:
            raise ValueError(f"La carga del ID de liga en 0x{c['en']:x} no es la conocida.")
        destino = k.etiq[trozos[(c["reg"], c["base"], c["bytes"])]]
        d[oo:oo + 6] = b"\xe8" + struct.pack("<i", destino - (c["en"] + 5)) + b"\x90"
    for va, orig, _a, _d in ESPECIALES:
        oo = C._off(bytes(d), va)
        if bytes(d[oo:oo + len(orig) // 2]).hex() != orig:
            raise ValueError(f"La lectura del ID en 0x{va:x} no es la conocida.")
        destino = k.etiq[f"especial_{va:x}"]
        d[oo:oo + len(orig) // 2] = b"\xe8" + struct.pack("<i", destino - (va + 5)) + b"\x90" * (len(orig) // 2 - 5)
    if bytes(d[C._off(bytes(d), DIVISION_FIN):C._off(bytes(d), DIVISION_FIN) + 8]).hex() != DIVISION_FIN_BYTES:
        raise ValueError("La cadena de divisiones por país no es la conocida.")
    salto(DIVISION_FIN, k.etiq["division"], 8)
    if bytes(d[C._off(bytes(d), BANDERA):C._off(bytes(d), BANDERA) + 8]).hex() != BANDERA_BYTES:
        raise ValueError("La elección de bandera del selector no es la conocida.")
    salto(BANDERA, k.etiq["bandera"], 8)
    oo = C._off(bytes(d), SELECTOR_TABLA)
    if tuple(struct.unpack_from("<10I", d, oo)) != SELECTOR_PAISES:
        raise ValueError("La tabla del selector de país no es la conocida.")
    for va, orig, k_ in SELECTOR_DIR + SELECTOR_CUENTA:
        oo = C._off(bytes(d), va)
        if bytes(d[oo:oo + len(orig) // 2]).hex() != orig:
            raise ValueError(f"El selector de país no es el conocido (0x{va:x}).")
    for va, orig, k_ in SELECTOR_DIR:
        oo = C._off(bytes(d), va)
        viejo = struct.unpack_from("<I", d, oo + k_)[0]
        fin = 4 if viejo == SELECTOR_TABLA + 4 * len(SELECTOR_PAISES) else 0     # el final de la tabla: uno más
        struct.pack_into("<I", d, oo + k_, k.etiq["selector"] + viejo - SELECTOR_TABLA + fin)
    for va, orig, k_ in SELECTOR_CUENTA:
        d[C._off(bytes(d), va) + k_] = len(SELECTOR_PAISES) + 1
    for va in SELECTOR_MAPAS:
        oo = C._off(bytes(d), va)
        if struct.unpack_from("<3I", d, oo) != (1, 0x1194, 0x119E):
            raise ValueError(f"El mapa de mensajes de la lista de países en {va:#x} no es el conocido.")
        if va == SELECTOR_MAPA and bytes(d[oo:oo + 16]).hex() != SELECTOR_MAPA_BYTES:
            raise ValueError("El mapa de mensajes de la pantalla de inicio no es el conocido.")
        struct.pack_into("<I", d, oo + 8, 0x119E + 1)
    salto(FABRICA, k.etiq["fabrica"], 21)
    salto(ACTIVABLE, k.etiq["activable"], 8)
    for va in sitios:
        oo = C._off(bytes(d), va)
        struct.pack_into("<i", d, oo + 1, k.etiq["anade"] - (va + 5))
    clon.registro = {"fabrica": k.etiq["fabrica"], "anade": k.etiq["anade"], "activable": k.etiq["activable"],
                     "listas": sitios, "bandera": bandera,
                     "division": k.etiq["division"], "selector": k.etiq["selector"],
                     "comunitario": {vn: (k.etiq[e], a) for vn, (e, a) in comunitario.items()},
                     "bandera": k.etiq["bandera"],
                     "especiales": {va: k.etiq[f"especial_{va:x}"] for va, *_r in ESPECIALES},
                     "cargas": {c["en"]: k.etiq[trozos[(c["reg"], c["base"], c["bytes"])]] for c in clon_plan["cargas_id"]}}
    return bytes(d), clon
