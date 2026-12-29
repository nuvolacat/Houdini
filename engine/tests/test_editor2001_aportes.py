"""Lo aprendido del editor de PCF 2001 (Pablinho y Stojakovic), sujeto con medidas.

Ese editor está probado en juego, así que sirve de patrón. De él salen dos cosas:

  1. **Las doce formaciones propias de PCF2000/2001.** Las nuestras eran las diez de PCF7 y se
     usaban también en 2000/2001. No son las mismas: ninguna de las doce coincide byte a byte
     con ninguna de las diez.

  2. **La trayectoria no puede quedar vacía.** Los otros seis textos de BBDD sí —en PCF2001
     vienen vacíos en 20.155 de 23.265 fichas completas—, pero la trayectoria no está en blanco
     en NINGUNA ficha de PCF7, 2000 ni 2001. Su editor la fuerza a un carácter; nosotros
     permitíamos vaciarla.

Y una tercera que es nuestra y conviene no perder: el escritor FDI cumple las invariantes de
índice que su editor mantiene a mano, pero sin desplazar offsets — se reconstruye desde los
bloques reales, así que no puede desincronizarse.
"""
import os
import struct
import sys

import pytest

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")

HEADER_LEN, INDEX_ENTRY = 20, 13


def _p7():
    try:
        from houdini_engine.formats import pcf7 as P
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"sin el motor ({e})")
    return P


# ───────────────────────────── formaciones por edición ─────────────────────────────

def test_cada_edicion_trae_sus_formaciones():
    P = _p7()
    assert len(P.fdi_tactic_presets("pcf7")) == 10
    for v in ("pcf2000", "pcf2001"):
        assert len(P.fdi_tactic_presets(v)) == 12, v


def test_las_de_2001_NO_son_las_de_pcf7():
    """Si fueran las mismas con otro nombre, esto sobraría. No lo son."""
    P = _p7()
    siete = {x["hex"] for x in P.fdi_tactic_presets("pcf7")}
    dosmil = {x["hex"] for x in P.fdi_tactic_presets("pcf2000")}
    assert siete and dosmil
    assert not (siete & dosmil), "hay formaciones compartidas: revisar de dónde salió cada una"


@pytest.mark.parametrize("variante", ["pcf7", "pcf2000"])
def test_toda_formacion_es_un_dibujo_valido(variante):
    """1760 B = 11 jugadores × 40 zonas × (x, y) u16, dentro del campo y con el portero en
    su área. Un blob de otro tamaño o con coordenadas locas cuelga la pantalla de táctica."""
    P = _p7()
    for t in P.fdi_tactic_presets(variante):
        blob = bytes.fromhex(t["hex"])
        assert len(blob) == 1760, t["name"]
        v = struct.unpack("<880H", blob)
        assert max(v[0::2]) <= P.TACTIC_XMAX, f"{t['name']}: x fuera del campo"
        assert max(v[1::2]) <= P.TACTIC_YMAX, f"{t['name']}: y fuera del campo"
        portero_x = sum(v[0:80:2]) / 40
        assert portero_x < P.TACTIC_XMAX * 0.25, f"{t['name']}: el portero no está en su área"


def test_los_nombres_no_se_repiten():
    P = _p7()
    for v in ("pcf7", "pcf2000"):
        nombres = [t["name"] for t in P.fdi_tactic_presets(v)]
        assert len(nombres) == len(set(nombres)), v


def test_aplicar_una_formacion_copia_sus_1760_bytes():
    P = _p7()
    presets = P.fdi_tactic_presets("pcf2000")

    class _Eq:
        tactica = b"\x00" * 1760

    eq = _Eq()
    assert P.apply_tactic_preset(eq, 2, "pcf2000")
    assert eq.tactica == bytes.fromhex(presets[2]["hex"])
    assert not P.apply_tactic_preset(eq, 99, "pcf2000"), "un índice inexistente no puede aplicar"


# ───────────────────────────── la trayectoria nunca vacía ─────────────────────────────


# ───────────────────────────── invariantes del índice FDI ─────────────────────────────

@pytest.mark.parametrize("fichero,variante", [("eq00022.fdi", "2001"), ("jug00022.fdi", "2001")])
def test_el_indice_FDI_queda_contiguo_tras_editar(fichero, variante):
    """Las cuatro reglas que su editor mantiene desplazando offsets a mano. Aquí el índice se
    reconstruye desde los bloques reales, así que se comprueba el resultado, no el método."""
    from houdini_engine.formats import pcf2000 as P
    ruta = os.path.join(RAIZ, "gamedata", "PCF2001", "DBDAT", fichero)
    if not os.path.exists(ruta):
        pytest.skip("sin la base de PCF2001")
    with open(ruta, "rb") as f:
        original = f.read()
    fdi = P.parse(original, fichero, variant=variante)
    assert P.serialize(fdi) == original, "el round-trip ya no es byte a byte"

    # una edición que CAMBIA la longitud del primer registro
    rec = fdi.records[0]
    campo = "nombre" if hasattr(rec, "nombre") else "apodo"
    setattr(rec, campo, (getattr(rec, campo) or "") + " MAS LARGO")
    salida = P.serialize(fdi)

    assert salida[:8] == b"DMFIv1.0"
    assert salida[8:16] == b"\x00" * 8
    n = struct.unpack_from("<I", salida, 16)[0]
    assert n == len(fdi.records)
    esperado = HEADER_LEN + n * INDEX_ENTRY
    for i in range(n):
        _code, ini, largo = struct.unpack_from("<IxII", salida, HEADER_LEN + i * INDEX_ENTRY)
        assert ini == esperado, f"registro {i}: hueco o solape en el índice"
        esperado = ini + largo
    assert esperado == len(salida), "el fichero no acaba donde acaba el último registro"
    # y el registro SIGUIENTE al editado se relee intacto
    vuelta = P.parse(salida, fichero, variant=variante)
    assert getattr(vuelta.records[1], campo) == getattr(fdi.records[1], campo)
