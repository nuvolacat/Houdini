"""Personal técnico: plazos del secretario técnico y del ojeador, capacidad del entrenador de juveniles
y tiempo que tarda la Cartera de fichajes en dar información.

El original reconoce dos compilaciones con la misma lógica y distintas direcciones: «v28» (el
MANAGER.EXE de PCF7 con la extensión) y «orig» (el MANAGER.EXE de fábrica). Se portan las dos.
Casi todo son plazos aleatorios con la forma `push N; call rand; add esp,4; add al,B`: duran
B + rand(N) semanas, de B a B+N−1. Para un mínimo y un máximo se escribe N = máx−mín+1 y B = mín.

  · Secretario técnico (v28: 0x48DF90 y 0x4ACE5E; orig: 0x4826F8 y 0x49FAD7): las dos rutinas que
    ponen el plazo de una búsqueda de jugadores. Se escriben las dos igual (18–24 de fábrica).
  · Ojeador (v28: `push N` en 0x46A543, cálculo en 0x46A588; orig: 0x46123D y 0x461282). De fábrica
    el plazo es rand(N)+K−(nivel redondeado a par) con K=20, N=6 (de 18–23 semanas con nivel 1 a
    10–15 con nivel 9). Para un plazo FIJO se anulan con NOPs las instrucciones que restan el nivel
    (v28: `sub cl,dl` 2A CA en 0x46A590) y K pasa a ser el mínimo; volver a «según el nivel» repone
    N=6, K=20 y esas instrucciones.
  · Entrenador de juveniles (v28: 0x4B8145; orig: 0x4AAAC5): función que devuelve cuántos juveniles
    entrena a la vez según su nivel (`mov eax,X; ret` para niveles 1-2, 3-4 y 5-6, y `add eax,X`
    para 7-8; el 9 es el de 7-8 más uno). De fábrica 1, 2, 2 y 3.
  · Cartera de fichajes (v28 en 0x4CC840…; orig igual desplazado −0xDC30): espera inicial del
    secretario según el país del club del jugador (España con datos: fija, `mov byte [esi+0x24],X`
    en 0x4CC87B; España otros casos, Europa y resto del mundo: tres `rand` con suma) y la segunda
    fase (v28: `push N` en 0x4CC919, `inc al` FE C0 en 0x4CC977, 1–2 de fábrica). Para cambiar la
    segunda fase `inc al` se convierte en `add al,mín` (04 mín); si se deja como está no se toca.

El original exige los dos extremos de cada plazo y los cuatro valores de juveniles a la vez; aquí lo
que no viene en `valores` se rellena con lo que ya tiene el ejecutable. Si el ojeador está «según el
nivel», su mínimo y máximo detectados son los del nivel 5 (lo mismo que enseña el original).
"""
from __future__ import annotations

import math
import struct

from .pe import ErrorExe, Exe

CLAVE = "personal"
TITULO = "Personal técnico"
DESCRIPCION = ("Plazos del secretario técnico y del ojeador, capacidad del entrenador de juveniles y tiempo "
               "que tarda la Cartera de fichajes en dar información.")

_FAMS = [
    {"id": "v28", "rand": 0x4DE7F0, "car": 0, "f2": (0x4CC919, 0x4CC96F, 0x4CC977), "juv": 0x4B8145,
     "sec": [(0x48DF90, [0x04, None, 0x88, 0x46, 0x07], 11), (0x4ACE5E, [0x83, 0xC0, None, 0x88, 0x45, 0x07], 12)]},
    {"id": "orig", "rand": 0x4D02B0, "car": -0xDC30, "f2": (0x4BECE2, 0x4BED3D, 0x4BED45), "juv": 0x4AAAC5,
     "sec": [(0x4826F8, [0x83, 0xC0, None, 0x88, 0x47, 0x07], 12), (0x49FAD7, [0x83, 0xC0, None, 0x88, 0x47, 0x07], 12)]},
]
_JUV_PAT = [0x8A, 0x49, 0x01, 0x80, 0xF9, 0x02, 0x77, 0x06, 0xB8, None, 0, 0, 0, 0xC3, 0x80, 0xF9, 0x04, 0x77, 0x06,
            0xB8, None, 0, 0, 0, 0xC3, 0x80, 0xF9, 0x06, 0x77, 0x06, 0xB8, None, 0, 0, 0, 0xC3, 0xB2, 0x08, 0x3A,
            0xD1, 0x1B, 0xC0, 0xF7, 0xD8, 0x83, 0xC0, None, 0xC3]
