"""Progreso de jugadores: cuánto suben los jóvenes y cuánto bajan los veteranos cada año.

Todo está en la función de desarrollo anual de cada jugador de la extensión (0x4C9FF0):

  · Veteranos (bloque en 0x4CA027): `cmp eax, EDAD; jb …` (0x4CA029, 30 de fábrica). Desde esa
    edad, cada uno de cuatro atributos (Velocidad, Resistencia, Agresividad, Entradas) se compara
    con `cmp al, U` y, si vale al menos U, se le resta `sub al, D`. Los U están en 0x4CA033,
    0x4CA045, 0x4CA057, 0x4CA069 (35, 35, 33, 33) y los D en 0x4CA037, 0x4CA049, 0x4CA05B,
    0x4CA071 (5, 5, 3, 3).
  · Jóvenes (bloque en 0x4CA07D): `cmp eax, EDAD; jae …` (0x4CA07F, 25 de fábrica): a los menores
    de esa edad (fuera del equipo oculto de juveniles, 0x26E3) se les hace la media de Calidad,
    Velocidad, Resistencia y Agresividad. Tres tramos: `cmp eax, T` (media menor de T: 85, 90, 95
    en 0x4CA0E0, 0x4CA0FB, 0x4CA10D), `cmp dword [esi+28h], M` (partidos jugados esta temporada:
    20, 15, 10 en 0x4CA0EF, 0x4CA101, 0x4CA113) y `mov byte [esp+10h], A` (lo que suben: 3, 2, 1
    en 0x4CA0F6, 0x4CA108, 0x4CA11A). Si no llega a los partidos de su tramo, prueba el siguiente.
  · Atributos secundarios (opcional): en 0x4CA11B el juego hace `mov eax, [esp+10h]; and eax, 0FFh`
    (9 bytes) para sumar la subida a los cuatro principales. Se cambia por un `jmp` a un trocito de
    código (~60 bytes, en el hueco de ceros del final de .text, 0x82AB80 si está libre) que suma
    también la subida a los atributos de 0xA5 a 0xAA (Remate, Regate, Pase, Tiro, Entradas y
    Portero; los que valen menos de 25 no suben y el tope es 99), repite esas dos instrucciones y
    vuelve a 0x4CA124. Desactivarlo deja la instrucción original y vuelve a poner ceros.

Todo se comprueba antes contra el código conocido (con los números como comodines); si no casa,
el ajuste no se ofrece y no se escribe nada.
"""
from __future__ import annotations

from .pe import ErrorExe, Exe, le32

CLAVE = "progreso"
TITULO = "Progreso de jugadores"
DESCRIPCION = ("Cuánto suben los jóvenes cada año y si necesitan jugar partidos, qué atributos suben con "
               "ellos y cuánto bajan los veteranos.")

_VET0, _JOV0, _HOOK, _VUELTA, _PREF, _RESERVA = 0x4CA027, 0x4CA07D, 0x4CA11B, 0x4CA124, 0x82AB80, 0x40
_TPL_VET = bytes.fromhex(
    "83f81e72518a86a10000003c2372082c058886a10000008a86a20000003c2372082c058886a20000008a86a30000003c"
    "2172082c038886a30000008a86a90000003c210f82010100002c038886a9000000e9f4000000")
_TPL_JOV = bytes.fromhex(
    "83f8190f83eb00000066817e18e3260f84df0000008a86a40000008a9ea10000008a96a20000008844241c8be88a86a3"
    "0000008bcb8854241481e2ff00000081e1ff0000008bf88844241881e7ff0000008d041181e5ff00000003c703c5c1e8"
    "0283f855731680bead000000207406837e28147207c644241003eb2283f85a730d837e280f7207c644241002eb1083f8"
    "5f7361837e280a725bc644241001")
# Bytes de las plantillas que son los números ajustables (no se comprueban).
_ED_VET = {0x4CA029, 0x4CA033, 0x4CA037, 0x4CA045, 0x4CA049, 0x4CA057, 0x4CA05B, 0x4CA069, 0x4CA071}
_ED_JOV = {0x4CA07F, 0x4CA0E0, 0x4CA0EF, 0x4CA0F6, 0x4CA0FB, 0x4CA101, 0x4CA108, 0x4CA10D, 0x4CA113,
           0x4CA11A}
