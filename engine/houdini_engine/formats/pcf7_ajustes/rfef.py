"""2.ª B con 2 grupos, «1.ª RFEF» (parche de estructura, `formats/pcf7_estructura`).

Como la Serie A con 20: va como ajuste para verse en la misma pantalla, pero se pone ANTES de escribir las
divisiones, y la reserva de equipos se rehace al descargar con los
clubes españoles sin competición del mod.
"""
from __future__ import annotations

from .. import pcf7_estructura as E
from .pe import ErrorExe

CLAVE = "rfef"
TITULO = "1ª RFEF: la 2ª B con 2 grupos"
DESCRIPCION = ("La 2ª B pasa a llamarse 1ª RFEF y a tener dos grupos de 20 en vez de cuatro. Ascienden directos "
               "los dos primeros de cada grupo (no hay liguilla). Los equipos de los grupos III y IV se quedan sin "
               "competición, pero pueden jugar la Copa del Rey y sustituir a un filial que baje. Las partidas "
               "guardadas dejan de servir.")


def campos(mb: bytes) -> list[dict]:
    estado = E.rfef_estado(mb)
    if estado == "incompatible":
        raise ErrorExe("Este MANAGER.EXE no admite la 2ª B con 2 grupos.")
    return [{"clave": "activa", "tipo": "bool", "label": "2ª B con 2 grupos (1ª RFEF)",
             "help": "Los grupos I y II siguen con sus equipos; revisa en Competiciones quién queda en cada uno.",
             "valor": estado == "modificado", "fabrica": False}]


def aplicar(mb: bytes, valores: dict) -> bytes:
    if not valores.get("activa") or E.rfef_estado(mb) == "modificado":
        return mb
    return E.rfef_escribe(mb, valores.get("reserva"))