_OJE_NIVEL = [0xB9, None, 0, 0, 0, 0x42, 0x57, 0xD1, 0xEA, 0xD1, 0xE2, 0x2B, 0xCA, 0x03, 0xC1, 0x88, 0x47, 0x07]
_OJE_FIJO = [0xB9, None, 0, 0, 0, 0x90, 0x57, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x03, 0xC1, 0x88, 0x47, 0x07]
_ER = (ErrorExe, struct.error, IndexError)


def _intenta(f):
    try:
        return f()
    except _ER:
        return None


def _le32(n: int) -> list[int]:
    return list(struct.pack("<I", n & 0xFFFFFFFF))


def _redondea(x) -> int:
    return math.floor(x + 0.5)


def _suma(c: Exe, a: int, sufijo, bd: int, rnd: int):
    """`push N; call rand; add esp,4; add al,B`: plazo de B a B+N−1."""
    if c.u8(a) != 0x6A or not c.llama_a(a + 2, rnd) or not c.tiene(a + 7, [0x83, 0xC4, 0x04]) or not c.tiene(a + 10, sufijo):
        return None
    n, b = c.u8(a + 1), c.u8(a + bd)
    return {"ra": a + 1, "ba": a + bd, "min": b, "max": b + n - 1}


def _nivel(k: int, n: int, nivel: int):
    e = ((nivel + 1) >> 1) << 1
    return k - e, k - e + n - 1


def _ojeador(c: Exe):
    def v28(fijo: bool):
        a = 0x46A543
        if c.u8(a) != 0x6A or not c.tiene(a + 2, [0x88, 0x47, 0x10]) or not c.llama_a(0x46A575, 0x4DE7F0):
            return None
        resta = [0x90, 0x90] if fijo else [0x2A, 0xCA]
        if not c.tiene(0x46A588, [0xB1, None, 0x42, 0x57, 0xD1, 0xEA, 0xD0, 0xE2, *resta, 0x02, 0xC1, 0x88, 0x47, 0x07]):
            return None
        n, b = c.u8(a + 1), c.u8(0x46A589)
        if fijo:
            return {"fam": "v28", "tipo": "fijo", "ra": a + 1, "ba": 0x46A589, "min": b, "max": b + n - 1}
        return {"fam": "v28", "tipo": "nivel", "ra": a + 1, "ba": 0x46A589, "k": b, "n": n}

    def orig():
        a = 0x46123D
        if c.u8(a) != 0x6A or not c.tiene(a + 2, [0x88, 0x4F, 0x10]) or not c.llama_a(0x46126F, 0x4D02B0):
            return None
        n = c.u8(a + 1)
        if c.tiene(0x461282, _OJE_NIVEL):
            return {"fam": "orig", "tipo": "nivel", "ra": a + 1, "k": c.u32(0x461283), "n": n}
        if c.tiene(0x461282, _OJE_FIJO):
            b = c.u32(0x461283)
            return {"fam": "orig", "tipo": "fijo", "ra": a + 1, "ba": 0x461283, "min": b, "max": b + n - 1}
        return None

    return _intenta(lambda: v28(True)) or _intenta(lambda: v28(False)) or _intenta(orig)


def _lee(c: Exe) -> dict:
    r = {"sec": None, "juv": None, "car": None}
    for f in _FAMS:
        rnd = f["rand"]
        if not r["sec"]:
            def sec():
                s = [_suma(c, a, suf, bd, rnd) for a, suf, bd in f["sec"]]
                return None if any(x is None for x in s) else {"sitios": s, "min": s[0]["min"], "max": s[0]["max"]}
            r["sec"] = _intenta(sec)
        if not r["juv"]:
            def juv():
                a = f["juv"]
                if not c.tiene(a, _JUV_PAT):
                    return None
                ad = [a + 9, a + 20, a + 31, a + 46]
                return {"ad": ad, "v": [c.u8(x) for x in ad]}
            r["juv"] = _intenta(juv)
        if not r["car"]:
            def car():
                d = f["car"]
                suf = [0x04, None, 0x88, 0x46, 0x24]
                esp2, eur, res = (_suma(c, a + d, suf, 11, rnd) for a in (0x4CC840, 0x4CC855, 0x4CC86A))
                if not esp2 or not eur or not res or not c.tiene(0x4CC87B + d, [0xC6, 0x46, 0x24, None]):
                    return None
                p, q, w = f["f2"]
                if c.u8(p) != 0x6A or not c.llama_a(q, rnd) or not c.tiene(q + 5, [0x83, 0xC4, 0x04]):
                    return None
                if c.tiene(w, [0xFE, 0xC0, 0x88, 0x46, 0x24]):
                    fb = 1      # inc al
                elif c.tiene(w, [0x04, None, 0x88, 0x46, 0x24]):
                    fb = c.u8(w + 1)
                else:
                    return None
                return {"esp1": {"a": 0x4CC87E + d, "n": c.u8(0x4CC87E + d)}, "esp2": esp2, "eur": eur, "res": res,
                        "f2": {"ra": p + 1, "ba": w, "min": fb, "max": fb + c.u8(p + 1) - 1}}
            r["car"] = _intenta(car)
    r["oje"] = _ojeador(c)
    return r


