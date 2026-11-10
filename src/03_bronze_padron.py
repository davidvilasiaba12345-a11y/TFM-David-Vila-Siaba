"""
03_bronze_padron.py

Capa Bronze del padrón: descarga del INE las tablas "Población por sexo, municipios y edad (grupos quinquenales)" de la Estadística del Padrón Continuo (serie 2003-2022) de
las cuatro provincias gallegas, y las guarda sin modificar en "data/bronze/padron".
"""

# ======================================================
# 1. IMPORTACIONES Y CONFIGURACIÓN
# ======================================================

from pathlib import Path
import requests

CARPETA_PADRON = Path("data/bronze/padron")

# Identificador de la tabla del INE de cada provincia (aparece en la URL como t=...)
TABLAS_INE = {
    "coruna": 33770,
    "lugo": 33836,
    "ourense": 33866,
    "pontevedra": 33884,
}

# Dirección de descarga en CSV, {id} se sustituye por el identificador de cada tabla
URL_CSV = "https://www.ine.es/jaxiT3/files/t/csv_bdsc/{id}.csv"

if __name__ == "__main__":
    # ======================================================
    # 2. DESCARGA DE LAS TABLAS
    # ======================================================

    CARPETA_PADRON.mkdir(parents=True, exist_ok=True)

    for provincia, id_tabla in TABLAS_INE.items():
        respuesta = requests.get(URL_CSV.format(id=id_tabla), timeout=120)
        respuesta.raise_for_status()

        ruta = CARPETA_PADRON / f"padron_{id_tabla}_{provincia}.csv"
        ruta.write_bytes(respuesta.content)
        print(f"Guardado {ruta}: {len(respuesta.content) / 1e6:.1f} MB")