_HOOK_ORIG = bytes.fromhex("8b44241025ff000000")      # mov eax,[esp+10h]; and eax,0FFh
# push edx; push ecx; movzx eax, byte [esp+18h]; mov ecx, 0A5h; bucle: movzx edx, byte [esi+ecx];
# cmp edx, 19h; jb sig; add edx, eax; cmp edx, 63h; jge sig; mov [esi+ecx], dl; sig: inc ecx;
# cmp ecx, 0ABh; jb bucle; pop ecx; pop edx; (instrucciones originales); jmp 0x4CA124
_CUEVA = bytes.fromhex(
    "52510fb6442418b9a50000000fb6140e83fa19720a01c283fa637d0388140e4181f9ab00000072e4595a8b44241025"
    "ff000000e9")
_VET_EDAD, _VET_U, _VET_D = 0x4CA029, [0x4CA033, 0x4CA045, 0x4CA057, 0x4CA069], [0x4CA037, 0x4CA049,
                                                                                  0x4CA05B, 0x4CA071]
_JOV_EDAD, _JOV_T, _JOV_M, _JOV_A = 0x4CA07F, [0x4CA0E0, 0x4CA0FB, 0x4CA10D], [0x4CA0EF, 0x4CA101,
                                                                                 0x4CA113], [0x4CA0F6,
                                                                                             0x4CA108,
                                                                                             0x4CA11A]
NOMBRES = ["Velocidad", "Resistencia", "Agresividad", "Entradas"]
FABRICA = {"jov": {"edad": 25, "tr": [{"t": 85, "a": 3, "m": 20}, {"t": 90, "a": 2, "m": 15},
                                      {"t": 95, "a": 1, "m": 10}]},
           "vet": {"edad": 30, "at": [{"u": 35, "d": 5}, {"u": 35, "d": 5}, {"u": 33, "d": 3},
                                      {"u": 33, "d": 3}]}}


def _coincide(c: Exe, ini: int, tpl: bytes, libres: set) -> bool:
    try:
        return all(ini + i in libres or c.u8(ini + i) == b for i, b in enumerate(tpl))
    except ErrorExe:
        return False


