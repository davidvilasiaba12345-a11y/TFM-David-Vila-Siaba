"""
08_predicciones.py

Genera las predicciones del producto para el periodo de test (2022-2023).

Entrena LightGBM con 2009-2019 y los parámetros elegidos en el notebook, y guarda para cada
concello y día la posición en el ranking, el nivel del concello, el nivel de Galicia y los datos
que muestra el frontal. El frontal lee solo este fichero, no el modelo.
"""
# ======================================================
# 1. IMPORTACIONES Y CONFIGURACIÓN
# ======================================================
from pathlib import Path
import json
import numpy as np
import pandas as pd
import geopandas as gpd
from lightgbm import LGBMClassifier

RUTA_GOLD = Path("data/gold/concello_dia.parquet")
RUTA_PARAMETROS_LGBM = Path("modelos/parametros_lightgbm.json")
RUTA_UMBRALES_DIA = Path("modelos/umbrales_nivel_dia.json")
RUTA_SALIDA = Path("data/predicciones/predicciones_test.csv")
RUTA_CONCELLOS_GEO = Path("data/silver/concellos_geo.parquet")
RUTA_GEOJSON = Path("data/predicciones/concellos.geojson")   # Límites para el mapa del frontal

# Mismo entrenamiento final y test que en el notebook (2 años de hueco por el retraso de la EGIF)
ANIOS_TRAIN_FINAL = list(range(2009, 2020))
ANIOS_TEST = [2022, 2023]

SEMILLA = 42
OBJETIVO = "incendio"
N_CONCELLOS = 313

# Las mismas 20 variables de entrada que en el notebook
VARIABLES = [
    "tmax_ult", "tmin_ult", "tmed_ult", "prec_ult", "velmedia_ult", "racha_ult", "hrMedia_ult", "hrMin_ult",
    "prec_7d_ult", "prec_30d_ult", "dias_sin_lluvia_ult",
    "incendios_ultimo_anio_publicado", "incendios_5a_publicados", "incendios_mes_10a_publicados",
    "poblacion", "pct_mayores_65", "densidad",
    "mes", "dia_semana", "fin_de_semana", "dia_del_anio",
]

# Niveles de producto
LIMITES_NIVEL_CONCELLO = [0, 31, 94, 313]   # Posiciones: top 10%, 10-30% y el resto
NIVELES_CONCELLO = ["alto", "medio", "bajo"]
NIVELES_DIA = ["bajo", "moderado", "alto", "muy alto"]

# Historial del concello frente al resto ese día, por percentiles: <50%, 50-80%, 80-95% y 5% superior
LIMITES_HISTORIAL = [0, 0.50, 0.80, 0.95, 1]
NIVELES_HISTORIAL = ["bajo", "medio", "alto", "muy alto"]

DISTANCIA_AVISO_KM = 25   # Aviso si la estación de la lluvia está a más de esta distancia

PROVINCIAS = {"15": "A Coruña", "27": "Lugo", "32": "Ourense", "36": "Pontevedra"}

# ======================================================
# 2. CARGA DEL GOLD Y SEPARACIÓN TEMPORAL
# ======================================================
gold = pd.read_parquet(RUTA_GOLD)
assert gold.shape == (1714614, 48), "El Gold no tiene la forma esperada"
print(f"Gold: {gold.shape[0]:,} filas y {gold.shape[1]} columnas")

train_final = gold[gold["anio"].isin(ANIOS_TRAIN_FINAL)]
test = gold[gold["anio"].isin(ANIOS_TEST)].copy()

# Entre el entrenamiento y el test quedan 2 años sin usar
assert min(ANIOS_TEST) - max(ANIOS_TRAIN_FINAL) == 3
print(f"Entrenamiento: {len(train_final):,} filas · Test: {len(test):,} filas")

# ======================================================
# 3. ENTRENAMIENTO Y PUNTUACIÓN DE RIESGO
# ======================================================
# Parámetros elegidos con optuna y umbrales del nivel del día, ambos guardados por el notebook
with open(RUTA_PARAMETROS_LGBM, encoding="utf-8") as f:
    parametros_lgbm = json.load(f)
with open(RUTA_UMBRALES_DIA, encoding="utf-8") as f:
    umbrales_dia = json.load(f)

modelo = LGBMClassifier(**parametros_lgbm, random_state=SEMILLA, verbose=-1)
modelo.fit(train_final[VARIABLES], train_final[OBJETIVO])

test["puntuacion_riesgo"] = modelo.predict_proba(test[VARIABLES])[:, 1]
print("Modelo entrenado y test puntuado")

# ======================================================
# 4. POSICIÓN, NIVELES Y CAMBIO RESPECTO A AYER
# ======================================================
# Posición de cada concello dentro de su día: 1 = el de más riesgo
test["posicion"] = test.groupby("fecha")["puntuacion_riesgo"].rank(ascending=False, method="first").astype(int)
test["nivel_concello"] = pd.cut(test["posicion"], bins=LIMITES_NIVEL_CONCELLO, labels=NIVELES_CONCELLO)

