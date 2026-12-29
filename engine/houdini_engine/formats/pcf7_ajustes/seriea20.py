"""Serie A con 20 equipos (parche de estructura, `formats/pcf7_estructura`).

Va como ajuste para que se vea y se active en la misma pantalla que los demás, pero no se aplica aquí: cambia
cuántas plazas tiene la Serie A, así que se pone ANTES de escribir las divisiones,
con los 20 equipos de la Serie A del mod. Aquí solo se aplica si llega un ejecutable sin él
y con la lista (`ids`), que es lo que usan las pruebas.
"""
from __future__ import annotations

from .. import pcf7_estructura as E
from .pe import ErrorExe

CLAVE = "seriea20"
TITULO = "Serie A con 20 equipos"
DESCRIPCION = ("El juego trae la Serie A con 18 equipos. Con esto juega con 20: calendario de 38 jornadas, "
               "clasificación con 20 filas y descienden los cuatro últimos. Al activarlo eliges los dos equipos "
               "que entran; desde entonces la Serie A tiene 20 plazas en Competiciones y en «Actualizar». Las "
               "partidas guardadas con otra Serie A dejan de servir.")


def campos(mb: bytes) -> list[dict]:
    estado = E.serie_a_estado(mb)
    if estado == "incompatible":
        raise ErrorExe("Este MANAGER.EXE no admite la Serie A con 20 equipos.")
    return [{"clave": "activa", "tipo": "bool", "label": "Serie A con 20 equipos",
             "help": "Hacen falta dos equipos que no jueguen ninguna liga; pasan a ser italianos.",
             "valor": estado == "modificado", "fabrica": False}]


def aplicar(mb: bytes, valores: dict) -> bytes:
    if not valores.get("activa") or E.serie_a_estado(mb) == "modificado":
        return mb
    ids = valores.get("ids")
    if not ids:
        raise ValueError("Elige antes los dos equipos que entran en la Serie A.")
    return E.serie_a_escribe(mb, list(ids), valores.get("anio"))
