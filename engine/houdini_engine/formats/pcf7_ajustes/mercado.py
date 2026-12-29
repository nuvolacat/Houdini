"""Mercado de la máquina: cuándo intenta fichar cada equipo y a qué jugadores mira.

Todo está en la rutina diaria de fichajes de la máquina (0x4B6CA0), que se ejecuta una vez al día
por equipo. Son nueve bytes inmediatos de comparaciones; el resto del código se comprueba entero
(los nueve bytes, comodín) antes de tocar nada:

  · Cabecera (0x4B6CCC):
      - `cmp eax, PLANTILLA` (byte en 0x4B6CD1): solo lo intenta si la plantilla tiene MENOS de
        ese número de jugadores (25 de fábrica);
      - `call rand(n)` con n = jugadores y `cmp eax, TOPE` (0x4B6CE3): sigue si rand(n) < TOPE, es
        decir, con probabilidad TOPE/n (16 de fábrica: con 16 jugadores o menos, siempre);
      - si [equipo+0x50] = 0, `push UNO; call rand` (0x4B6CF2): esos equipos solo lo intentan
        1 de cada UNO días (35 de fábrica).
  · Ventana de medias: cada fuente de candidatos compara la media de cuatro atributos del
    candidato con la media de la plantilla del equipo y lo descarta si es menor que media−INF o
    mayor que media+SUP (`lea ecx,[ebx+INF]`/`add eax,SUP` o equivalentes):
      - transferibles (0x4B709C): INF en 0x4B70A2, SUP en 0x4B70AD (2 y 4 de fábrica);
      - cedibles      (0x4B735F): INF en 0x4B7365, SUP en 0x4B736C (2 y 4);
      - búsqueda general (0x4B7498): INF en 0x4B749A, SUP en 0x4B74A7 (2 y 2).

El original exige los tres valores de «intento» y los dos de cada fuente a la vez; aquí lo que no
viene en `valores` se rellena con lo que ya tiene el ejecutable (no cambia nada en él).
"""
from __future__ import annotations

from .pe import ErrorExe, Exe

CLAVE = "mercado"
TITULO = "Mercado"
DESCRIPCION = ("Cómo busca fichajes la máquina: qué jugadores mira según su media y con qué frecuencia "
               "lo intenta cada equipo.")

_S_CAB, _S_TRA, _S_CED, _S_GEN = 0x4B6CCC, 0x4B709C, 0x4B735F, 0x4B7498
_TPL = {
    _S_CAB: bytes.fromhex("8b462483f8190f83ba0c000050e8127b020083c40483f8100f83a80c00008a465084c075126a23e8"),
    _S_TRA: bytes.fromhex("8b4424248d4b023bc10f87af01000083c0043bd80f87a4010000"),
    _S_CED: bytes.fromhex("8b4424248d4f023bc1773b83c0043bf87734"),
    _S_GEN: bytes.fromhex("8d4b023bc10f87020200008bd083c2023bda0f87f5010000"),
}
# clave → (dirección del byte, mínimo, máximo, fábrica, etiqueta, ayuda)
_INT = {
    "plantilla": (0x4B6CD1, 1, 60, 25, "Solo intenta fichar con menos de… jugadores",
                  "Un equipo de la máquina solo busca fichajes mientras su plantilla tenga menos de este "
                  "número de jugadores."),
    "tope": (0x4B6CE3, 1, 60, 16, "Probabilidad diaria de intentarlo (tope / n jugadores)",
             "Con n jugadores, cada día lo intenta con probabilidad tope/n; con tope o menos jugadores, siempre."),
    "uno": (0x4B6CF2, 1, 127, 35, "Equipos con el indicador de mercado a 0: 1 de cada N días",
            "Los equipos con el indicador +0x50 a 0 solo lo intentan 1 de cada N días. De fábrica casi no fichan."),
}
_FUENTES = {"tra": "Transferibles", "ced": "Cedibles", "gen": "Búsqueda general"}
_VEN = {"tra": (0x4B70A2, 0x4B70AD, 2, 4), "ced": (0x4B7365, 0x4B736C, 2, 4), "gen": (0x4B749A, 0x4B74A7, 2, 2)}
_LIBRES = {a for a, *_ in _INT.values()} | {a for i, s, *_ in _VEN.values() for a in (i, s)}


def _patron(ini: int, tpl: bytes) -> list:
    return [None if ini + i in _LIBRES else b for i, b in enumerate(tpl)]


def _lee(c: Exe) -> dict | None:
    if not all(c.tiene(s, _patron(s, t)) for s, t in _TPL.items()):
        return None
    v = {k: c.u8(a) for k, (a, *_) in _INT.items()}
    for k, (ai, as_, _, _) in _VEN.items():
        v[f"{k}_inf"], v[f"{k}_sup"] = c.u8(ai), c.u8(as_)
    return v


def campos(mb: bytes) -> list[dict] | None:
    v = _lee(Exe(mb))
    if v is None:
        return None
    out = [{"clave": k, "tipo": "int", "label": lab, "help": h, "valor": v[k], "fabrica": f, "min": mn, "max": mx}
           for k, (_, mn, mx, f, lab, h) in _INT.items()]
    for k, (_, _, fi, fs) in _VEN.items():
        out.append({"clave": f"{k}_inf", "tipo": "int", "label": f"{_FUENTES[k]}: hasta cuántos puntos por debajo",
                    "valor": v[f"{k}_inf"], "fabrica": fi, "min": 0, "max": 60,
                    "help": "La máquina solo considera a un candidato si su media no está más de estos puntos por "
                            "debajo de la media de su plantilla."})
        out.append({"clave": f"{k}_sup", "tipo": "int", "label": f"{_FUENTES[k]}: hasta cuántos puntos por encima",
                    "valor": v[f"{k}_sup"], "fabrica": fs, "min": 0, "max": 60,
                    "help": "…ni más de estos puntos por encima. Una ventana más ancha por arriba hace que los "
                            "jugadores de media alta reciban ofertas."})
    return out


def _entero(x, mn: int, mx: int, txt: str) -> int:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x != int(x) or not mn <= x <= mx:
        raise ErrorExe(f"{txt}: valor entre {mn} y {mx}.")
    return int(x)


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    v = _lee(c)
    if v is None:
        raise ErrorExe("Mercado: no se reconoce el código en este ejecutable.")
    if any(k in valores for k in _INT):
        txt = {"plantilla": "Mercado, plantilla máxima para fichar",
               "tope": "Mercado, probabilidad de intento (n de cada plantilla)", "uno": "Mercado, 1 de cada N días"}
        for k, (a, mn, mx, *_) in _INT.items():
            c.escribe(a, [_entero(valores.get(k, v[k]), mn, mx, txt[k])])
    for k, (ai, as_, _, _) in _VEN.items():
        ki, ks = f"{k}_inf", f"{k}_sup"
        if ki in valores or ks in valores:
            c.escribe(ai, [_entero(valores.get(ki, v[ki]), 0, 60, f"{_FUENTES[k]}, margen inferior")])
            c.escribe(as_, [_entero(valores.get(ks, v[ks]), 0, 60, f"{_FUENTES[k]}, margen superior")])
    return c.bytes()
