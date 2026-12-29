"""Correcciones: arreglos de fallos clásicos del juego escritos en el MANAGER.EXE.

Portadas del núcleo del editor HTML de PCF7 v7.6 compartido por la comunidad, solo dos de ellas:
«sorteo» (bloqueo del sorteo de selecciones) y «nocd» (jugar sin CD). Cada corrección es una
RECETA: lista de rangos [dirección, bytes de fábrica, bytes con la corrección]. Está «incluida» si
todos sus rangos tienen los bytes nuevos y «no incluida» si todos tienen los de fábrica; cualquier
otra mezcla no se toca (así, además, se garantiza que el hueco de la cueva está libre). Quitarla
deja todos los rangos como de fábrica, byte a byte.

(El editor original trae otras dos, «juveniles» —cambia el formato de las partidas guardadas— e
«instalaciones»; aquí no se portan a propósito.)
"""
from __future__ import annotations

from .pe import ErrorExe, Exe

CLAVE = "correcciones"
TITULO = "Correcciones"
DESCRIPCION = "Arreglos de fallos clásicos del juego: bloqueo del sorteo de selecciones y jugar sin CD."

# Bloqueo del sorteo. La rutina de sorteo de selecciones (0x59C480) saca un rival al azar y lo descarta
# si coincide con el anterior o el siguiente ya sorteados (0x59C555 / 0x59C566: `mov word [esi],0`), y
# repite mientras el hueco quede a 0. Si la tabla de 58 selecciones tiene un equipo repetido
# (Inglaterra figura dos veces) el último hueco no se llena nunca: bucle infinito y juego colgado.
# La corrección desvía esos tres puntos a una cueva en el hueco del final de .text (0x82ACE0, 104
# bytes) que cuenta los rechazos seguidos en 0x8BF6C0 y, pasados 5.000, deja repetir un rival ya
# sorteado (nunca el mismo equipo contra sí mismo); el contador vuelve a 0 en cada hueco nuevo.
_SORTEO = [
    (0x59C53F, "3b4c241c7fa1", "e9eae7280090"),
    (0x59C555, "66c70600", "e986e728"),
    (0x59C566, "66c70600", "e99ce728"),
    (0x82ACE0, "00" * 104,
     "3b4c241c7417ff05c0f68b00813dc0f68b00881300007605e95d18d7ff66c7060000e95318d7ff3b4c241c7417ff05c0f68b"
     "00813dc0f68b00881300007605e94718d7ff66c7060000e93d18d7ff3b4c241c7f05e90c18d7ffc705c0f68b0000000000e9"
     "9e17d7ff"),
]

# Jugar sin CD. La rutina que comprueba el CD (0x409E40) mira la unidad, abre el disco y lee su
# etiqueta («PCF7 00»); si algo falla salta (0x409E5C, 0x409E9E, 0x409F17, 0x409F23) al aviso de que
# falta el CD (0x409FE2). La corrección cambia el destino de esos cuatro saltos 10 bytes antes, al
# final normal de la rutina (0x409FD8: restaura la pila y vuelve), así que sin el disco el juego sigue.
_NOCD = [(0x409E5E, "80", "76"), (0x409EA0, "3e", "34"), (0x409F19, "c5", "bb"), (0x409F25, "b9", "af")]

RECETAS = {"sorteo": _SORTEO, "nocd": _NOCD}
CLAVES = ["sorteo", "nocd"]

INFO = {
    "sorteo": ("Bloqueo del sorteo (calendario)",
               "El juego puede quedarse colgado para siempre al hacer el sorteo de selecciones. La rutina de "
               "sorteo (0x59C480) no consigue llenar el último hueco cuando la tabla de 58 selecciones tiene un "
               "equipo repetido (Inglaterra figura dos veces) y entra en un bucle infinito. La corrección cuenta "
               "los rechazos seguidos y, pasados 5.000, tolera repetir un rival ya sorteado (nunca consigo "
               "mismo). Con la corrección el sorteo termina y los sorteos normales salen idénticos."),
    "nocd": ("Jugar sin CD (No-CD)",
             "Elimina las comprobaciones de lectura del CD-ROM al arrancar y durante las partidas para poder jugar "
             "directamente desde el disco duro sin tener el disco insertado."),
}


def _estado(c: Exe, k: str) -> tuple[str, list[int]]:
    """'no' (de fábrica) | 'si' (incluida) | 'mixto' (cambios propios o ajenos) | 'desconocido'."""
    orig = nuevo = 0
    mal = []
    for a, ho, hn in RECETAS[k]:
        n = len(ho) // 2
        try:
            b = c.lee(a, n)
        except ErrorExe:
            return "desconocido", [a]
        if b == bytes.fromhex(ho):
            orig += 1
        elif b == bytes.fromhex(hn):
            nuevo += 1
        else:
            mal.append(a)
    t = len(RECETAS[k])
    if orig == t:
        return "no", mal
    if nuevo == t:
        return "si", mal
    return ("desconocido" if orig == 0 and nuevo == 0 else "mixto"), mal


def campos(mb: bytes) -> list[dict] | None:
    c = Exe(mb)
    out = []
    for k in CLAVES:
        e, _ = _estado(c, k)
        if e in ("mixto", "desconocido"):
            continue
        titulo, texto = INFO[k]
        out.append({"clave": k, "tipo": "bool", "label": titulo, "valor": e == "si", "fabrica": False, "help": texto})
    return out or None


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    est = {k: _estado(c, k) for k in CLAVES}
    for k in CLAVES:
        if k not in valores:
            continue
        quiere = bool(valores[k])
        e, mal = est[k]
        if e == "desconocido":
            raise ErrorExe(f"{INFO[k][0]}: no se reconoce el código de este ejecutable.")
        if e == "mixto":
            raise ErrorExe(f"{INFO[k][0]}: ya hay cambios propios o ajenos en esas direcciones ("
                           + ", ".join(f"0x{a:X}" for a in mal) + "); no se toca nada.")
        if (e == "si") == quiere:
            continue
        for a, ho, hn in RECETAS[k]:
            c.escribe(a, bytes.fromhex(hn if quiere else ho))
    return c.bytes()
