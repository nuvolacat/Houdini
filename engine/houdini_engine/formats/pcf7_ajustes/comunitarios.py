"""Comunitarios: qué nacionalidades cuentan como comunitarias, leídas de `comunitarios.txt`.

De fábrica la lista de países comunitarios va escrita en el código: la función que prepara la tabla
de comunitarios (empieza en 0x4DBB4D) pone a 1, país a país, la casilla de cada código en una tabla
de banderas (puntero en [0x8BF800], tamaño en [0x8BF804]) con instrucciones `mov [reg+código], al`.

El «lector» que instala este ajuste desvía el final de esa función (0x4DBE69: `add esp,0x100` +
`ret`) con un `jmp` a una cueva de 217 bytes (0xD9, más el cero que termina «rb», que ya estaba) en el
hueco libre que queda al final de .text (entre el final de su VirtualSize y el final de su última
página; de preferencia 0x82AA00, reservando 0xE0 bytes a cero). La cueva:
  1. abre `comunitarios.txt` con `fopen(…, "rb")` (ruta relativa: la carpeta desde la que arranca el
     juego, junto al MANAGER.EXE); si no existe, no toca nada y el juego usa su lista interna;
  2. lee de una vez los primeros 1024 bytes (`fread`) y cierra el archivo (`fclose`);
  3. pone a 0 toda la tabla de banderas (el archivo SUSTITUYE a la lista interna entera);
  4. recorre el texto: cada número es un código de país que pasa a ser comunitario (si cabe en la
     tabla); cualquier otro carácter separa; `;` comenta hasta el final de la línea;
  5. repite el `add esp,0x100` + `ret` que había pisado, así que el resto del juego no cambia.
Las direcciones de fopen/fread/fclose se buscan por nombre en la tabla de importaciones (IAT).

Portado del núcleo del editor HTML de PCF7 v7.6 compartido por la comunidad: mismas comprobaciones,
misma cueva, mismos bytes, mismo formato de `comunitarios.txt`. El original no sabe quitar el lector;
aquí «quitar» es la operación inversa exacta (deja los 6 bytes del final de la función y la cueva a
cero, como estaban), para poder volver al ejecutable de fábrica byte a byte.
"""
from __future__ import annotations

import math
import re
import struct
import unicodedata

from .pe import ErrorExe, Exe, le32

CLAVE = "comunitarios"
TITULO = "Comunitarios"
DESCRIPCION = ("Elige qué nacionalidades cuentan como comunitarias: genera comunitarios.txt para la carpeta del "
               "juego e instala en el programa el lector de ese archivo.")

LIMITE = 1024              # la cueva lee comunitarios.txt con un solo fread de 0x400 bytes
HOOK = 0x4DBE69            # final de la función que prepara la tabla de comunitarios
RESERVA = 0xE0            # bytes a cero que se exigen para poner la cueva
PREFERIDA = 0x82AA00       # sitio preferido de la cueva (hueco al final de .text)
_ORIG_HOOK = bytes([0x81, 0xC4, 0x00, 0x01, 0x00, 0x00, 0xC3])   # add esp,0x100 / ret
_INIT = 0x4DBB4D - 0x400000                                       # inicio de la lista interna (en el fichero)

# Código de la cueva tal cual lo trae el editor original. En `_cueva` se rellenan sus direcciones:
# +0x08 «rb», +0x0D «comunitarios.txt», +0x13 fopen, +0x33 fread, +0x3F fclose (las tres por la IAT).
PLANTILLA = bytes.fromhex(
    "6081ec2004000068d7aa820068c6aa8200ff1584b4820083c40885c00f848500000089c58d7424105568000400006a01"
    "56ff15f4b4820083c41089c755ff1588b4820083c4048b0d04f88b008b1500f88b0031c039c87307c604020040ebf531"
    "db31ed85ff743b0fb606464f83e83083f809771481fba086010077e76bdb0a01c3bd01000000ebdbe82800000083f80b"
    "75d185ff740c0fb606464f83f80a75f2ebc1e80e00000081c4200400006181c400010000c385ed740839cb7304c6041a"
    "0131db31edc3636f6d756e69746172696f732e747874007262")
_NOMBRE = b"comunitarios.txt"

