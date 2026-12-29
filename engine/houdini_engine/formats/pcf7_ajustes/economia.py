"""Economía: multiplicadores de las ofertas de televisión y de vallas, y de los ingresos por entradas.

Cada concepto se detecta y se ofrece por separado (el ejecutable puede reconocer unos y otros no):

  · Televisión (0x4BB60F): `lea eax,[edx+edx]; mov edx,K; sub edx,eax; mov eax,0x51EB851F…`.
    El importe base de cada oferta se multiplica por K/102; K (u32 en 0x4BB613) es 102 de fábrica
    (×1). Se ofrece K tal cual (102 = ×1, 510 = ×5, 153 = ×1,5) porque el original admite medios
    pasos (×1,5) y aquí los campos son enteros: así se puede expresar cualquier valor que escriba él.
  · Duración de las ofertas de TV (0x4B56A5): `mov edx,[esi+8]; push N; mov [esi+0xC],edx; call…`;
    N (0x4B56A9) son los años de cada oferta, 5 de fábrica.
  · Vallas (0x4E1121): `imul ebp,ecx; mov [esi+8],ebp` calcula precio × vallas × partidos. Para
    multiplicarlo se cambia por `jmp cueva; nop` hacia 16 bytes nuevos en el hueco de ceros del
    final de .text (`imul ebp,ecx; imul ebp,ebp,N; mov [esi+8],ebp; jmp 0x4E1127`). Si la cueva ya
    existe solo se cambia N (con 1 la cueva se queda, multiplicando por 1, como hace el original).
  · Entradas (0x4BBC94 y 0x4BBD63): ingresos por partido = espectadores × precio × [p], con [p] un
    float 0,01 que comparten las dos rutinas (`fmul dword [p]`). Para otro valor se reserva un float
    propio en el hueco del final de .text, se apuntan allí las dos instrucciones y se escribe
    0,01 × N. Si el puntero ya está en el hueco (0x82A8F2–0x82B000), solo se cambia el float.
  · Precio en pantalla (0x4383B6 y las dos cuevas a las que saltan 0x43B709/0x43B799): en los
    ejecutables que ya lo traen desviado, `lea eax,[eax+eax*2]` (×3) se cambia por `imul eax,eax,N` con
    el N de las entradas, para que lo que se ve cuadre con lo que se cobra. En el de fábrica (sin desviar,
    ×1) la casilla también sale: marcada, se pone la misma desviación con dos cuevas propias del hueco;
    sin marcar no se toca nada y el ejecutable queda idéntico. Comprobado jugando: el
    precio de «Precio de las entradas» sale multiplicado por N.

El hueco se reparte como en el original: desde el último byte no nulo de .text y nunca antes de
0x82AB00 (para no pisar trozos fijos de otros cambios), alineado y sin pasar de la última página
mapeada; la cueva de vallas va antes que el float de entradas.
"""
from __future__ import annotations

import math
import struct

from .pe import ErrorExe, Exe

CLAVE = "economia"
TITULO = "Economía"
DESCRIPCION = "Multiplicadores de las ofertas de televisión y de vallas, y de los ingresos por entradas."

_TV, _TV_K = 0x4BB60F, 0x4BB613
_DUR, _DUR_N = 0x4B56A5, 0x4B56A9
_ENT1, _ENT2, _ENT_P1, _ENT_P2 = 0x4BBC94, 0x4BBD63, 0x4BBC9C, 0x4BBD69
_DISP_G1, _DISP_SALTOS = 0x4383B6, (0x43B709, 0x43B799)
_VAL = 0x4E1121
_ANCLA, _HUECO_DESDE = 0x4BB60F, 0x82AB00
# Trozos fijos del final de .text que se reservan los cambios de estructura (pcf7_estructura): aunque estén a medio
# usar (sus textos no llenan el bloque), lo de aquí no se mete dentro, para que si crecen no lo pisen.
# Deben coincidir con EURO_ANCHO_CUEVA/TAM y EURO_CUEVA/TAM (lo comprueba test_pcf7_economia_pantalla).
_RESERVADOS = ((0x82ADC0, 0x20), (0x82AF80, 0x40))
_ER = (ErrorExe, struct.error, IndexError)


