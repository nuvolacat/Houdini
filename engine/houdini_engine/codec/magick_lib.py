"""ImageMagick como LIBRERÍA (MagickWand por ctypes), para el Escudero/Fotero 1:1 de `mou.py` sin el ejecutable.

La librería exporta la misma orden de línea de comandos que el ejecutable `magick` (`MagickImageCommand`, la que
ejecuta su `main` a través de `MagickCommandGenesis`): con los mismos argumentos sale el mismo fichero, byte a byte.
Se llama directamente y no por `MagickCommandGenesis` porque esta hace `setlocale(LC_ALL, "")` en cada llamada,
que no es seguro con varios hilos dentro de la app; lo demás que hace (con una sola pasada) es lo mismo. Houdini Desktop la lleva
dentro (ImageMagick 7.1.1-47 Q16 sin HDRI, la que reproduce las referencias del Escudero).

Dónde se busca, por orden (la primera carpeta que tenga MagickWand + MagickCore):
  1. `HOUDINI_MAGICK_LIB`: la carpeta de la librería (o un fichero de ella).
  2. `imagemagick/` junto al ejecutable de la app empaquetada (Nuitka: `sys.executable`).
Si no hay o no carga, `disponible()` es False y `mou.py` sigue como siempre (ejecutable `magick` o Pillow).

Seguridad: a la librería solo le llegan el PNG que normaliza Pillow y las paletas propias. Al arrancar se le pone
una política propia: solo los coders PNG y BMP, ningún delegado (programas externos), nada de leer listas de
ficheros (`@fichero`) y un solo hilo por conversión (el paralelismo lo pone `mou._TURNOS`). La de mac/Linux está
compilada «zero configuration» (no lee policy.xml ni otros .xml del sistema) y sin módulos cargables; la de
Windows es la oficial: sus módulos PNG/BMP van en la misma carpeta y se buscan ahí primero.
"""
from __future__ import annotations

import ctypes
import logging
import os
import platform
import sys
import threading
from pathlib import Path

log = logging.getLogger(__name__)

VERSION = "7.1.1-47"
POLITICA = b"""<policymap>
  <policy domain="delegate" rights="none" pattern="*"/>
  <policy domain="coder" rights="none" pattern="*"/>
  <policy domain="coder" rights="read|write" pattern="{PNG,BMP,BMP3}"/>
  <policy domain="module" rights="none" pattern="*"/>
  <policy domain="module" rights="read|write" pattern="{PNG,BMP}"/>
  <policy domain="path" rights="none" pattern="@*"/>
  <policy domain="resource" name="thread" value="1"/>
</policymap>"""
_ERROR = 400          # ErrorException: por encima, el ejecutable también falla (MagickCommandGenesis)


def plataforma() -> str:
    m = platform.machine().lower()
    arch = {"amd64": "x86_64", "x64": "x86_64", "aarch64": "arm64"}.get(m, m)
    if sys.platform == "darwin":
        return f"mac-{arch}"
    if sys.platform == "win32":
        return "windows-x64" if arch == "x86_64" else f"windows-{arch}"
    return f"linux-{arch}"


def _ficheros(carpeta: Path) -> tuple[Path, Path] | None:
    if sys.platform == "win32":
        core, wand = carpeta / "CORE_RL_MagickCore_.dll", carpeta / "CORE_RL_MagickWand_.dll"
        return (core, wand) if core.is_file() and wand.is_file() else None
    ext = ".dylib" if sys.platform == "darwin" else ".so"
    core = sorted(p for p in carpeta.glob("libMagickCore-7*") if ext in p.name)
    wand = sorted(p for p in carpeta.glob("libMagickWand-7*") if ext in p.name)
    return (core[0], wand[0]) if core and wand else None


def candidatas() -> list[Path]:
    """Carpetas donde puede estar la librería, por orden de preferencia."""
    out = []
    env = os.environ.get("HOUDINI_MAGICK_LIB")
    if env:
        p = Path(env)
        out.append(p if p.is_dir() else p.parent)
    out.append(Path(sys.executable).resolve().parent / "imagemagick")
    repo = Path(__file__).resolve().parents[3]
    out.append(repo / "desktop" / "vendor" / "imagemagick" / plataforma())
    return out


class _Excepcion(ctypes.Structure):          # struct _ExceptionInfo (MagickCore/exception.h), solo el principio
    _fields_ = [("severity", ctypes.c_int), ("error_number", ctypes.c_int),
                ("reason", ctypes.c_char_p), ("description", ctypes.c_char_p)]