# Nombres de los países del juego por código (índice = código de nacionalidad), los mismos que lleva
# el editor original. No están en claro en el MANAGER.EXE.
PAISES = [
    "XXX", "ALBANIA", "ALEMANIA", "ARGENTINA", "AUSTRALIA", "AUSTRIA", "AZERBAYÁN", "BIELORRUSIA", "BOLIVIA",
    "BOSNIA HERZEGOVINA", "BRASIL", "BULGARIA", "BÉLGICA", "CAMERÚN", "CHILE", "CHIPRE", "COLOMBIA", "CROACIA",
    "DINAMARCA", "ESCOCIA", "ESLOVAQUIA", "ESLOVENIA", "ESPAÑA", "FINLANDIA", "FRANCIA", "GHANA", "GRECIA",
    "HOLANDA", "HONDURAS", "HUNGRÍA", "INGLATERRA", "IRLANDA", "IRLANDA NORTE", "ISLANDIA", "ISLAS FEROE",
    "ISRAEL", "ITALIA", "LITUANIA", "LUXEMBURGO", "MACEDONIA", "MALTA", "MARRUECOS", "MOLDAVIA", "NIGERIA",
    "NORUEGA", "PAÍS DE GALES", "POLONIA", "PORTUGAL", "REPÚBLICA CHECA", "RUMANÍA", "RUSIA", "SERBIA",
    "SUDÁFRICA", "SUECIA", "SUIZA", "TURQUÍA", "UCRANIA", "URUGUAY", "MONTENEGRO", "PERÚ", "CANADÁ",
    "ESTADOS UNIDOS", "GEORGIA", "COSTA RICA", "PARAGUAY", "JAPÓN", "ARGELIA", "TRINIDAD Y TOBAGO", "SENEGAL",
    "SURINAM", "ZAMBIA", "CABO VERDE", "VENEZUELA", "RHODESIA", "SINGAPUR", "ANDORRA", "MOZAMBIQUE",
    "LIECHTENSTEIN", "LIBERIA", "PANAMÁ", "ZAIRE", "TADJIKISTAN", "UZBEKISTHAN", "MEXICO", "GUINEA", "ANGOLA",
    "ZIMBAWE", "SIERRA LEONA", "GUADALUPE", "ECUADOR", "ESTONIA", "GUINEA BISSAU", "LIBIA", "EGIPTO",
    "JAMAICA", "NUEVA CALEDONIA", "BERMUDA", "NUEVA ZELANDA", "GUAYANA FRANCESA", "SAN VICENTE", "CHAD",
    "TOGO", "GUINEA CONAKRY", "TANZANIA", "BURKINA FASO", "GAMBIA", "RUANDA", "KENIA", "MAURITANIA", "MALI",
    "UGANDA", "CONGO", "LETONIA", "COSTA MARFIL", "ARMENIA", "NICARAGUA", "KOSOVO", "NÍGER", "BARBADOS",
    "IRÁN", "INDON", "TÚNEZ", "GABÓN", "TAHITÍ", "ISLAS MAURICIOS", "MADAGASCAR", "MARTINICA", "VIETNAM",
    "HAITÍ", "ANTIGUA Y BARBUDA", "BAHREIN", "BANGLADESH", "BELIZE", "BENIN", "BHUTAN", "BOTSWANA", "BRUNEI",
    "BURUNDI", "CAMBOYA", "REPÚBLICA CENTROAFRICANA", "CHINA", "COMOROS", "YEMEN", "CUBA", "DJIBOUTI",
    "DOMINICA", "REPÚBLICA DOMINICANA", "EL SALVADOR", "GUINEA ECUATORIAL", "ERITREA", "ETIOPÍA",
    "E. F. DE MICRONESIA", "FIJI", "GRANADA", "GUATEMALA", "AFGANISTÁN", "INDIA", "QATAR", "IRAQ", "JORDANIA",
    "KAZAKISTÁN", "KIRIBATI", "KUWAIT", "KYRGYZISTÁN", "LAOS", "CIUDAD VATICANO", "LÍBANO", "LESOTHO",
    "MALAWI", "MALASIA", "MALDIVAS", "ISLAS MARSHALL", "MÓNACO", "MONGOLIA", "MYANMAR", "NAMIBIA", "NAURU",
    "NEPAL", "COREA DEL NORTE", "OMÁN", "PAKISTÁN", "PALAU", "PAPUA NUEVA GUINEA", "FILIPINAS",
    "SAN KITTS Y NEVIS", "SANTA LUCÍA", "SAMOA", "SAN MARINO", "SANTO TOMÉ Y PRÍNCIPE", "ARABIA SAUDÍ",
    "SEYCHELLES", "ISLAS SALOMÓN", "SOMALIA", "COREA DEL SUR", "SRI LANKA", "SUDÁN", "SUAZILANDIA", "SIRIA",
    "TAIWÁN", "THAILANDIA", "LAS BAHAMAS", "TONGA", "TURKMENISTÁN", "TUVALU", "EMIRATOS ARABES UNIDOS",
    "REINO UNIDO", "VANUATU"]