_CAR = [("esp2", "España, otros casos", 2, 3), ("eur", "Países europeos de la tabla del juego", 3, 5),
        ("res", "Resto del mundo", 5, 7), ("f2", "Segunda fase (todos los jugadores)", 1, 2)]
_JUV = ["Niveles 1-2", "Niveles 3-4", "Niveles 5-6", "Niveles 7-8"]


def _rango(k, mn, mx, fab, label, valor, help_):
    return {"clave": k, "tipo": "int", "label": label, "valor": valor, "fabrica": fab, "min": mn, "max": mx, "help": help_}


def campos(mb: bytes) -> list[dict] | None:
    r = _lee(Exe(mb))
    if not (r["sec"] or r["oje"] or r["juv"] or r["car"]):
        return None
    out = []
    if r["sec"]:
        h = ("Semanas que tarda el secretario técnico en terminar una búsqueda de jugadores: un número al azar "
             "entre el mínimo y el máximo. De fábrica, de 18 a 24.")
        out += [_rango("sec_min", 1, 60, 18, "Secretario técnico: semanas (mínimo)", r["sec"]["min"], h),
                _rango("sec_max", 1, 60, 24, "Secretario técnico: semanas (máximo)", r["sec"]["max"], h)]
    j = r["oje"]
    if j:
        mn, mx = _nivel(j["k"], j["n"], 5) if j["tipo"] == "nivel" else (j["min"], j["max"])
        h = ("Plazo fijo de las búsquedas de juveniles del ojeador (solo con el plazo «fijo»). De fábrica depende "
             "del nivel: de 18–23 semanas con nivel 1 a 10–15 con nivel 9 (14–19 con nivel 5).")
        out += [{"clave": "oje_modo", "tipo": "opcion", "label": "Ojeador: plazo de las búsquedas", "valor": j["tipo"],
                 "fabrica": "nivel", "opciones": [{"valor": "nivel", "texto": "Según el nivel del ojeador (de fábrica)"},
                                                  {"valor": "fijo", "texto": "Fijo (mínimo y máximo)"}],
                 "help": "Con un plazo fijo da igual el nivel del ojeador."},
                _rango("oje_min", 1, 60, 14, "Ojeador: semanas (mínimo)", mn, h),
                _rango("oje_max", 1, 60, 19, "Ojeador: semanas (máximo)", mx, h)]
    if r["juv"]:
        for i, (t, f) in enumerate(zip(_JUV, [1, 2, 2, 3])):
            out.append(_rango(f"juv{i + 1}", 1, 40, f, f"Entrenador de juveniles: capacidad, {t.lower()}",
                              r["juv"]["v"][i], "Jugadores que puede entrenar a la vez según el nivel del entrenador. "
                              "El nivel 9 es siempre el del tramo 7-8 más uno."))
    if r["car"]:
        k = r["car"]
        h = ("Semanas que espera el secretario al añadir un jugador a la Cartera (según el país de su equipo) antes "
             "de la segunda fase; al acabar se muestra la información del contrato. Los libres la tienen al momento.")
        out.append(_rango("car_esp1", 1, 30, 1, "Cartera: equipo español con datos (semanas fijas)", k["esp1"]["n"], h))
        for g, t, fmn, fmx in _CAR:
            out += [_rango(f"car_{g}_min", 1, 30, fmn, f"Cartera: {t} (mínimo)", k[g]["min"], h),
                    _rango(f"car_{g}_max", 1, 30, fmx, f"Cartera: {t} (máximo)", k[g]["max"], h)]
    return out