class _Lib:
    def __init__(self, carpeta: Path):
        core_p, wand_p = _ficheros(carpeta)
        # Windows (la oficial, con módulos y .xml): sus módulos PNG/BMP, colors.xml… se buscan primero en su carpeta.
        # Las de mac/Linux no leen nada de fuera (sin módulos, «zero configuration»).
        antes = {k: os.environ.get(k) for k in ("MAGICK_CODER_MODULE_PATH", "MAGICK_CONFIGURE_PATH")}
        os.environ["MAGICK_CODER_MODULE_PATH"] = str(carpeta)
        os.environ["MAGICK_CONFIGURE_PATH"] = str(carpeta)
        try:
            if sys.platform == "win32":
                self._dlldir = os.add_dll_directory(str(carpeta))
            # cada una encuentra a la otra por su ruta relativa (@loader_path, $ORIGIN o su carpeta en Windows)
            self.core = ctypes.CDLL(str(core_p))
            self.wand = ctypes.CDLL(str(wand_p))
            self._arranca()
        except Exception:
            for k, v in antes.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            raise
        self.carpeta = carpeta

    def _arranca(self) -> None:
        c, w = self.core, self.wand
        c.AcquireExceptionInfo.restype = ctypes.c_void_p
        c.DestroyExceptionInfo.argtypes = [ctypes.c_void_p]
        c.DestroyExceptionInfo.restype = ctypes.c_void_p
        c.AcquireImageInfo.restype = ctypes.c_void_p
        c.DestroyImageInfo.argtypes = [ctypes.c_void_p]
        c.DestroyImageInfo.restype = ctypes.c_void_p
        c.SetMagickSecurityPolicy.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
        c.SetMagickSecurityPolicy.restype = ctypes.c_int
        c.GetMagickVersion.argtypes = [ctypes.c_void_p]
        c.GetMagickVersion.restype = ctypes.c_char_p
        w.MagickWandGenesis.restype = None
        # MagickBooleanType MagickImageCommand(ImageInfo *, int argc, char **argv, char **metadata, ExceptionInfo *)
        w.MagickImageCommand.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_char_p),
                                         ctypes.c_void_p, ctypes.c_void_p]
        w.MagickImageCommand.restype = ctypes.c_int
        w.MagickWandGenesis()          # sin manejadores de señales (MagickCoreGenesis(NULL, MagickFalse))
        self.version = c.GetMagickVersion(None).decode("ascii", "replace")
        if VERSION not in self.version:
            raise OSError(f"ImageMagick {self.version!r}, no {VERSION}")
        exc = c.AcquireExceptionInfo()
        try:
            if not c.SetMagickSecurityPolicy(POLITICA, exc):
                raise OSError("no acepta la política de seguridad")
        finally:
            c.DestroyExceptionInfo(exc)

    def orden(self, args: list[str]) -> None:
        """Como `magick args…` (la orden de su `main`, `MagickImageCommand`). Lanza RuntimeError si falla."""
        argv = [b"magick"] + [a.encode("utf-8") for a in args]     # ImageMagick toma UTF-8 en todos los sistemas
        arr = (ctypes.c_char_p * (len(argv) + 1))(*argv, None)
        c = self.core
        info, exc = c.AcquireImageInfo(), c.AcquireExceptionInfo()
        try:
            ok = self.wand.MagickImageCommand(info, len(argv), arr, None, exc)
            e = _Excepcion.from_address(exc)
            if not ok or e.severity > _ERROR:
                motivo = " ".join(filter(None, (x.decode("utf-8", "replace") if x else None
                                                 for x in (e.reason, e.description))))
                raise RuntimeError(f"ImageMagick ({e.severity}): {motivo or 'falló'}")
        finally:
            c.DestroyImageInfo(info)
            c.DestroyExceptionInfo(exc)


_lib: _Lib | None = None
_probada = False
_cerrojo = threading.Lock()


def carga() -> _Lib | None:
    """La librería cargada (una vez por proceso) o None si no la hay o no carga: nunca lanza."""
    global _lib, _probada
    if _probada:
        return _lib
    with _cerrojo:
        if not _probada:
            for carpeta in candidatas():
                try:
                    if carpeta.is_dir() and _ficheros(carpeta):
                        _lib = _Lib(carpeta)
                        log.info("ImageMagick como librería: %s (%s)", _lib.version, carpeta)
                        break
                except Exception as e:          # noqa: BLE001 — sin librería se sigue con magick o Pillow
                    log.warning("ImageMagick en %s no carga: %s", carpeta, e)
            _probada = True
    return _lib
