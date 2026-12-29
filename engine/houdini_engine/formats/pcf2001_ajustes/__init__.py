"""Ajustes del manager.exe de PCF 2001: reglas del juego que van escritas en su código.

Portados del editor de PCF 2001 (Java) de Pablinho, continuado por Stojakovic, con permiso de sus autores: cada módulo reproduce su núcleo (mismos offsets,
mismas comprobaciones de patrón, mismos bytes) y su test lo compara con el original byte a byte: las referencias se
sacaron EJECUTANDO las clases originales sobre copias del manager.exe y de gfxwin.dll
(`tests/test_pcf2001_ajustes.py`, `tests/data/pcf2001_ajustes/*.json`).

Solo PCF 2001: el manager.exe de PCF 2000 (5.115.904 bytes) es otro programa, más pequeño que los huecos que usan
estos ajustes, y su gfxwin.dll no tiene el código que corrige `gfxwin`; ningún ajuste lo reconoce y no se toca.

Misma interfaz que `pcf7_ajustes`. Cada módulo expone:
  · `CLAVE`, `TITULO`, `DESCRIPCION`;
  · `campos(mb) -> list[dict] | None`: lo que hay en el ejecutable, o None si no lo reconoce;
  · `aplicar(mb, valores) -> bytes`: escribe SOLO los campos que vienen en `valores`;
  · opcional `DLL`: el ajuste no va sobre el manager.exe sino sobre esa librería, que se pasa en su lugar
    (`info(..., dlls=…)` y `aplicar_dlls`).
"""
from __future__ import annotations

import struct

from ..pcf7_ajustes.pe import ErrorExe, Exe
from . import (anio, comunitarios, comunitarios_liga, dorsales, extracomunitarios, fin_temporada, gfxwin, liga_nueva,
               plazas_europeas, premios_europeos, salarios)

MODULOS = {m.CLAVE: m for m in (anio, comunitarios, comunitarios_liga, extracomunitarios, salarios, gfxwin,
                                 plazas_europeas, premios_europeos, fin_temporada, dorsales,
                                 # el ÚLTIMO: copia funciones del exe, así se lleva lo que hayan cambiado los demás
                                 liga_nueva)}

# Campos que no se ofrecen porque otro ajuste hace lo mismo y mejor (ninguno, de momento).
OCULTOS: set = set()


def _visibles(k: str, vals: dict) -> dict:
    return {c: v for c, v in (vals or {}).items() if (k, c) not in OCULTOS}


def _dll(dlls: dict | None, nombre: str) -> tuple[str, bytes] | None:
    for n, b in (dlls or {}).items():
        if n.lower().rsplit("/", 1)[-1] == nombre.lower():
            return n, b
    return None


def info(mb: bytes, puestos: dict | None = None, dlls: dict | None = None,
         nombres: dict | None = None) -> list[dict]:
    """Los ajustes que reconoce este ejecutable (y sus DLL, si se pasan), con lo fijado en el mod encima de lo
    detectado. `nombres` = {código de país: nombre} para las listas de países (si no, los de refdata)."""
    puestos = puestos or {}
    out = []
    for k, m in MODULOS.items():
        objetivo = mb
        if getattr(m, "DLL", None):
            d = _dll(dlls, m.DLL)
            if d is None:
                continue
            objetivo = d[1]
        try:
            cs = m.campos(objetivo)
        except ErrorExe:
            cs = None
        if not cs:
            continue
        mio = puestos.get(k) or {}
        cs = [c for c in cs if (k, c["clave"]) not in OCULTOS]
        if nombres:
            for c in cs:
                if c.get("tipo") == "paises":
                    c["opciones"] = sorted(
                        ({**o, "texto": nombres.get(o["valor"]) or o["texto"]} for o in c.get("opciones") or []),
                        key=lambda o: (str(o["texto"]).lower(), o["valor"]))
        if mio and getattr(m, "DERIVADO", False):
            # campos que dependen unos de otros (un preajuste que cambia varias fechas): lo que se enseña es lo que
            # quedaría escrito, no solo lo que se ha tocado
            try:
                ahora = {c["clave"]: c["valor"] for c in m.campos(m.aplicar(objetivo, mio)) or []}
            except (ErrorExe, ValueError):
                ahora = {}
            out.append({"clave": k, "titulo": m.TITULO, "descripcion": m.DESCRIPCION,
                        "campos": [{**c, "detectado": c["valor"], "valor": ahora.get(c["clave"], c["valor"]),
                                    "custom": ahora.get(c["clave"], c["valor"]) != c["valor"]} for c in cs]})
            continue
        out.append({"clave": k, "titulo": m.TITULO, "descripcion": m.DESCRIPCION,
                    "campos": [{**c, "detectado": c["valor"],
                                "valor": mio.get(c["clave"], c["valor"]),
                                "custom": c["clave"] in mio} for c in cs]})
    return out


