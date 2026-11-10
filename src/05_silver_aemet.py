"""
05_silver_aemet.py

Capa Silver de AEMET: junta los datos diarios de Bronze en una sola tabla, convierte tipos y unidades y prepara las estaciones con sus coordenadas para asignar a cada
concello su estación más cercana.
"""

# ======================================================
# 1. IMPORTACIONES Y CONFIGURACIÓN
# ======================================================

from pathlib import Path
import json
import pandas as pd

CARPETA_AEMET = Path("data/bronze/aemet")
CARPETA_DIARIOS = CARPETA_AEMET / "diarios"
RUTA_INVENTARIO = CARPETA_AEMET / "inventario_estaciones.json"
RUTA_SILVER_DIARIA = Path("data/silver/aemet_diaria.parquet")
RUTA_SILVER_ESTACIONES = Path("data/silver/aemet_estaciones.parquet")

# Variables meteorológicas que se usan en el proyecto
VARIABLES_METEO = ["tmax", "tmin", "tmed", "prec", "velmedia", "racha", "hrMedia", "hrMin"]

# ======================================================
# 2. FUNCIÓN DE CONVERSIÓN DE COORDENADAS
# ======================================================

def dms_a_decimal(texto):
    """Convierte una coordenada de AEMET ('424607N', '070103W') a grados decimales"""
    hemisferio = texto[-1]
    numeros = texto[:-1]
    grados = int(numeros[:-4])
    minutos = int(numeros[-4:-2])
    segundos = int(numeros[-2:])
    decimal = grados + minutos / 60 + segundos / 3600
    # Al sur del ecuador y al oeste de Greenwich las coordenadas son negativas
    return -decimal if hemisferio in ("S", "W") else decimal

if __name__ == "__main__":
    # ======================================================
    # 3. LECTURA DE LOS TRAMOS DIARIOS
    # ======================================================

    registros = []
    rutas = sorted(CARPETA_DIARIOS.glob("diarios_*.json"))
    for ruta in rutas:
        with open(ruta, encoding="utf-8") as f:
            registros.extend(json.load(f))  # extend() añade los registros del tramo a la lista general

    df = pd.DataFrame(registros)
    print(f"Ficheros leídos: {len(rutas)}")
    print(f"Registros: {len(df)}")

    # ======================================================
    # 4. DÍAS DUPLICADOS
    # ======================================================

    # Cada estación debería tener como máximo un registro por día
    duplicados = df.duplicated(subset=["indicativo", "fecha"]).sum()
    print(f"\nRegistros duplicados (misma estación y día): {duplicados}")
    assert duplicados == 0, "Hay estaciones con más de un registro el mismo día"

    # ======================================================
    # 5. CONVERSIÓN A NÚMERO Y SELECCIÓN DE COLUMNAS
    # ======================================================

    """
    - "Ip" = precipitación inapreciable (menos de 0,1 mm): se toma como 0 mm
    - "Acum" = la lluvia de ese día se registró sumada a otro día, así que el valor de ese día es desconocido por lo que se deja vacío
    """
    df["prec"] = df["prec"].replace({"Ip": "0,0", "Acum": pd.NA})

    for col in VARIABLES_METEO:
        df[col] = pd.to_numeric(df[col].str.replace(",", "."), errors="coerce")

    df["fecha"] = pd.to_datetime(df["fecha"])

    # Voy a usar en el proyecto exclusivamente la fecha, la estación y las variables meteorológicas
    columnas_silver = ["fecha", "indicativo"] + VARIABLES_METEO
    df = df[columnas_silver].sort_values(["indicativo", "fecha"])

    # ======================================================
    # 6. TABLA DE ESTACIONES CON COORDENADAS DECIMALES
    # ======================================================

    with open(RUTA_INVENTARIO, encoding="utf-8") as f:
        inventario = pd.DataFrame(json.load(f))

    estaciones = inventario[inventario["provincia"].isin(
        ["A CORUÑA", "LUGO", "OURENSE", "PONTEVEDRA"]
    )].copy()
    estaciones["latitud"] = estaciones["latitud"].apply(dms_a_decimal)
    estaciones["longitud"] = estaciones["longitud"].apply(dms_a_decimal)
    estaciones["altitud"] = pd.to_numeric(estaciones["altitud"])
    estaciones = estaciones[["indicativo", "nombre", "provincia", "latitud", "longitud", "altitud"]]

    # Todas las estaciones con datos diarios deberían estar en el inventario
    sin_coordenadas = set(df["indicativo"]) - set(estaciones["indicativo"])
    print("\nEstaciones con datos pero sin coordenadas:", sorted(sin_coordenadas))
    assert not sin_coordenadas, "Hay estaciones con datos diarios que no están en el inventario"

    # ======================================================
    # 7. GUARDADO DE LA CAPA SILVER
    # ======================================================

    RUTA_SILVER_DIARIA.parent.mkdir(parents=True, exist_ok=True)
    RUTA_SILVER_ESTACIONES.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(RUTA_SILVER_DIARIA, index=False)
    estaciones.to_parquet(RUTA_SILVER_ESTACIONES, index=False)
    print(f"\nGuardado {RUTA_SILVER_DIARIA}: {df.shape}")
    print(f"Guardado {RUTA_SILVER_ESTACIONES}: {estaciones.shape}")