def _intenta(f):
    try:
        return f()
    except _ER:
        return None


def _f32(c: Exe, va: int) -> float:
    return struct.unpack("<f", c.lee(va, 4))[0]


def _redondea(x: float) -> int:
    """Math.round de JavaScript (las mitades hacia arriba)."""
    return math.floor(x + 0.5)


def _le32(n: int) -> list[int]:
    return list(struct.pack("<I", n & 0xFFFFFFFF))


def _lee(c: Exe) -> dict:
    r: dict = {}

    def tv():
        if not c.tiene(_TV, [0x8D, 0x04, 0x12, 0xBA, None, None, None, None, 0x2B, 0xD0,
                             0xB8, 0x1F, 0x85, 0xEB, 0x51]):
            return None
        return {"k": c.u32(_TV_K)}

    def dur():
        return {"n": c.u8(_DUR_N)} if c.tiene(_DUR, [0x8B, 0x56, 0x08, 0x6A, None, 0x89, 0x56, 0x0C, 0xE8]) else None

    def ent():
        if (not c.tiene(_ENT1, [0xDB, 0x44, 0x24, 0x10, 0xD8, 0xC9, 0xD8, 0x0D])
                or not c.tiene(_ENT2, [0xDA, 0x4C, 0x24, 0x10, 0xD8, 0x0D])):
            return None
        p1, p2 = c.u32(_ENT_P1), c.u32(_ENT_P2)
        if p1 != p2:
            return None
        return {"p": p1, "n": _redondea(_f32(c, p1) / 0.01 * 1000) / 1000}

    def disp():
        if not c.tiene(0x4383B0, [0x8B, 0x81, 0x98, 0, 0, 0]):
            return None
        if c.tiene(_DISP_G1, [0x8D, 0x04, 0x40, 0xC3]):
            n = 3
        elif c.tiene(_DISP_G1, [0x6B, 0xC0, None, 0xC3]):
            n = c.u8(_DISP_G1 + 2)
        else:
            return None
        sitios = [(_DISP_G1, 0xC0)]
        for h in _DISP_SALTOS:
            if c.u8(h) != 0xE9:
                return None
            cv = h + 5 + c.i32(h + 1)
            if c.tiene(cv, [0x8D, 0x14, 0x40, 0x89, 0x54, 0x24, 0x04, 0x57, 0xE9]):
                m = 3
            elif c.tiene(cv, [0x6B, 0xD0, None, 0x89, 0x54, 0x24, 0x04, 0x57, 0xE9]):
                m = c.u8(cv + 2)
            else:
                m = None
            if m is None or cv + 13 + c.i32(cv + 9) != h + 5:
                return None
            sitios.append((cv, 0xD0))
        return {"sitios": sitios, "n": n}

    def val():
        if c.tiene(_VAL, [0x0F, 0xAF, 0xE9, 0x89, 0x6E, 0x08]):
            return {"n": 1, "a": None}
        if c.u8(_VAL) != 0xE9:
            return None
        cv = _VAL + 5 + c.i32(_VAL + 1)
        if c.tiene(cv, [0x0F, 0xAF, 0xE9, 0x6B, 0xED, None, 0x89, 0x6E, 0x08, 0xE9]) and cv + 14 + c.i32(cv + 10) == _VAL + 6:
            return {"n": c.u8(cv + 5), "a": cv + 5}
        return None

    for k, f in (("tv", tv), ("dur", dur), ("ent", ent), ("disp", disp), ("val", val)):
        r[k] = _intenta(f)
    return r


def _disp_fabrica(c: Exe) -> bool:
    """¿El precio en pantalla está como en el MANAGER.EXE de fábrica (sin multiplicar) y se puede desviar?
    0x4383B0 `mov eax,[ecx+0x98]; ret` seguido de relleno, y en 0x43B709/0x43B799 `mov [esp+4],eax; push edi`."""
    return (c.tiene(0x4383B0, [0x8B, 0x81, 0x98, 0, 0, 0, 0xC3, 0x90, 0x90, 0x90])
            and all(c.tiene(h, [0x89, 0x44, 0x24, 0x04, 0x57]) for h in _DISP_SALTOS))


