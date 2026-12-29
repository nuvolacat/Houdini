"""Lectura y escritura del MANAGER.EXE de PCF7 por DIRECCIÓN VIRTUAL, con comprobación de patrón.

Base común de los ajustes de `pcf7_ajustes`. Cada ajuste localiza su número por la dirección del
código y, ANTES de tocar nada, comprueba que los bytes de alrededor son los esperados (`tiene`):
si el ejecutable no es el que se conoce, el ajuste no se ofrece y no se escribe nada.
"""
from __future__ import annotations

import struct


class ErrorExe(ValueError):
    pass


class Exe:
    """Un MANAGER.EXE en memoria, direccionado por VA (dirección virtual)."""

    def __init__(self, datos: bytes):
        if not datos or len(datos) < 0x400:
            raise ErrorExe("El archivo no es un ejecutable de Windows.")
        self.d = bytearray(datos)
        p = struct.unpack_from("<I", self.d, 0x3C)[0]
        if self.d[:2] != b"MZ" or p + 0x100 > len(self.d) or self.d[p:p + 4] != b"PE\0\0":
            raise ErrorExe("El archivo no es un ejecutable de Windows.")
        ns = struct.unpack_from("<H", self.d, p + 6)[0]
        so = struct.unpack_from("<H", self.d, p + 0x14)[0]
        self.base = struct.unpack_from("<I", self.d, p + 0x34)[0]
        self.secciones = []
        for i in range(ns):
            o = p + 24 + so + i * 40
            vs, va, rs, raw = struct.unpack_from("<IIII", self.d, o + 8)
            self.secciones.append({"va": self.base + va, "raw": raw, "rs": rs, "vs": vs,
                                   "nombre": bytes(self.d[o:o + 8]).rstrip(b"\0").decode("latin-1")})
        self.cambios: list[tuple[int, bytes, bytes]] = []

    def off(self, va: int) -> int:
        for s in self.secciones:
            if s["va"] <= va < s["va"] + s["rs"]:
                return s["raw"] + va - s["va"]
        raise ErrorExe(f"Dirección fuera del archivo: 0x{va:x}")

    def u8(self, va: int) -> int:
        return self.d[self.off(va)]

    def u16(self, va: int) -> int:
        return struct.unpack_from("<H", self.d, self.off(va))[0]

    def i32(self, va: int) -> int:
        return struct.unpack_from("<i", self.d, self.off(va))[0]

    def u32(self, va: int) -> int:
        return struct.unpack_from("<I", self.d, self.off(va))[0]

    def lee(self, va: int, n: int) -> bytes:
        o = self.off(va)
        return bytes(self.d[o:o + n])

    def tiene(self, va: int, patron) -> bool:
        """¿Hay en `va` estos bytes? `None` en el patrón = cualquiera."""
        try:
            return all(b is None or self.d[self.off(va + i)] == b for i, b in enumerate(patron))
        except ErrorExe:
            return False

    def llama_a(self, va: int, destino: int) -> bool:
        """¿Hay en `va` un `call destino` (E8 rel32)?"""
        return self.tiene(va, [0xE8]) and va + 5 + self.i32(va + 1) == destino

    def escribe(self, va: int, nuevos) -> None:
        nuevos = bytes(nuevos)
        o = self.off(va)
        viejos = bytes(self.d[o:o + len(nuevos)])
        if viejos == nuevos:
            return
        self.d[o:o + len(nuevos)] = nuevos
        self.cambios.append((o, viejos, nuevos))

    def bytes(self) -> bytes:
        return bytes(self.d)


def le32(n: int) -> bytes:
    return struct.pack("<i", n) if n < 0 else struct.pack("<I", n & 0xFFFFFFFF)


def rel32(desde: int, hacia: int) -> bytes:
    """Desplazamiento de un call/jmp de 5 bytes en `desde` hacia `hacia`."""
    return struct.pack("<i", hacia - (desde + 5))
