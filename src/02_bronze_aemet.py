"""
02_bronze_aemet.py

Capa Bronze de AEMET OpenData: descarga el inventario de estaciones y los valores climatológicos diarios y los guarda sin modificar en "data/bronze/aemet"
"""

# ======================================================
# 1. IMPORTACIONES Y CONFIGURACIÓN
# ======================================================

from pathlib import Path
import os
import json
import time
import requests
from dotenv import load_dotenv
from datetime import date, timedelta

load_dotenv()
API_KEY = os.getenv("AEMET_API_KEY")

URL_BASE = "https://opendata.aemet.es/opendata/api"
CARPETA_AEMET = Path("data/bronze/aemet")

# Nombre de las provincias gallegas tal y como aparecen en el inventario de AEMET
PROVINCIAS_GALICIA = {"A CORUÑA", "LUGO", "OURENSE", "PONTEVEDRA"}

# Periodo de descarga de los datos diarios
FECHA_INICIO = date(1995, 1, 1)
FECHA_FIN = date(2023, 12, 31)
CARPETA_DIARIOS = CARPETA_AEMET / "diarios"

# ======================================================
# 2. FUNCIÓN DE PETICIÓN A LA API
# ======================================================

def pedir_aemet(endpoint, reintentos=5):
    """Hace la petición en dos pasos de AEMET y devuelve los datos ya descargados"""
    for intento in range(reintentos):
        # Paso 1: se pide el recurso
        respuesta = requests.get(f"{URL_BASE}{endpoint}", headers={"api_key": API_KEY}, timeout=60)

        if respuesta.status_code == 429:
            time.sleep(60)
            continue
        if respuesta.status_code == 404:
            return []
        respuesta.raise_for_status()    # Cualquier otro error HTTP detiene el script

        aviso = respuesta.json()
        if aviso.get("estado") == 404:
            return []
        # Si AEMET no devuelve la URL de datos, el campo "descripción" explica por qué
        if "datos" not in aviso:
            raise RuntimeError(f"AEMET no devolvió datos: {aviso.get('descripcion')}")

        # Paso 2: se descarga la URL temporal con los datos
        respuesta_datos = requests.get(aviso["datos"], timeout=120)
        respuesta_datos.raise_for_status()
        return json.loads(respuesta_datos.text)

    raise RuntimeError(f"AEMET sigue respondiendo 429 tras {reintentos} intentos")

def tramos_de_15_dias(inicio, fin):
    """Divide el periodo en tramos de 15 días como máximo (límite de AEMET)"""
    tramos = []
    actual = inicio
    while actual <= fin:
        final_tramo = min(actual + timedelta(days=14), fin)
        tramos.append((actual, final_tramo))
        actual = final_tramo + timedelta(days=1)
    return tramos

if __name__ == "__main__":
    if not API_KEY:
        raise RuntimeError("Falta la clave AEMET_API_KEY en el fichero .env (ver .env.example)")
    
    # ======================================================
    # 3. INVENTARIO DE ESTACIONES
    # ======================================================

    CARPETA_AEMET.mkdir(parents=True, exist_ok=True)

    inventario = pedir_aemet("/valores/climatologicos/inventarioestaciones/todasestaciones")

    ruta_inventario = CARPETA_AEMET / "inventario_estaciones.json"
    with open(ruta_inventario, "w", encoding="utf-8") as f:
        json.dump(inventario, f, ensure_ascii=False, indent=2)
    print(f"Guardado {ruta_inventario}: {len(inventario)} estaciones en España")

    galicia = [e for e in inventario if e["provincia"] in PROVINCIAS_GALICIA]
    print(f"Estaciones en Galicia: {len(galicia)}")

    # ======================================================
    # 4. DESCARGA DE DATOS DIARIOS
    # ======================================================

    # Un fichero por tramo de 15 días, solo con los registros de Galicia. Si la descarga se corta, al volver a ejecutar se salta lo ya descargado

    CARPETA_DIARIOS.mkdir(parents=True, exist_ok=True)
    tramos = tramos_de_15_dias(FECHA_INICIO, FECHA_FIN)
    print(f"\nTramos a descargar: {len(tramos)}")

    for i, (inicio, fin) in enumerate(tramos, start=1):
        ruta = CARPETA_DIARIOS / f"diarios_{inicio}_{fin}.json"
        if ruta.exists():
            continue

        endpoint = (f"/valores/climatologicos/diarios/datos/fechaini/{inicio}T00:00:00UTC/fechafin/{fin}T23:59:59UTC/todasestaciones")
        datos = pedir_aemet(endpoint)
        datos_galicia = [d for d in datos if d.get("provincia") in PROVINCIAS_GALICIA]

        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos_galicia, f, ensure_ascii=False)
        print(f"[{i}/{len(tramos)}] {inicio} a {fin}: {len(datos_galicia)} registros de Galicia")

        # Pausa entre peticiones para no superar límite de AEMET
        time.sleep(2)