def _desvia_pantalla(c: Exe, hueco: "_Hueco", n: int) -> None:
    """Hace que el precio en pantalla se multiplique por N partiendo del de fábrica, como los ejecutables que ya
    lo traen: `imul eax,eax,N; ret` en 0x4383B6 y, en cada uno de los dos sitios, un salto a una cueva propia con
    `imul edx,eax,N; mov [esp+4],edx; push edi; jmp de vuelta` (las 5 instrucciones que pisa el salto)."""
    c.escribe(_DISP_G1, [0x6B, 0xC0, n, 0xC3])
    for h in _DISP_SALTOS:
        cv = hueco.pide(16, 16)
        c.escribe(cv, [0x6B, 0xD0, n, 0x89, 0x54, 0x24, 0x04, 0x57, 0xE9, *_le32((h + 5) - (cv + 13))])
        c.escribe(h, [0xE9, *_le32(cv - (h + 5))])


class _Hueco:
    """Reparto del hueco de ceros del final de .text, igual que el original."""

    def __init__(self, c: Exe):
        self.c, self.top = c, 0
        s = next(s for s in c.secciones if s["va"] <= _ANCLA < s["va"] + s["rs"])
        self.fin = min(s["rs"], math.ceil(s["vs"] / 0x1000) * 0x1000)
        self.s, self.lim = s, s["va"] + self.fin

    def pide(self, n: int, al: int) -> int:
        if not self.top:
            i = self.fin - 1
            while i > 0 and self.c.d[self.s["raw"] + i] == 0:
                i -= 1
            self.top = max(self.s["va"] + i + 1, min(_HUECO_DESDE, self.lim))
        a = math.ceil(self.top / al) * al
        for ini, tam in _RESERVADOS:              # nunca dentro de un trozo fijo reservado
            if a < ini + tam and a + n > ini:
                a = math.ceil((ini + tam) / al) * al
        if a + n > self.lim:
            raise ErrorExe("No queda hueco libre al final de .text.")
        self.top = a + n
        return a