# Atajos del editor original (se resuelven por nombre contra PAISES, como hace él). Suman países a lo marcado.
_PRESETS = [
    ("UE27", ["Alemania", "Austria", "Bélgica", "Bulgaria", "Chipre", "Croacia", "Dinamarca", "Eslovaquia",
              "Eslovenia", "España", "Estonia", "Finlandia", "Francia", "Grecia", "Holanda", "Hungría", "Irlanda",
              "Italia", "Letonia", "Lituania", "Luxemburgo", "Malta", "Polonia", "Portugal", "República Checa",
              "Rumanía", "Suecia"]),
    ("EEE (Islandia, Liechtenstein, Noruega)", ["Islandia", "Liechtenstein", "Noruega"]),
    ("Acuerdo de Samoa (ACP)",
     ["Angola", "Antigua y Barbuda", "Bahamas", "Barbados", "Belice", "Benin", "Botsuana", "Burkina Faso", "Burundi",
      "Cabo Verde", "Camerún", "Chad", "Comoras", "Congo", "Costa de Marfil", "Cuba", "Dominica", "Eritrea",
      "Etiopía", "Fiji", "Gabón", "Gambia", "Ghana", "Granada", "Guinea", "Guinea Bissau", "Guinea Ecuatorial",
      "Guyana", "Haití", "Islas Marshall", "Islas Salomón", "Jamaica", "Kenia", "Kiribati", "Lesotho", "Liberia",
      "Madagascar", "Malaui", "Malí", "Mauricio", "Mauritania", "Micronesia", "Mozambique", "Namibia", "Nauru",
      "Níger", "Nigeria", "Niue", "Palaos", "Papúa Nueva Guinea", "República Centroafricana",
      "República Dominicana", "Rhodesia", "Ruanda", "Samoa", "San Cristóbal y Nieves", "Santa Lucía",
      "Santo Tomé y Príncipe", "Senegal", "Seychelles", "Sierra Leona", "Somalia", "Sudáfrica", "Sudán",
      "Sudán del Sur", "Surinam", "Suazilandia", "Tanzania", "Timor Oriental", "Togo", "Tonga",
      "Trinidad y Tobago", "Tuvalu", "Uganda", "Vanuatu", "Yibuti", "Zambia", "Zimbabue"]),
]
# Nombres alternativos que usa la lista de países del juego
_ALIAS = {"holanda": ["paises bajos"], "paises bajos": ["holanda"], "republica checa": ["chequia", "rep. checa"],
          "chequia": ["republica checa"], "bahamas": ["las bahamas"], "belice": ["belize"], "comoras": ["comoros"],
          "costa de marfil": ["costa marfil"], "mauricio": ["islas mauricios"],
          "micronesia": ["e. f. de micronesia"], "palaos": ["palau"], "yibuti": ["djibouti"],
          "zimbabue": ["zimbawe", "zimbabwe"], "botsuana": ["botswana"], "malaui": ["malawi"],
          "guinea bissau": ["guinea-bissau"], "suazilandia": ["esuatini", "swazilandia"], "timor oriental": ["timor"]}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s).lower())
    s = re.sub(r"[̀-ͯ]", "", s)
    s = re.sub(r"[^a-z0-9. ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _codigo(nombre: str) -> int | None:
    cands = [_norm(nombre)] + _ALIAS.get(_norm(nombre), [])
    for c, p in enumerate(PAISES):
        if p and _norm(p) in cands:
            return c
    return None


PRESETS = {t: [c for c in (_codigo(n) for n in ps) if c is not None] for t, ps in _PRESETS}


def generar_txt(codigos) -> str:
    """El comunitarios.txt del editor original: cabecera comentada y los códigos ordenados, 16 por línea."""
    c = sorted(codigos)
    lineas = [" ".join(str(x) for x in c[i:i + 16]) for i in range(0, len(c), 16)]
    return "; comunitarios\n" + "\n".join(lineas) + "\n"


def leer_txt(texto: str) -> list[int]:
    """Lo que entiende el juego de un comunitarios.txt: números separados por cualquier cosa; «;» comenta."""
    t = re.sub(r";[^\n]*", " ", texto)
    return sorted({int(n) for n in re.findall(r"\d+", t)})


# ───────────────────────── lectura del ejecutable ─────────────────────────

def _offr(c: Exe, rva: int) -> int:
    """Desplazamiento en el fichero de una RVA, o -1 si cae fuera de las secciones."""
    try:
        return c.off(c.base + rva)
    except ErrorExe:
        return -1


def _u32(c: Exe, o: int) -> int:
    return struct.unpack_from("<I", c.d, o)[0]


def _iat(c: Exe) -> dict[str, int]:
    """Direcciones (VA) de las casillas de fopen / fread / fclose en la tabla de importaciones."""
    r: dict[str, int] = {}
    p = _u32(c, 0x3C)
    imp = _u32(c, p + 24 + 96 + 8)
    o = _offr(c, imp) if imp else -1
    if o < 0:
        return r
    n = len(c.d)
    while o + 20 <= n:
        ol, nm, fs = _u32(c, o), _u32(c, o + 12), _u32(c, o + 16)
        if not nm:
            break
        ot = _offr(c, ol or fs)
        if ot >= 0:
            j = 0
            while ot + 4 * j + 4 <= n:
                e = _u32(c, ot + 4 * j)
                if not e:
                    break
                if not e & 0x80000000:
                    on = _offr(c, e)
                    if on >= 0:
                        k, s = on + 2, ""
                        while k < n and c.d[k] and len(s) < 40:
                            s += chr(c.d[k])
                            k += 1
                        if s in ("fopen", "fread", "fclose"):
                            r[s] = c.base + fs + 4 * j
                j += 1
        o += 20
    return r


def _zona_libre(c: Exe):
    """[inicio, fin) del hueco al final de la sección de código: de su VirtualSize al final de su última página."""
    for s in c.secciones:
        if s["va"] <= HOOK < s["va"] + s["rs"]:
            fin = min(s["va"] + s["rs"], math.ceil(s["vs"] / 0x1000) * 0x1000 + s["va"])
            return s["va"] + s["vs"], fin
    return None


def _es_cero(c: Exe, a: int, n: int) -> bool:
    o = c.off(a)
    return o + n <= len(c.d) and not any(c.d[o:o + n])


def _elegir_base(c: Exe) -> int | None:
    """Dónde poner la cueva: 0x82AA00 si está libre; si no, el primer hueco de 0xE0 bytes a cero (alineado a 16)."""
    z = _zona_libre(c)
    if not z:
        return None
    cands = [PREFERIDA]
    a = math.ceil(z[0] / 16) * 16
    while a + RESERVA <= z[1]:
        cands.append(a)
        a += 16
    for a in cands:
        if a >= z[0] and a + RESERVA <= z[1] and _es_cero(c, a, RESERVA):
            return a
    return None


def _cueva(base: int, iat: dict) -> bytes:
    b = bytearray(PLANTILLA)
    for pos, v in ((0x08, base + 0xD7), (0x0D, base + 0xC6), (0x13, iat["fopen"]), (0x33, iat["fread"]),
                   (0x3F, iat["fclose"])):
        b[pos:pos + 4] = le32(v)
    return bytes(b)


def _estado(c: Exe) -> dict:
    """{instalada, original, base, motivo}: «instalada» = ya lee comunitarios.txt; «original» = se puede instalar."""
    r = {"instalada": False, "original": False, "base": None, "motivo": ""}
    iat = _iat(c)
    if not (c.tiene(0x4DBB4F, [0x00, 0xF8, 0x8B, 0x00]) and c.tiene(HOOK - 3, [0x88, 0x42, 0x48])):
        r["motivo"] = "No se reconoce el código del programa (no es de la familia de PCF 7 con la extensión)."
        return r
    if c.tiene(HOOK, [0xE9]):
        t = HOOK + 5 + c.i32(HOOK + 1)
        if c.tiene(t, PLANTILLA[:7]) and c.tiene(t + 0xC6, _NOMBRE):
            r["instalada"], r["base"] = True, t
        else:
            r["motivo"] = "El final de la función ya está desviado a otro código: no se toca."
    elif c.tiene(HOOK, _ORIG_HOOK):
        r["original"] = True
    else:
        r["motivo"] = "El final de la función no tiene el código original esperado: no se toca."
    if r["original"]:
        if not ("fopen" in iat and "fread" in iat and "fclose" in iat):
            r["original"] = False
            r["motivo"] = "Este programa no importa fopen, fread y fclose: no se puede instalar el lector."
        elif _elegir_base(c) is None:
            r["original"] = False
            r["motivo"] = "No queda hueco libre en el código para añadir el lector."
    return r


def lista_interna(mb: bytes) -> list[int]:
    """Los códigos que el ejecutable marca como comunitarios de fábrica (los `mov [ecx|edx+código], al`)."""
    b, out, i = mb, [], _INIT
    if len(b) > _INIT + 0x500:
        while i < _INIT + 0x500:
            if b[i] == 0x88 and b[i + 1] in (0x41, 0x42):
                out.append(b[i + 2])
                i += 3
            elif (b[i] == 0x8B and b[i + 1] in (0x0D, 0x15) and b[i + 2] == 0x08 and b[i + 3] == 0xF8
                  and b[i + 4] == 0x8B and b[i + 5] == 0x00):
                break
            else:
                i += 1
    return out


# ───────────────────────── interfaz del ajuste ─────────────────────────

def campos(mb: bytes) -> list[dict] | None:
    c = Exe(mb)
    e = _estado(c)
    if not (e["instalada"] or e["original"]):
        return None
    interna = lista_interna(mb)
    nombres = {i: p for i, p in enumerate(PAISES) if p}
    opciones = [{"valor": k, "texto": nombres.get(k, "(sin nombre)")} for k in sorted(set(nombres) | set(interna))]
    return [
        {"clave": "leer", "tipo": "bool", "label": "Leer comunitarios.txt", "valor": e["instalada"], "fabrica": False,
         "help": "Instala en el programa el lector de comunitarios.txt: unos 220 bytes de código en un hueco libre y "
                 "un salto al final de la función que prepara la lista de comunitarios. No cambia nada más; si no "
                 "hay comunitarios.txt en la carpeta del juego, el juego usa su lista interna. Sin el lector, el "
                 "archivo no tiene efecto."},
        {"clave": "paises", "tipo": "paises", "label": "Países comunitarios", "valor": interna, "fabrica": interna,
         "opciones": opciones,
         "presets": {**{"Lista interna del ejecutable": interna}, **PRESETS},
         "help": f"Se guardan en comunitarios.txt, en la carpeta del juego, junto al MANAGER.EXE. Si existe, "
                 f"sustituye entera a la lista interna. El juego solo lee los primeros {LIMITE} bytes. Los atajos "
                 f"UE27, EEE y ACP suman sus países a los marcados; «Lista interna del ejecutable» parte de la de "
                 f"fábrica."},
    ]


def aplicar(mb: bytes, valores: dict) -> bytes:
    c = Exe(mb)
    e = _estado(c)
    if not (e["instalada"] or e["original"]):
        raise ErrorExe("Comunitarios: " + (e["motivo"] or "no se puede instalar el lector en este programa."))
    if "paises" in valores:
        _codigos(valores["paises"])          # solo se comprueba: la lista va en comunitarios.txt, no en el programa
    if "leer" in valores:
        if valores["leer"] and not e["instalada"]:
            base = _elegir_base(c)
            c.escribe(base, _cueva(base, _iat(c)))
            c.escribe(HOOK, b"\xE9" + le32(base - (HOOK + 5)) + b"\x90")
        elif not valores["leer"] and e["instalada"]:
            # inverso exacto de la instalación: el final de la función como de fábrica y la cueva a cero
            c.escribe(HOOK, _ORIG_HOOK[:6])
            c.escribe(e["base"], bytes(len(PLANTILLA)))
    return c.bytes()


def _codigos(lista) -> list[int]:
    try:
        cs = sorted({int(x) for x in lista})
    except (TypeError, ValueError):
        raise ErrorExe("Comunitarios: la lista de países tiene que ser de códigos numéricos.")
    if any(not 0 <= x <= 99999 for x in cs):
        raise ErrorExe("Comunitarios: códigos de país entre 0 y 99999.")
    return cs


def ficheros(mb: bytes, valores: dict) -> dict[str, bytes]:
    """comunitarios.txt con los países marcados (va en la carpeta del juego, junto al MANAGER.EXE)."""
    if "paises" not in valores:
        return {}
    texto = generar_txt(_codigos(valores["paises"])).encode("utf-8")
    if len(texto) > LIMITE:
        raise ErrorExe(f"Comunitarios: comunitarios.txt ocupa {len(texto)} bytes y el juego solo lee {LIMITE}.")
    return {"comunitarios.txt": texto}
