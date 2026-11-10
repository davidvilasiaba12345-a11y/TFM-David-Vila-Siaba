"""
01_bronze_egif.py

Capa Bronze de la EGIF (Estadística General de Incendios Forestales, MITECO)

Los datos se descargan a mano desde el buscador de la EGIF en tramos de años, filtrando por Galicia, estos se guardan sin tocar en "data/bronze/egif/<tramo>".
En este script se comprueba que la descarga está completa y es coherente (total de incendios, duplicados, tramos y comunidades).

"""
# ======================================================
# 1. IMPORTACIONES Y CONFIGURACIÓN
# ======================================================

from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter

CARPETA_EGIF = Path("data/bronze/egif")

# ======================================================
# 2. FUNCIÓN DE LECTURA DE LOS ZIP
# ======================================================

def leer_resumen_incendios(ruta_zip):
    """Devuelve el identificador, el tramo, el año y la comunidad de cada incendio de un ZIP"""
    incendios = []
    with zipfile.ZipFile(ruta_zip) as z:
        for nombre in z.namelist():
            if not nombre.endswith(".xml"):
                continue
            # Se lee el XML desde el ZIP, sin descomprimirlo
            with z.open(nombre) as f:
                for _, elem in ET.iterparse(f, events=("end",)):
                    if elem.tag == "Pif":
                        incendios.append((
                            elem.findtext("idpif"),
                            ruta_zip.parent.name,   # nombre de la subcarpeta = tramo
                            elem.findtext("pif_comun/anio"),
                            elem.findtext("pif_localizacion/idcomunidad"),
                        ))
                        elem.clear()
    return incendios

if __name__ == "__main__":

    # ======================================================
    # 3. LECTURA DE TODOS LOS TRAMOS
    # ======================================================

    todos = []
    for ruta_zip in sorted(CARPETA_EGIF.glob("*/*.zip")):
        incendios_tramo = leer_resumen_incendios(ruta_zip)
        print(f"{ruta_zip.parent.name}: {len(incendios_tramo)} incendios")
        todos.extend(incendios_tramo)
    print(f"TOTAL: {len(todos)} incendios")

    # ======================================================
    # 4. COMPROBACIONES
    # ======================================================

    # Cada incendio (idpif) debe aparecer una sola vez en toda la descarga
    repeticiones = Counter(fila[0] for fila in todos)
    duplicados = sum(1 for veces in repeticiones.values() if veces > 1)
    print(f"Incendios duplicados: {duplicados}")

    # El año de cada incendio debe estar dentro del tramo de su carpeta
    fuera_de_tramo = 0
    for _, tramo, anio, _ in todos:
        partes = tramo.split("_")
        if not (int(partes[0]) <= int(anio) <= int(partes[-1])):
            fuera_de_tramo += 1
    print(f"Incendios fuera de su tramo: {fuera_de_tramo}")
    print("Incendios por comunidad:", dict(Counter(fila[3] for fila in todos)))

    assert duplicados == 0, "Hay incendios descargados en más de un tramo"
    assert fuera_de_tramo == 0, "Hay incendios guardados en la carpeta de un tramo que no es el suyo"