def campos(mb: bytes) -> list[dict] | None:
    r = _lee(Exe(mb))
    out = []
    if r["tv"]:
        out.append({"clave": "tv", "tipo": "int", "label": "Ofertas de televisión (102 = ×1)", "valor": r["tv"]["k"],
                    "fabrica": 102, "min": 102, "max": 2040,
                    "help": "El importe base de cada oferta se multiplica por este número/102: 102 = ×1 (de "
                            "fábrica), 153 = ×1,5, 306 = ×3, 510 = ×5, 1020 = ×10, 2040 = ×20."})
    if r["dur"]:
        out.append({"clave": "dur", "tipo": "int", "label": "Duración de cada oferta de televisión (años)",
                    "valor": r["dur"]["n"], "fabrica": 5, "min": 1, "max": 9,
                    "help": "Años que dura cada contrato de televisión."})
    if r["val"]:
        out.append({"clave": "val", "tipo": "int", "label": "Ofertas de vallas (multiplicador)", "valor": r["val"]["n"],
                    "fabrica": 1, "min": 1, "max": 127,
                    "help": "Cada oferta de vallas = precio × vallas × partidos, multiplicado por este valor."})
    if r["ent"]:
        out.append({"clave": "ent", "tipo": "int", "label": "Entradas: ingresos por partido (multiplicador)",
                    "valor": _redondea(r["ent"]["n"]), "fabrica": 1, "min": 1, "max": 20,
                    "help": "Ingresos por partido = espectadores × precio × 0,01 × este valor."})
        if r["disp"] or _disp_fabrica(Exe(mb)):
            ahora = r["disp"]["n"] if r["disp"] else 1
            out.append({"clave": "disp", "tipo": "bool", "valor": False, "fabrica": False,
                        "label": f"Multiplicar también el precio mostrado en pantalla (ahora ×{ahora})",
                        "help": "Al guardar, el precio que enseña el juego pasa a multiplicarse por el mismo número "
                                "que las entradas, para que cuadre con los ingresos. Sin marcar, se queda como está "
                                f"(ahora ×{ahora})."})
    return out or None


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    r = _lee(c)
    if not (r["tv"] or r["val"] or r["ent"]):
        raise ErrorExe("Economía: no se reconoce el código en este ejecutable.")
    hueco = _Hueco(c)

    def rango(x, a, b, t):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not a <= x <= b:
            raise ErrorExe(f"{t}: valor entre {a} y {b}.")
        return x

    if "tv" in valores:
        if not r["tv"]:
            raise ErrorExe("Ofertas de TV: no se reconoce el código en este ejecutable.")
        c.escribe(_TV_K, _le32(_redondea(rango(valores["tv"], 102, 2040, "Televisión"))))
    if "dur" in valores and r["dur"]:
        n = rango(valores["dur"], 1, 9, "Duración")
        if n != int(n):
            raise ErrorExe("Duración: valor entre 1 y 9.")
        c.escribe(_DUR_N, [int(n)])
    if "val" in valores:
        if not r["val"]:
            raise ErrorExe("Vallas: no se reconoce el código en este ejecutable.")
        n = _redondea(rango(valores["val"], 1, 127, "Vallas"))
        if r["val"]["a"]:
            c.escribe(r["val"]["a"], [n])
        elif n > 1:
            cv = hueco.pide(16, 16)
            # imul ebp,ecx; imul ebp,ebp,N; mov [esi+8],ebp; jmp 0x4E1127
            c.escribe(cv, [0x0F, 0xAF, 0xE9, 0x6B, 0xED, n, 0x89, 0x6E, 0x08, 0xE9, *_le32((_VAL + 6) - (cv + 14))])
            c.escribe(_VAL, [0xE9, *_le32(cv - (_VAL + 5)), 0x90])
    if "ent" in valores:
        if not r["ent"]:
            raise ErrorExe("Entradas: no se reconoce el código en este ejecutable.")
        n = _redondea(rango(valores["ent"], 1, 20, "Entradas"))
        if abs(n - r["ent"]["n"]) > 1e-6:
            p = r["ent"]["p"]
            if not 0x82A8F2 <= p < 0x82B000:
                p = hueco.pide(4, 4)
                c.escribe(_ENT_P1, _le32(p))
                c.escribe(_ENT_P2, _le32(p))
            c.escribe(p, struct.pack("<f", 0.01 * n))
        if valores.get("disp") and r["disp"]:
            for a, reg in r["disp"]["sitios"]:
                c.escribe(a, [0x6B, reg, n])   # imul eax|edx, eax, N
        elif valores.get("disp") and n > 1 and _disp_fabrica(c):
            _desvia_pantalla(c, hueco, n)      # de fábrica: con ×1 no hace falta tocar nada
    out = c.bytes()
    _comprueba(out, valores)
    return out


def _comprueba(mb: bytes, valores: dict) -> None:
    """Relee el ejecutable escrito: si algo pedido no ha quedado así, no se guarda nada."""
    r = _lee(Exe(mb))
    mal = []
    if "tv" in valores and (not r["tv"] or r["tv"]["k"] != _redondea(valores["tv"])):
        mal.append("televisión")
    if "dur" in valores and r["dur"] and r["dur"]["n"] != valores["dur"]:
        mal.append("duración")
    if "val" in valores and (not r["val"] or r["val"]["n"] != valores["val"]):
        mal.append("vallas")
    if "ent" in valores:
        n = _redondea(valores["ent"])
        if not r["ent"] or abs(r["ent"]["n"] - n) > 1e-6:
            mal.append("entradas")
        elif valores.get("disp") and (r["disp"] or n > 1):
            c = Exe(mb)
            if not r["disp"] or any(not c.tiene(a, [0x6B, reg, n]) for a, reg in r["disp"]["sitios"]):
                mal.append("precio en pantalla")
    if mal:
        raise ErrorExe("Economía: el cambio no ha quedado aplicado (" + ", ".join(mal) + "); no se guarda nada.")