def _par(valores: dict, kmin: str, kmax: str, det_min: int, det_max: int, txt: str, tope: int):
    def rg(x, t):
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            raise ErrorExe(f"{t}: valor entre 1 y {tope}.")
        x = _redondea(x)
        if not 1 <= x <= tope:
            raise ErrorExe(f"{t}: valor entre 1 y {tope}.")
        return x
    mn = rg(valores.get(kmin, det_min), txt + " (mínimo)")
    mx = rg(valores.get(kmax, det_max), txt + " (máximo)")
    if mx < mn:
        raise ErrorExe(f"{txt}: el máximo no puede ser menor que el mínimo.")
    return mn, mx - mn + 1


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    r = _lee(c)
    if not (r["sec"] or r["oje"] or r["juv"] or r["car"]):
        raise ErrorExe("Personal técnico: no se reconoce el código en este ejecutable.")
    hay = lambda *ks: any(k in valores for k in ks)  # noqa: E731

    if hay("sec_min", "sec_max"):
        s = r["sec"]
        if not s:
            raise ErrorExe("Secretario: no se reconoce el código en este ejecutable.")
        mn, rg = _par(valores, "sec_min", "sec_max", s["min"], s["max"], "Secretario técnico", 60)
        for x in s["sitios"]:
            c.escribe(x["ra"], [rg])
            c.escribe(x["ba"], [mn])

    if hay("oje_modo", "oje_min", "oje_max"):
        j = r["oje"]
        if not j:
            raise ErrorExe("Ojeador: no se reconoce el código en este ejecutable.")
        modo = valores.get("oje_modo", j["tipo"] if not hay("oje_min", "oje_max") else "fijo")
        if modo == "nivel":
            if j["tipo"] == "fijo":     # volver al cálculo por nivel de fábrica
                if j["fam"] == "v28":
                    c.escribe(0x46A544, [6])
                    c.escribe(0x46A588, [0xB1, 0x14])
                    c.escribe(0x46A590, [0x2A, 0xCA])
                else:
                    c.escribe(j["ra"], [6])
                    c.escribe(0x461282, [0xB9, *_le32(0x14), 0x42, 0x57, 0xD1, 0xEA, 0xD1, 0xE2, 0x2B, 0xCA])
        elif modo == "fijo":
            dmn, dmx = _nivel(j["k"], j["n"], 5) if j["tipo"] == "nivel" else (j["min"], j["max"])
            mn, rg = _par(valores, "oje_min", "oje_max", dmn, dmx, "Ojeador", 60)
            if j["fam"] == "v28":
                c.escribe(0x46A544, [rg])
                c.escribe(0x46A589, [mn])
                c.escribe(0x46A590, [0x90, 0x90])
            else:
                c.escribe(j["ra"], [rg])
                c.escribe(0x461282, [0xB9, *_le32(mn), 0x90, 0x57, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90])
        else:
            raise ErrorExe("Ojeador: modo desconocido.")

    if hay("juv1", "juv2", "juv3", "juv4"):
        jv = r["juv"]
        if not jv:
            raise ErrorExe("Entrenador de juveniles: no se reconoce el código en este ejecutable.")
        for i, a in enumerate(jv["ad"]):
            x = valores.get(f"juv{i + 1}", jv["v"][i])
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not 1 <= _redondea(x) <= 40:
                raise ErrorExe("Capacidad del entrenador de juveniles: valor entre 1 y 40.")
            c.escribe(a, [_redondea(x)])

    if hay("car_esp1", *(f"car_{g}_{m}" for g, *_ in _CAR for m in ("min", "max"))):
        k = r["car"]
        if not k:
            raise ErrorExe("Cartera: no se reconoce el código en este ejecutable.")
        if "car_esp1" in valores:
            x = valores["car_esp1"]
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not 1 <= _redondea(x) <= 30:
                raise ErrorExe("Cartera, España con datos: valor entre 1 y 30.")
            c.escribe(k["esp1"]["a"], [_redondea(x)])
        txt = {"esp2": "Cartera, España", "eur": "Cartera, Europa", "res": "Cartera, resto del mundo",
               "f2": "Cartera, segunda fase"}
        for g, *_ in _CAR:
            kmin, kmax = f"car_{g}_min", f"car_{g}_max"
            if not hay(kmin, kmax):
                continue
            s = k[g]
            mn, rg = _par(valores, kmin, kmax, s["min"], s["max"], txt[g], 30)
            if g != "f2":
                c.escribe(s["ra"], [rg])
                c.escribe(s["ba"], [mn])
            elif not (mn == s["min"] and mn + rg - 1 == s["max"]):
                c.escribe(s["ra"], [rg])
                c.escribe(s["ba"], [0x04, mn])     # inc al → add al,mín
    return c.bytes()
