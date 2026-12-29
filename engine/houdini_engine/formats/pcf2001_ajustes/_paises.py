"""Nombres de país para las listas de los ajustes (código FDI → nombre, de `refdata/countries.json`).

La sesión puede pasar los nombres que lleva el propio juego (`nombres`), que mandan sobre estos."""
from __future__ import annotations

from functools import lru_cache


@lru_cache(maxsize=1)
def _base() -> dict[int, str]:
    try:
        from ... import refdata
        return {int(c["pointer"]): c["name"] for c in refdata.countries()}
    except Exception:  # noqa: BLE001
        return {}


def opciones_paises(extra: set[int] | None = None, nombres: dict | None = None) -> list[dict]:
    """[{valor, texto}] ordenados por nombre, con los códigos de `extra` aunque no tengan nombre."""
    n = {**_base(), **{int(k): v for k, v in (nombres or {}).items() if v}}
    codigos = set(n) | set(extra or ())
    return sorted(({"valor": c, "texto": n.get(c) or f"(país {c})"} for c in codigos),
                  key=lambda o: (o["texto"].lower(), o["valor"]))