# Nivel de Galicia: riesgo medio de los 313 concellos ese día, comparado con los umbrales de validación
test["riesgo_medio_dia"] = test.groupby("fecha")["puntuacion_riesgo"].transform("mean")
test["nivel_dia"] = pd.cut(test["riesgo_medio_dia"], bins=[-np.inf] + umbrales_dia + [np.inf], labels=NIVELES_DIA)

# Número de cada día del test (1 = 1 de enero de 2022)
assert test["fecha"].nunique() == 730, "Faltan días en el test"
test["num_dia"] = test["fecha"].rank(method="dense").astype(int)

# Posición del día anterior: se suma 1 al número de día para que se una con el día siguiente
ayer = test[["cod_ine", "num_dia", "posicion"]].rename(columns={"posicion": "posicion_ayer"})
ayer["num_dia"] = ayer["num_dia"] + 1
test = test.merge(ayer, on=["cod_ine", "num_dia"], how="left")

# Cambio de puestos: positivo si el concello sube en el ranking (del 10 al 6 son +4)
test["cambio"] = test["posicion_ayer"] - test["posicion"]

# Comprobaciones: 31, 63 y 219 concellos por nivel cada día
reparto = test.groupby("fecha")["nivel_concello"].value_counts().unstack()
assert (reparto["alto"] == 31).all() and (reparto["medio"] == 63).all() and (reparto["bajo"] == 219).all()

# ======================================================
# 5. EXPLICACIÓN CORTA Y AVISOS DE CALIDAD DEL DATO
# ======================================================
# Historial del concello frente al resto ese mismo día (0 = el que menos ha ardido en ese mes, 1 = el que más)
percentil_historial = test.groupby("fecha")["incendios_mes_10a_publicados"].rank(pct=True)
test["historial"] = pd.cut(percentil_historial, bins=LIMITES_HISTORIAL, labels=NIVELES_HISTORIAL, include_lowest=True)

# Aviso si la estación de la lluvia está lejos o si faltan días de lluvia en la ventana de 30 días
test["aviso"] = (test["dist_prec"] > DISTANCIA_AVISO_KM) | (test["prec_30d_dias_con_dato_ult"] < 30)

test["provincia"] = test["cod_ine"].str[:2].map(PROVINCIAS)

print(f"Filas con aviso: {test['aviso'].sum():,} ({test['aviso'].mean() * 100:.1f}%)")
print(test["historial"].value_counts())

# ======================================================
# 6. SALIDA PARA EL FRONTAL
# ======================================================
test["posicion_ayer"] = test["posicion_ayer"].astype("Int64")
test["cambio"] = test["cambio"].astype("Int64")

test = test.rename(columns={"incendio": "incendio_real", "superficie_quemada": "hectareas_quemadas_real"})

COLUMNAS_SALIDA = [
    # Identificación
    "fecha", "cod_ine", "concello", "provincia",
    # Predicción del modelo
    "puntuacion_riesgo", "posicion", "posicion_ayer", "cambio", "nivel_concello", "riesgo_medio_dia", "nivel_dia",
    # Datos que explican la posición
    "dias_sin_lluvia_ult", "prec_30d_ult", "prec_30d_dias_con_dato_ult", "historial",
    # Calidad del dato
    "est_prec", "dist_prec", "fecha_dato_meteo", "aviso",
    # Solo para comparar después: no se conoce a las 8:00 del día anterior
    "incendio_real", "hectareas_quemadas_real",
]
salida = test[COLUMNAS_SALIDA].sort_values(["fecha", "posicion"])

salida = salida.round({"puntuacion_riesgo": 5, "riesgo_medio_dia": 5, "prec_30d_ult": 1, "dist_prec": 1, "hectareas_quemadas_real": 2})

assert len(salida) == 730 * N_CONCELLOS, "El número de filas no es el esperado"

RUTA_SALIDA.parent.mkdir(parents=True, exist_ok=True)
salida.to_csv(RUTA_SALIDA, index=False, encoding="utf-8")

print(f"Predicciones guardadas en {RUTA_SALIDA}: {len(salida):,} filas y {salida.shape[1]} columnas")
print(f"Tamaño: {RUTA_SALIDA.stat().st_size / 1e6:.1f} MB")

# ======================================================
# 7. LÍMITES DE LOS CONCELLOS PARA EL MAPA DEL FRONTAL
# ======================================================
concellos_geo = gpd.read_parquet(RUTA_CONCELLOS_GEO)

# Solo el código (para unir el mapa con las predicciones), el nombre y el polígono
concellos_geo = concellos_geo[["cod_ine", "concello", "geometry"]]
assert len(concellos_geo) == N_CONCELLOS, "No están los 313 concellos"

concellos_geo = concellos_geo.to_crs(epsg=4326)

concellos_geo.to_file(RUTA_GEOJSON, driver="GeoJSON")
print(f"Límites guardados en {RUTA_GEOJSON}: {RUTA_GEOJSON.stat().st_size / 1e6:.1f} MB")