def _zona(c: Exe):
    """[inicio, fin) del hueco libre al final de .text (hasta el final de la última página mapeada)."""
    for s in c.secciones:
        if s["va"] <= _HOOK < s["va"] + s["rs"]:
            return s["va"] + s["vs"], s["va"] + min(s["rs"], -(-s["vs"] // 0x1000) * 0x1000)
    return None


def _elegir_base(c: Exe):
    z = _zona(c)
    if not z:
        return None

    def ok(a):
        return a >= z[0] and a + _RESERVA <= z[1] and not any(c.lee(a, _RESERVA))

    if ok(_PREF):
        return _PREF
    a = -(-z[0] // 16) * 16
    while a + _RESERVA <= z[1]:
        if ok(a):
            return a
        a += 16
    return None


def _lee(c: Exe):
    if not _coincide(c, _VET0, _TPL_VET, _ED_VET) or not _coincide(c, _JOV0, _TPL_JOV, _ED_JOV):
        return None
    r = {"jov": {"edad": c.u8(_JOV_EDAD),
                 "tr": [{"t": c.u8(_JOV_T[i]), "a": c.u8(_JOV_A[i]), "m": c.u8(_JOV_M[i])} for i in range(3)]},
         "vet": {"edad": c.u8(_VET_EDAD),
                 "at": [{"u": c.u8(_VET_U[i]), "d": c.u8(_VET_D[i])} for i in range(4)]}}
    hk = c.lee(_HOOK, 9)
    if hk == _HOOK_ORIG:
        r["sec"] = {"activo": False, "libre": _elegir_base(c) is not None}
    elif hk[0] == 0xE9 and hk[5:9] == b"\x90" * 4:
        base = _HOOK + 5 + c.i32(_HOOK + 1)
        try:
            ok = (c.lee(base, len(_CUEVA)) == _CUEVA
                  and base + len(_CUEVA) + 4 + c.i32(base + len(_CUEVA)) == _VUELTA)
        except ErrorExe:
            ok = False
        r["sec"] = {"activo": True, "base": base} if ok else None
    else:
        r["sec"] = None
    return r


def campos(mb: bytes) -> list[dict] | None:
    e = _lee(Exe(mb))
    if e is None:
        return None
    fj, fv = FABRICA["jov"], FABRICA["vet"]
    out = [{"clave": "jov_edad", "tipo": "int", "label": "Jóvenes: crecen los menores de (años)",
            "valor": e["jov"]["edad"], "fabrica": fj["edad"], "min": 18, "max": 29,
            "help": "Cada año, a los jugadores menores de esta edad se les calcula la media de Calidad, "
                    "Velocidad, Resistencia y Agresividad y suben según el tramo en que caiga."}]
    for i in range(3):
        t, f = e["jov"]["tr"][i], fj["tr"][i]
        g = f"Jóvenes · tramo {i + 1}"
        out += [
            {"clave": f"jov_t{i + 1}", "tipo": "int", "grupo": g, "label": f"Tramo {i + 1}: media menor de",
             "valor": t["t"], "fabrica": f["t"], "min": 1, "max": 100,
             "help": "Límite superior de la media de este tramo. Las medias de los tres tramos deben ir de "
                     "menor a mayor; con media igual o mayor que la del tramo 3 no suben."},
            {"clave": f"jov_a{i + 1}", "tipo": "int", "grupo": g, "label": f"Tramo {i + 1}: sube",
             "valor": t["a"], "fabrica": f["a"], "min": 0, "max": 9,
             "help": "Puntos que suben los cuatro atributos principales en este tramo."},
            {"clave": f"jov_m{i + 1}", "tipo": "int", "grupo": g, "label": f"Tramo {i + 1}: partidos mínimos",
             "valor": t["m"], "fabrica": f["m"], "min": 0, "max": 60,
             "help": "Partidos que tiene que haber jugado esta temporada para subir lo de este tramo; con 0 "
                     "no necesita jugar. Si no llega, se le aplica el tramo siguiente (menos subida). Los "
                     "que entrena el entrenador de juveniles no necesitan partidos en el primer tramo."},
        ]
    out.append({"clave": "vet_edad", "tipo": "int", "label": "Veteranos: empiezan a bajar a los (años)",
                "valor": e["vet"]["edad"], "fabrica": fv["edad"], "min": 26, "max": 45,
                "help": "Una vez al año, desde esta edad, cada uno de cuatro atributos baja si vale al menos "
                        "lo indicado. No puede ser menor que la edad límite de los jóvenes."})
    for i, n in enumerate(NOMBRES):
        a, f = e["vet"]["at"][i], fv["at"][i]
        g = f"Veteranos · {n}"
        out += [
            {"clave": f"vet_u{i + 1}", "tipo": "int", "grupo": g, "label": f"{n}: baja si vale al menos",
             "valor": a["u"], "fabrica": f["u"], "min": 1, "max": 99,
             "help": f"Solo baja la {n.lower()} de los veteranos que la tengan en este valor o más."},
            {"clave": f"vet_d{i + 1}", "tipo": "int", "grupo": g, "label": f"{n}: baja",
             "valor": a["d"], "fabrica": f["d"], "min": 0, "max": 9,
             "help": "Puntos que baja cada año (0 = sin desgaste)."},
        ]
    s = e["sec"]
    if s and (s["activo"] or s["libre"]):
        out.append({"clave": "sec", "tipo": "bool", "valor": s["activo"], "fabrica": False,
                    "label": "Los atributos secundarios suben con los principales",
                    "help": "Remate, Regate, Pase, Tiro, Entradas y Portero suben lo mismo que los cuatro "
                            "principales (los que valen menos de 25 no; tope 99). Añade unos 60 bytes de "
                            "código en un hueco libre; desactivarlo los quita."})
    return out


def _ent(x, a: int, b: int, t: str) -> int:
    if isinstance(x, bool) or not isinstance(x, int) or not a <= x <= b:
        raise ErrorExe(f"{t}: valor entre {a} y {b}.")
    return x


def _entero(v):
    """Los valores llegan de JSON: 5.0 vale como 5; 5.5 no (lo rechaza `_ent`)."""
    return int(v) if isinstance(v, float) and v.is_integer() else v


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    e = _lee(c)
    if e is None:
        raise ErrorExe("Progreso de jugadores: no se reconoce el código en este ejecutable.")
    v = {k: _entero(x) for k, x in (valores or {}).items()}
    # El editor original escribe cada bloque entero: lo que no viene se rellena con lo detectado.
    jov = vet = None
    if any(k.startswith("jov_") for k in v):
        jov = {"edad": v.get("jov_edad", e["jov"]["edad"]),
               "tr": [{"t": v.get(f"jov_t{i + 1}", t["t"]), "a": v.get(f"jov_a{i + 1}", t["a"]),
                       "m": v.get(f"jov_m{i + 1}", t["m"])} for i, t in enumerate(e["jov"]["tr"])]}
    if any(k.startswith("vet_") for k in v):
        vet = {"edad": v.get("vet_edad", e["vet"]["edad"]),
               "at": [{"u": v.get(f"vet_u{i + 1}", a["u"]), "d": v.get(f"vet_d{i + 1}", a["d"])}
                      for i, a in enumerate(e["vet"]["at"])]}
    sec = bool(v["sec"]) if "sec" in v and v["sec"] is not None else None

    j_edad = jov["edad"] if jov else e["jov"]["edad"]
    v_edad = vet["edad"] if vet else e["vet"]["edad"]
    if jov:
        _ent(jov["edad"], 18, 29, "Jóvenes, edad límite")
        for i, t in enumerate(jov["tr"]):
            _ent(t["t"], 1, 100, f"Tramo {i + 1}, media")
            _ent(t["a"], 0, 9, f"Tramo {i + 1}, subida")
            _ent(t["m"], 0, 60, f"Tramo {i + 1}, partidos")
        tr = jov["tr"]
        if not (tr[0]["t"] <= tr[1]["t"] <= tr[2]["t"]):
            raise ErrorExe("Jóvenes: las medias de los tramos deben ir de menor a mayor.")
    if vet:
        _ent(vet["edad"], 26, 45, "Veteranos, edad")
        for i, a in enumerate(vet["at"]):
            _ent(a["u"], 1, 99, f"{NOMBRES[i]}, valor desde el que baja")
            _ent(a["d"], 0, 9, f"{NOMBRES[i]}, bajada")
    if j_edad > v_edad:
        raise ErrorExe("La edad límite de los jóvenes no puede ser mayor que la de los veteranos.")

    if jov:
        c.escribe(_JOV_EDAD, [jov["edad"]])
        for i, t in enumerate(jov["tr"]):
            c.escribe(_JOV_T[i], [t["t"]])
            c.escribe(_JOV_A[i], [t["a"]])
            c.escribe(_JOV_M[i], [t["m"]])
    if vet:
        c.escribe(_VET_EDAD, [vet["edad"]])
        for i, a in enumerate(vet["at"]):
            c.escribe(_VET_U[i], [a["u"]])
            c.escribe(_VET_D[i], [a["d"]])

    if sec is not None and not e["sec"]:
        raise ErrorExe("Atributos secundarios: el código de esa zona no es el esperado; no se toca.")
    if sec is True and not e["sec"]["activo"]:
        base = _elegir_base(c)
        if base is None:
            raise ErrorExe("No queda hueco libre en el código para los atributos secundarios.")
        c.escribe(base, _CUEVA + le32(_VUELTA - (base + len(_CUEVA) + 4)))   # trocito + jmp de vuelta
        c.escribe(_HOOK, b"\xE9" + le32(base - (_HOOK + 5)) + b"\x90" * 4)  # jmp al trocito + 4 NOPs
    if sec is False and e["sec"]["activo"]:
        c.escribe(_HOOK, _HOOK_ORIG)
        c.escribe(e["sec"]["base"], bytes(len(_CUEVA) + 4))
    return c.bytes()
