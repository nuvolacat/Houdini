"""Retirada y renacimiento: a qué edad se retiran los jugadores y con qué edad reaparecen.

Tres partes del MANAGER.EXE de PCF7 con la extensión:

  · Edad de retirada (función 0x4D81D0). Hace `mov al,[ecx+0x1C]; neg al; sbb eax,eax` (eax = 0 si
    es portero, −1 si no), luego `and al,NN` (0x4D81D7) y `add eax,P` (byte P en 0x4D81DB):
    el portero se retira a P años y el de campo a P−D, con NN = 256−D (de fábrica P=35, D=2).
    Con D=0 el `and al,NN` se cambia por `xor eax,eax` (31 C0).
  · Renacimiento (0x4D82DC): `push N; call rand; add esp,4; add al,B` (B en 0x4D82E8). Al retirarse,
    el jugador reaparece como uno nuevo con el año de nacimiento adelantado rand(N)+B años, es decir
    de B a B+N−1 años más joven (de fábrica 10 a 12).
  · Retirada forzosa (gancho en 0x4CA180, función anual por jugador). Los equipos de la máquina no
    renuevan ni sueltan a nadie: un veterano se queda con 0 años de contrato para siempre. El gancho
    cambia `xor eax,eax; mov al,[esi+0x81]` (8 bytes) por `jmp cueva; nop×3`. La cueva (unos 80
    bytes, en el hueco de ceros tras el final de .text; preferente 0x82AD50) comprueba que la
    opción global de 0x892069 esté a 0, que el equipo NO sea humano ([equipo+0x88] = 0; salvo si
    se pide también para humanos), opcionalmente que le quede 1 año de contrato o menos, y si la
    edad (0x4CC1B0) llega a la de retirada (0x4D81D0) lo retira (0x4D81E0). Después rehace las
    instrucciones desplazadas y vuelve a 0x4CA188. Volver a «no forzar» restaura el gancho y llena
    la cueva de ceros.

El original exige los dos valores de cada bloque (campo y portero; mínimo y máximo); aquí lo que no
viene en `valores` se rellena con lo que ya tiene el ejecutable.
"""
from __future__ import annotations

import math
import struct

from .pe import ErrorExe, Exe

CLAVE = "retirada"
TITULO = "Retirada y renacimiento"
DESCRIPCION = ("Edad de retirada de jugadores y porteros, retirada forzosa de los que tienen equipo y edad "
               "con la que reaparecen los retirados.")

_RET_AND, _RET_ADD = 0x4D81D7, 0x4D81DB
_REN_PUSH, _REN_ADD = 0x4D82DC, 0x4D82E6
_HOOK, _SALTO, _RAND = 0x4CA180, 0x4CA188, 0x4DE7F0
_PRE_RET = [0x8A, 0x41, 0x1C, 0xF6, 0xD8, 0x1B, 0xC0]
_HOOK_ORIG = bytes([0x33, 0xC0, 0x8A, 0x86, 0x81, 0x00, 0x00, 0x00])
_PREF, _RESERVA = 0x82AD50, 0x50
_GET_EQ, _EDAD_RET, _EDAD, _RETIRAR = 0x4CE2C0, 0x4D81D0, 0x4CC1B0, 0x4D81E0
_MODOS = [("no", "No forzar (de fábrica): solo se retiran cuando quedan libres"),
          ("edad", "En cuanto cumplen la edad de retirada, aunque les quede contrato"),
          ("contrato", "Cuando acaba su contrato, si ya tienen la edad de retirada")]


def _le32(n: int) -> list[int]:
    return list(struct.pack("<I", n & 0xFFFFFFFF))