def aplicar(mb: bytes, puestos: dict) -> bytes:
    """Aplica al manager.exe los ajustes del mod. Un ajuste que no reconoce el ejecutable se salta."""
    original = mb
    for k, m in MODULOS.items():
        if getattr(m, "DLL", None):
            continue
        vals = _visibles(k, (puestos or {}).get(k))
        if vals:
            try:
                mb = m.aplicar(mb, vals)
            except ErrorExe:
                continue
    return cubre_cuevas(original, mb)


def aplicar_dlls(dlls: dict, puestos: dict) -> dict:
    """Las DLL que cambian los ajustes del mod (mismo nombre que en `dlls`); las que no cambian no salen."""
    out = {}
    for k, m in MODULOS.items():
        nombre = getattr(m, "DLL", None)
        vals = _visibles(k, (puestos or {}).get(k))
        d = _dll(dlls, nombre) if nombre else None
        if not vals or d is None:
            continue
        try:
            nuevo = m.aplicar(out.get(d[0], d[1]), vals)
        except ErrorExe:
            continue
        if nuevo != d[1]:
            out[d[0]] = cubre_cuevas(d[1], nuevo)
    return out


def ficheros(mb: bytes, puestos: dict) -> dict[str, bytes]:
    """Ficheros que acompañan al ejecutable (ninguno en 2001: todo va dentro del programa)."""
    out: dict[str, bytes] = {}
    for k, m in MODULOS.items():
        vals = _visibles(k, (puestos or {}).get(k))
        if vals and hasattr(m, "ficheros"):
            out.update(m.ficheros(mb, vals))
    return out


def cubre_cuevas(antes: bytes, despues: bytes) -> bytes:
    """Si algún ajuste ha puesto código o textos pasado el VirtualSize de una sección (en el relleno de su última
    página, que Windows carga igual porque mapea por páginas), se amplía ese VirtualSize para cubrirlo, sin pasar
    del tamaño en disco. Lo mismo que `pcf7_ajustes._cubre_cuevas`, para cualquier sección (aquí hay huecos al
    final de .text y de .rdata): así no dependemos de cómo cargue cada sistema ese relleno."""
    try:
        e = Exe(despues)
    except ErrorExe:
        return despues
    p = struct.unpack_from("<I", despues, 0x3C)[0]
    so = struct.unpack_from("<H", despues, p + 0x14)[0]
    b = None
    for i, s in enumerate(e.secciones):
        ini, fin = s["raw"] + s["vs"], min(s["raw"] + s["rs"], len(antes), len(despues))
        ultimo = max((j for j in range(ini, fin) if antes[j] != despues[j]), default=None)
        if ultimo is None:
            continue
        if b is None:
            b = bytearray(despues)
        struct.pack_into("<I", b, p + 24 + so + i * 40 + 8, max(s["vs"], ultimo - s["raw"] + 1))
    return bytes(b) if b is not None else despues
