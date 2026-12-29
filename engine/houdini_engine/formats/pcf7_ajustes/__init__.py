"""Ajustes del MANAGER.EXE de PCF 7 (con la extensión): reglas del juego que van escritas en su código.

Portados del editor HTML de PCF7 v7.6 que compartió la comunidad, con permiso de su autor: cada módulo reproduce su núcleo
(mismas direcciones, mismas comprobaciones de patrón, mismos bytes) y su test lo compara con el
original byte a byte (`tests/test_pcf7_ajustes.py`).

Cada módulo expone:
  · `CLAVE`, `TITULO`, `DESCRIPCION`;
  · `campos(mb) -> list[dict] | None`: lo que hay en el ejecutable, o None si no lo reconoce.
    Campo = {clave, tipo ('int'|'bool'|'opcion'|'paises'), label, help, valor, fabrica, min, max,
    opciones:[{valor, texto}]};
  · `aplicar(mb, valores) -> bytes`: escribe SOLO los campos que vienen en `valores`;
  · opcional `ficheros(mb, valores) -> dict[str, bytes]`: ficheros que acompañan al ejecutable.
"""
from __future__ import annotations

import pkgutil
from importlib import import_module

from .pe import ErrorExe

# Orden en pantalla; un módulo nuevo que no esté en la lista sale al final, por orden alfabético.
_ORDEN = ["anio", "comunitarios", "extracomunitarios", "plantilla", "cambios", "economia", "gradas", "personal",
          "mercado", "progreso", "retirada", "calendario", "seriea20", "rfef", "europromanager", "correcciones"]
_HAY = {m.name for m in pkgutil.iter_modules(__path__) if m.name != "pe" and not m.name.startswith("_")}
MODULOS = {k: import_module(f"{__name__}.{k}")
           for k in [k for k in _ORDEN if k in _HAY] + sorted(_HAY - set(_ORDEN))}

# Campos que NO se ofrecen porque otro ajuste hace lo mismo y mejor; si un mod los trae, se ignoran.
#   · europromanager.fichajes: quita el tope de extracomunitarios en las mismas competiciones que regula
#     «extracomunitarios» (por competición, plantilla y alineados). Los dos a la vez se pisaban.
OCULTOS = {("europromanager", "fichajes")}


def _visibles(k: str, vals: dict) -> dict:
    return {c: v for c, v in (vals or {}).items() if (k, c) not in OCULTOS}


def info(mb: bytes, puestos: dict | None = None) -> list[dict]:
    """Los ajustes que reconoce este ejecutable, con lo fijado en el mod encima de lo detectado."""
    puestos = puestos or {}
    out = []
    for k, m in MODULOS.items():
        try:
            cs = m.campos(mb)
        except ErrorExe:
            cs = None
        if not cs:
            continue
        mio = puestos.get(k) or {}
        cs = [c for c in cs if (k, c["clave"]) not in OCULTOS]
        out.append({"clave": k, "titulo": m.TITULO, "descripcion": m.DESCRIPCION,
                    "campos": [{**c, "detectado": c["valor"],
                                "valor": mio.get(c["clave"], c["valor"]),
                                "custom": c["clave"] in mio} for c in cs]})
    return out


def aplicar(mb: bytes, puestos: dict) -> bytes:
    """Aplica los ajustes del mod. Un ajuste que no reconoce el ejecutable se salta."""
    original = mb
    for k, m in MODULOS.items():
        vals = _visibles(k, (puestos or {}).get(k))
        if vals:
            try:
                mb = m.aplicar(mb, vals)
            except ErrorExe:
                continue
    return _cubre_cuevas(original, mb)


def _cubre_cuevas(antes: bytes, despues: bytes) -> bytes:
    """Si algún ajuste ha puesto código pasado el VirtualSize de .text (en el relleno de la última
    página, que Windows carga igual porque mapea por páginas), se amplía el VirtualSize para
    cubrirlo, sin pasar del tamaño en disco. Es lo mismo que hacen los arreglos propios de
    Houdini (`pcf7_manager.arregla_fallos`): así no dependemos de cómo cargue cada sistema ese
    relleno (Wine, versiones de Windows)."""
    import struct
    from .pe import Exe
    try:
        e = Exe(despues)
    except ErrorExe:
        return despues
    t = e.secciones[0]
    ini, fin = t["raw"] + t["vs"], t["raw"] + t["rs"]
    ultimo = max((i for i in range(ini, min(fin, len(antes))) if antes[i] != despues[i]), default=None)
    if ultimo is None:
        return despues
    p = struct.unpack_from("<I", despues, 0x3C)[0]
    so = struct.unpack_from("<H", despues, p + 0x14)[0]
    campo_vs = p + 24 + so + 8                       # VirtualSize de la 1.ª sección
    b = bytearray(despues)
    struct.pack_into("<I", b, campo_vs, max(t["vs"], ultimo - t["raw"] + 1))
    return bytes(b)


def ficheros(mb: bytes, puestos: dict) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for k, m in MODULOS.items():
        vals = _visibles(k, (puestos or {}).get(k))
        if vals and hasattr(m, "ficheros"):
            out.update(m.ficheros(mb, vals))
    return out
