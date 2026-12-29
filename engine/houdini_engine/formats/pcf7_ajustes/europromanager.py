"""EuroPromanager: el Euromanager con las normas del Promanager, ofertas de arranque de las 5 ligas y
arreglos de calendario.

Portado del núcleo del editor HTML de PCF7 v7.6 compartido por la comunidad. El original trabaja por
DESPLAZAMIENTO EN EL FICHERO y solo acepta el MANAGER.EXE de PCF 7 con la extensión (4.939.776 bytes);
aquí igual. Cada grupo es una lista de piezas [desplazamiento, bytes de fábrica, bytes con el cambio]:
  · una pieza está «aplicada» si tiene los bytes nuevos, «sin» si tiene los de fábrica y «distinta» si
    no tiene ninguno de los dos;
  · un grupo con alguna pieza distinta es «incompatible» y no se toca; si no, aplicarlo (o quitarlo)
    pone en cada pieza los bytes nuevos (o los de fábrica). Quitar deja el ejecutable byte a byte como
    estaba.

Qué hace cada grupo en el juego:
  · euro — el arranque y el botón del modo ponen la bandera de Promanager (0x8BDBF0) también en el
    Euromanager: en vez de elegir equipo se reciben ofertas, y las partidas guardadas se siguen cargando.
  · ofertas — tres ganchos en la rutina que reparte las ofertas de arranque saltan a rutinas nuevas
    (0x82AE80, 0x82AEE0, 0x82AF00) que, en las 10 primeras, solo admiten equipos de las cinco
    divisiones más bajas (Third Division, 2ªB, Serie C1, División 2 y Bundesliga 2) y como mucho 2 de
    cada una. Después, la progresión de siempre.
  · semanas — las divisiones inglesas marcaban siempre «Semana 1»: se compara con 0 y no con el
    contador global, no se reutiliza la lista de semanas guardada y una rutina nueva (0x82AE00) avanza
    la lista tantas veces como semanas lleva la competición. Con eso llegan las ofertas de TV y se puede
    consultar el pichichi.
  · fecha — un partido de la jornada 2 de la Bundesliga 2 trae la fecha corrupta y deja parada la
    clasificación y las semanas: en la rutina que juega los partidos, una rutina nueva (0x82AE40)
    cambia una fecha imposible (más de 3000) por la de la jornada antes de seguir.
  · orden — cinco saltos condicionales pasan a incondicionales: los equipos de las ligas extranjeras
    se quedan en el orden de la base de datos en vez de ordenarse alfabéticamente.
  · fichajes — en la tabla de cada una de las cuatro divisiones inglesas, la función que comprueba
    los fichajes. Con la de fábrica (0x5A5DA0) se ficha sin el límite de 3 extracomunitarios; la otra
    (0x558480) lo impone. Así que este grupo viene «aplicado» de fábrica y quitarlo pone el límite.

Todas las rutinas nuevas van en el hueco libre al final de .text (0x82AE00-0x82AF76), lejos de los
arreglos propios de Houdini (0x82A900-0x82A938) y de las cuevas de «comunitarios» (0x82AA00) y
«correcciones» (0x82ACE0).
"""
from __future__ import annotations

from .pe import ErrorExe, Exe

CLAVE = "europromanager"
TITULO = "EuroPromanager"
DESCRIPCION = ("Convierte el Euromanager en un EuroPromanager (ofertas de arranque de 5 ligas y arreglos de "
               "calendario).")

TAM = 4939776

