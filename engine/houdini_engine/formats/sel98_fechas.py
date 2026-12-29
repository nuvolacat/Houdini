"""Fechas del torneo de PCF Selección Española Mundial '98 (y la Era Camacho, con el mismo MANAGSEL.EXE) dentro de su
MANAGSEL.EXE, para «Jugar el Mundial en 2026».

Como en Europa 2000 (`sel2000_fechas`), el calendario no está en ningún fichero de datos: va escrito en el código. Aquí
están TODOS los años que el exe usa como fecha, con su posición en el fichero (leídos en el
código del juego):
- fechas {u16 año, u8 día, u8 mes} escritas con inmediato (`mov word [..], 1998`);
- años cargados en un registro que se escriben después como u16 de una fecha (los partidos de la fase final, las
  fechas de la clasificación para la Eurocopa 2000 de la Era Camacho);
- el año de referencia de la edad (`mov eax, 1997 ; sub eax, ecx`);
- dos LÍMITES con el año 2000: el año de nacimiento válido al leer la base (fuera de 1900-2000 el juego se inventa la
  edad) y el año de dos cifras en pantalla. Con los nacimientos 28 años después (hasta 2008) tienen que ir a 2028.
1996 (0x7cc) NO es un año en este exe: es el tamaño de una estructura (bucles y constructores de vectores), y los
2000-2005 que quedan son milisegundos, identificadores y el reloj.

Se mueven SIEMPRE 28 años (el calendario se repite: mismos días de la semana y bisiestos). Probado jugando:
«13 / 6 / 2026», calendario de junio y julio de 2026 con los mismos días de la semana y el partido jugado.

Solo vale para el MANAGSEL.EXE del CD (se comprueba cada valor antes de tocarlo)."""
from __future__ import annotations

SALTO = 28
ANYO = 1998                      # el del torneo; con el salto, 2026
EXE = "managsel.exe"
MD5_CD = "53e5a4e5948f9b901e59f4c7c61b7bd3"

# (tamaño del inmediato, año original): posiciones en el fichero
SITIOS: dict[tuple[int, int], tuple[int, ...]] = {
    (2, 1997): (0x6821, 0x690b, 0x6a719,),
    (2, 1998): (0x43805, 0x43835,),
    (2, 1999): (0x40125, 0x40155,),
    (2, 2000): (0x2be5a, 0x5db26,),
    (4, 1997): (0x2d2d1,),
    (4, 1998): (0x3dad6, 0x42e19, 0x436a3, 0x43751, 0x437b3,),
    (4, 1999): (0x3db94,),
}


def total() -> int:
    return sum(len(v) for v in SITIOS.values())


def es_el_del_cd(exe: bytes) -> bool:
    """¿Están todos los años donde se esperan? (el exe del CD, o uno con solo otros cambios, como los rótulos)."""
    return all(exe[o:o + tam] == anyo.to_bytes(tam, "little")
               for (tam, anyo), offs in SITIOS.items() for o in offs)


def mueve(exe: bytes, salto: int = SALTO) -> bytes:
    """El exe con todas las fechas `salto` años después. ValueError si el exe no es el del CD."""
    if not es_el_del_cd(exe):
        raise ValueError("este MANAGSEL.EXE no es el del CD de Mundial '98: no se pueden mover sus fechas")
    b = bytearray(exe)
    for (tam, anyo), offs in SITIOS.items():
        nuevo = (anyo + salto).to_bytes(tam, "little")
        for o in offs:
            b[o:o + tam] = nuevo
    return bytes(b)