def cueva(base: int, contrato: bool, humanos: bool, xor33: bool = False) -> bytes:
    """El código de la retirada forzosa colocado en `base` (igual que lo genera el original)."""
    b: list[int] = []
    saltos: list[int] = []

    def call(t: int):
        b.extend([0xE8, *_le32(t - (base + len(b) + 5))])

    # cmp byte [0x892069],0 ; jne fin  (opción global del juego)
    b.extend([0x80, 0x3D, 0x69, 0x20, 0x89, 0x00, 0x00, 0x75, 0]); saltos.append(len(b) - 1)
    if not humanos:
        # mov ecx,0x8BF5F0; push eax; call equipo_de(jugador); test eax,eax; jz +9;
        # cmp dword [eax+0x88],0; jne fin   (equipo humano: no se toca)
        b.extend([0xB9, 0xF0, 0xF5, 0x8B, 0x00, 0x50]); call(_GET_EQ)
        b.extend([0x85, 0xC0, 0x74, 0x09, 0x83, 0xB8, 0x88, 0x00, 0x00, 0x00, 0x00, 0x75, 0]); saltos.append(len(b) - 1)
    if contrato:
        # cmp byte [esi+0x81],1; ja fin   (le queda más de 1 año de contrato)
        b.extend([0x80, 0xBE, 0x81, 0x00, 0x00, 0x00, 0x01, 0x77, 0]); saltos.append(len(b) - 1)
    # mov ecx,esi; call edad_retirada; mov edi,eax; mov ecx,esi; call edad; cmp eax,edi; jb +7;
    # mov ecx,esi; call retirar
    b.extend([0x89, 0xF1]); call(_EDAD_RET); b.extend([0x89, 0xC7, 0x89, 0xF1]); call(_EDAD)
    b.extend([0x39, 0xF8, 0x72, 0x07, 0x89, 0xF1]); call(_RETIRAR)
    fin = len(b)
    # lo que tapaba el gancho (xor eax,eax; mov al,[esi+0x81]) y jmp de vuelta a 0x4CA188
    b.extend([0x33 if xor33 else 0x31, 0xC0, 0x8A, 0x86, 0x81, 0x00, 0x00, 0x00, 0xE9])
    b.extend(_le32(_SALTO - (base + len(b) + 4)))
    for p in saltos:
        b[p] = fin - (p + 1)
    return bytes(b)


def _zona(c: Exe):
    for s in c.secciones:
        if s["va"] <= _HOOK < s["va"] + s["rs"]:
            return s["va"] + s["vs"], s["va"] + min(s["rs"], math.ceil(s["vs"] / 0x1000) * 0x1000)
    return None


def _elige_base(c: Exe, pref: int | None = None) -> int | None:
    """Primer hueco de 0x50 ceros tras el VirtualSize de .text (dentro de su última página)."""
    z = _zona(c)
    if not z:
        return None

    def ok(a):
        return a >= z[0] and a + _RESERVA <= z[1] and c.lee(a, _RESERVA) == bytes(_RESERVA)
    for a in (pref, _PREF):
        if a and ok(a):
            return a
    a = math.ceil(z[0] / 16) * 16
    while a + _RESERVA <= z[1]:
        if ok(a):
            return a
        a += 16
    return None


def _lee_forzada(c: Exe):
    hk = c.lee(_HOOK, 8)
    if hk == _HOOK_ORIG:
        return {"modo": "no"}
    if hk[0] != 0xE9 or hk[5:8] != b"\x90\x90\x90":
        return None
    base = _HOOK + 5 + c.i32(_HOOK + 1)
    for contrato in (False, True):
        for humanos in (False, True):
            for xor33 in (False, True):
                g = cueva(base, contrato, humanos, xor33)
                try:
                    igual = c.lee(base, len(g)) == g
                except ErrorExe:
                    igual = False
                if igual:
                    return {"modo": "contrato" if contrato else "edad", "humanos": humanos,
                            "base": base, "largo": len(g)}
    return None


def _lee(c: Exe) -> dict | None:
    try:
        if not c.tiene(_RET_AND - 7, _PRE_RET) or not c.tiene(_RET_ADD - 2, [0x83, 0xC0, None, 0xC3]):
            return None
        if c.tiene(_RET_AND, [0x24, None]):
            d = 256 - c.u8(_RET_AND + 1)
        elif c.tiene(_RET_AND, [0x31, 0xC0]):
            d = 0
        else:
            return None
        p = c.u8(_RET_ADD)
        if (not c.tiene(_REN_PUSH, [0x6A, None, 0xE8]) or c.i32(_REN_PUSH + 3) + _REN_PUSH + 7 != _RAND
                or not c.tiene(_REN_PUSH + 7, [0x83, 0xC4, 0x04, 0x83, 0xC0, None])):
            return None
        n, b = c.u8(_REN_PUSH + 1), c.u8(_REN_ADD + 2)
        forz = _lee_forzada(c)
    except (ErrorExe, struct.error, IndexError):
        return None
    if not forz:
        return None
    return {"campo": p - d, "portero": p, "ren_min": b, "ren_max": b + n - 1, "forz": forz}