# (id, título, descripción, lo que trae el ejecutable de fábrica)
GRUPOS = [
    ("euro", "Convertir Euromanager en EuroPromanager",
     "El Euromanager arranca con las normas del Promanager: recibes ofertas en lugar de elegir equipo, y las "
     "cargas de partidas siguen funcionando.", False),
    ("ofertas", "Ofertas de arranque de las 5 ligas",
     "10 ofertas al empezar, 2 de cada una de las cinco divisiones más bajas (Third Division, 2ªB, Serie C1, "
     "División 2 y Bundesliga 2). Después se mantiene la progresión original del juego.", False),
    ("semanas", "Arreglo del calendario inglés",
     "Las divisiones inglesas dejan de marcar siempre «Semana 1» (con lo que llegan las ofertas de TV y se "
     "puede consultar el pichichi).", False),
    ("fecha", "Arreglo de la Bundesliga 2",
     "Repara la fecha corrupta de un partido de la jornada 2, que dejaba parada la clasificación y las "
     "semanas.", False),
    ("orden", "Orden de tu base de datos en las ligas extranjeras",
     "Los equipos de Alemania, Italia, Inglaterra y Francia conservan el orden de tu base de datos en lugar "
     "del alfabético.", False),
    ("fichajes", "Fichajes ingleses sin límite de extracomunitarios",
     "En las cuatro divisiones inglesas se puede fichar sin el límite de 3 extracomunitarios. Así viene el "
     "juego de fábrica; desmarcado, se aplica el límite.", True),
]

# (grupo, desplazamiento en el fichero, dirección virtual, pieza, bytes de fábrica, bytes con el cambio)
PARCHES = [
    ("euro", 0x98C5, 0x4098C5, "el arranque activa la bandera Promanager en Euromanager",
     "881df0db8b00",
     "eb0d90909090"),
    ("euro", 0x7347A, 0x47347A, "el botón del modo también (necesario para cargar partidas)",
     "3d374e0000500f94c23d384e00008815f0db8b000f94c28815f7db8b00",
     "502d374e000083f8010f94c20f96c0a2f0db8b008815f7db8b00909090"),
    ("ofertas", 0x9BBC8, 0x49BBC8, "gancho del filtro de competición",
     "3b4424140f82f0010000",
     "e9b3f238009090909090"),
    ("ofertas", 0x9BCEF, 0x49BCEF, "gancho del filtro de equipo",
     "0f8585000000",
     "e9ecf1380090"),
    ("ofertas", 0x9BC9B, 0x49BC9B, "gancho del tope por competición",
     "837c24100a0f83f8000000",
     "e960f23800909090909090"),
    ("ofertas", 0x42AE80, 0x82AE80, "rutina nueva (filtro de competición)",
     "00" * 65,
     "837c24140a722b8b45003d98a98400742b3d00f9840074243d1c148500741d3d6c0c850074163dbc04850074"
     "0fe9100fc7ff3b4424140f82060fc7ffe9110dc7ff"),
    ("ofertas", 0x42AEE0, 0x82AEE0, "rutina nueva (filtro de equipo)",
     "00" * 18,
     "83f80a73083bc80f858d0ec7ffe9030ec7ff"),
    ("ofertas", 0x42AF00, 0x82AF00, "rutina nueva (tope por competición)",
     "00" * 118,
     "8b44241083f80a0f83910ec7ff837c24140a725d53565731ff31f68b5c244039de773b56b9a0588c00e86259"
     "d7ff8b1081fa98a98400742281fa00f98400741a81fa1c148500741281fa6c0c8500740a81fabc0485007402"
     "eb014746ebc189f95f5e5b01c98b44241039c80f832d0ec7ffe9300dc7ff"),
    ("semanas", 0x1129D4, 0x5129D4, "comparar con 0 y no con el contador global",
     "3b1decdb8b00",
     "83fb00909090"),
    ("semanas", 0x1127C3, 0x5127C3, "no reutilizar la lista de semanas guardada",
     "0f8551030000",
     "909090909090"),
    ("semanas", 0x112980, 0x512980, "gancho a la rutina nueva",
     "8b8e100c0000",
     "e97b84310090"),
    ("semanas", 0x42AE00, 0x82AE00, "rutina nueva (cueva en zona libre)",
     "00" * 55,
     "8b86080c000085c07e228d04c5000000002b86080c00005389c38d4c24148d54242052e8680aecff4b75ef5b"
     "8b8e100c0000e94f7bceff"),
    ("fecha", 0x1EA5AF, 0x5EA5AF, "gancho en la rutina que juega los partidos",
     "8d0c82e8e9161000",
     "e98c082400909090"),
    ("fecha", 0x42AE40, 0x82AE40, "rutina nueva (cueva en zona libre)",
     "00" * 29,
     "8d0c820fb7013db80b00007606668b02668901e8480eecffe95af7dbff"),
    ("orden", 0x112028, 0x512028, "ordenación alfabética desactivada (liga 1 de 5)",
     "0f8dde000000",
     "e9df00000090"),
    ("orden", 0x149809, 0x549809, "ordenación alfabética desactivada (liga 2 de 5)",
     "0f8dde000000",
     "e9df00000090"),
    ("orden", 0x16F03F, 0x56F03F, "ordenación alfabética desactivada (liga 3 de 5)",
     "0f8dde000000",
     "e9df00000090"),
    ("orden", 0x1E888F, 0x5E888F, "ordenación alfabética desactivada (liga 4 de 5)",
     "0f8dde000000",
     "e9df00000090"),
    ("orden", 0x1FAB7F, 0x5FAB7F, "ordenación alfabética desactivada (liga 5 de 5)",
     "0f8dde000000",
     "e9df00000090"),
    ("fichajes", 0x449FAC, 0x849FAC, "Premier League",
     "80845500",
     "a05d5a00"),
    ("fichajes", 0x448E6C, 0x848E6C, "First Division",
     "80845500",
     "a05d5a00"),
    ("fichajes", 0x44A454, 0x84A454, "Second Division",
     "80845500",
     "a05d5a00"),
    ("fichajes", 0x44AA14, 0x84AA14, "Third Division",
     "80845500",
     "a05d5a00"),
]