def campos(mb: bytes) -> list[dict] | None:
    e = _lee(Exe(mb))
    if e is None:
        return None
    f = e["forz"]
    return [
        {"clave": "ret_campo", "tipo": "int", "label": "Edad de retirada: jugadores de campo", "valor": e["campo"],
         "fabrica": 33, "min": 20, "max": 60,
         "help": "Edad a partir de la cual el juego retira al jugador: a los libres siempre; a los que tienen "
                 "equipo, según la retirada forzosa."},
        {"clave": "ret_portero", "tipo": "int", "label": "Edad de retirada: porteros", "valor": e["portero"],
         "fabrica": 35, "min": 20, "max": 60,
         "help": "No puede ser menor que la de los jugadores de campo ni pasarla en más de 20 años."},
        {"clave": "forz_modo", "tipo": "opcion", "label": "Retirada forzosa de los que tienen equipo",
         "valor": f["modo"], "fabrica": "no", "opciones": [{"valor": v, "texto": t} for v, t in _MODOS],
         "help": "Los equipos de la máquina no renuevan ni sueltan contratos: sin esta opción un veterano se "
                 "queda en su equipo con 0 años de contrato indefinidamente. «Cuando acaba su contrato» no "
                 "está probada en el juego."},
        {"clave": "forz_humanos", "tipo": "bool", "label": "Aplicar la retirada forzosa también a equipos humanos",
         "valor": bool(f.get("humanos")), "fabrica": False,
         "help": "Solo cuenta con la retirada forzosa activada. Los jugadores de un equipo humano quedan libres "
                 "al acabar su contrato y entonces se retiran por edad."},
        {"clave": "ren_min", "tipo": "int", "label": "Renacimiento: años más joven (mínimo)", "valor": e["ren_min"],
         "fabrica": 10, "min": 1, "max": 40,
         "help": "Al retirarse, el jugador reaparece como uno nuevo con el año de nacimiento adelantado al azar "
                 "entre el mínimo y el máximo."},
        {"clave": "ren_max", "tipo": "int", "label": "Renacimiento: años más joven (máximo)", "valor": e["ren_max"],
         "fabrica": 12, "min": 1, "max": 60,
         "help": "Entre el mínimo y el máximo no puede haber más de 20 años de margen."},
    ]


def _entero(x, mn: int, mx: int, txt: str) -> int:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x != int(x) or not mn <= x <= mx:
        raise ErrorExe(f"{txt}: valor entre {mn} y {mx}.")
    return int(x)


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    e = _lee(c)
    if e is None:
        raise ErrorExe("Retirada y renacimiento: no se reconoce el código en este ejecutable.")
    if "ret_campo" in valores or "ret_portero" in valores:
        campo = _entero(valores.get("ret_campo", e["campo"]), 20, 60, "Edad de retirada de los jugadores de campo")
        portero = _entero(valores.get("ret_portero", e["portero"]), 20, 60, "Edad de retirada de los porteros")
        if portero < campo:
            raise ErrorExe("Los porteros no pueden retirarse antes que los jugadores de campo.")
        if portero - campo > 20:
            raise ErrorExe("La diferencia entre porteros y campo no puede pasar de 20 años.")
        c.escribe(_RET_ADD, [portero])
        c.escribe(_RET_AND, [0x31, 0xC0] if portero == campo else [0x24, 256 - (portero - campo)])
    if "ren_min" in valores or "ren_max" in valores:
        mn = _entero(valores.get("ren_min", e["ren_min"]), 1, 40, "Renacimiento, años mínimos")
        mx = _entero(valores.get("ren_max", e["ren_max"]), 1, 60, "Renacimiento, años máximos")
        if mx < mn:
            raise ErrorExe("Renacimiento: el máximo no puede ser menor que el mínimo.")
        if mx - mn + 1 > 20:
            raise ErrorExe("Renacimiento: el margen entre mínimo y máximo no puede pasar de 20 años.")
        c.escribe(_REN_PUSH + 1, [mx - mn + 1])
        c.escribe(_REN_ADD + 2, [mn])
    if "forz_modo" in valores or "forz_humanos" in valores:
        viejo = e["forz"]
        modo = valores.get("forz_modo", viejo["modo"])
        if modo not in ("no", "edad", "contrato"):
            raise ErrorExe("Retirada forzosa: modo desconocido.")
        if modo == "no":
            if viejo["modo"] != "no":
                c.escribe(_HOOK, _HOOK_ORIG)
                c.escribe(viejo["base"], bytes(viejo["largo"]))
        else:
            humanos = bool(valores.get("forz_humanos", viejo.get("humanos", False)))
            if viejo["modo"] == "no" or viejo["modo"] != modo or viejo["humanos"] != humanos:
                if viejo["modo"] != "no":   # se vacía la cueva anterior para poder reutilizar su hueco
                    c.escribe(viejo["base"], bytes(viejo["largo"]))
                base = _elige_base(c, viejo.get("base"))
                if base is None:
                    raise ErrorExe("No queda hueco libre en el código para la retirada forzosa.")
                c.escribe(base, cueva(base, modo == "contrato", humanos))
                c.escribe(_HOOK, [0xE9, *_le32(base - (_HOOK + 5)), 0x90, 0x90, 0x90])
    return c.bytes()