def _estado_pieza(b: bytes, o: int, viejo: str, nuevo: str) -> str:
    def igual(h: str) -> bool:
        x = bytes.fromhex(h)
        return o + len(x) <= len(b) and b[o:o + len(x)] == x
    if igual(nuevo):
        return "aplicado"
    if igual(viejo):
        return "sin"
    return "distinto"


def analizar(mb: bytes) -> dict[str, str]:
    """Estado de cada grupo: 'aplicado' | 'sin' | 'parcial' | 'incompatible'."""
    res = {}
    for g, *_ in GRUPOS:
        es = [_estado_pieza(mb, o, v, n) for gg, o, _va, _p, v, n in PARCHES if gg == g]
        if "distinto" in es:
            res[g] = "incompatible"
        elif all(e == "aplicado" for e in es):
            res[g] = "aplicado"
        elif all(e == "sin" for e in es):
            res[g] = "sin"
        else:
            res[g] = "parcial"
    return res


def _valido(mb: bytes) -> bool:
    Exe(mb)                                   # que sea un ejecutable de Windows (si no, ErrorExe)
    return len(mb) == TAM and mb[:2] == b"MZ"


def campos(mb: bytes) -> list[dict] | None:
    if not _valido(mb):
        return None
    an = analizar(mb)
    out = [{"clave": g, "tipo": "bool", "label": t, "help": d + (" (Ahora está a medias.)" if an[g] == "parcial" else ""),
            "valor": an[g] == "aplicado", "fabrica": fab}
           for g, t, d, fab in GRUPOS if an[g] != "incompatible"]
    return out or None


def aplicar(mb: bytes, valores: dict) -> bytes:
    if not _valido(mb):
        raise ErrorExe(f"EuroPromanager: este archivo no parece el MANAGER.EXE de PCF 7 con la extensión "
                       f"(mide {len(mb)} bytes y se esperaban {TAM}).")
    b = bytearray(mb)
    for g, t, *_ in GRUPOS:
        if g not in valores:
            continue
        if analizar(bytes(b))[g] == "incompatible":
            raise ErrorExe(f"EuroPromanager · {t}: hay posiciones con bytes distintos de los esperados; no se "
                           f"toca nada.")
        quiere = bool(valores[g])
        for gg, o, _va, _p, v, n in PARCHES:
            if gg == g:
                x = bytes.fromhex(n if quiere else v)
                b[o:o + len(x)] = x
    return bytes(b)
