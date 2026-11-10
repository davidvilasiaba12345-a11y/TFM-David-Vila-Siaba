"""
07_gold.py

Capa Gold: construye la tabla que usará el modelo, con una fila por concello y día entre 2009 y 2023. Junta la variable objetivo (si hubo incendio), la meteorología de la
estación más cercana, el historial de incendios del concello, su perfil demográfico y variables de calendario.
"""

# ======================================================
# 1. IMPORTACIONES Y CONFIGURACIÓN
# ======================================================

from pathlib import Path
import pandas as pd
import numpy as np
import geopandas as gpd

CARPETA_SILVER = Path("data/silver")
RUTA_GOLD = Path("data/gold/concello_dia.parquet")
# Muestra pequeña del Gold
RUTA_MUESTRA = Path("data/sample/gold_muestra.csv")
ANIO_MUESTRA = 2017     # Año de la gran oleada de incendios de octubre en Galicia

# Periodo del Gold (ver apartado 1 del documento de entrega 2)
FECHA_INICIO = pd.Timestamp("2009-01-01")
FECHA_FIN = pd.Timestamp("2023-12-31")

# Número de estaciones candidatas por concello, de la más cercana a la más lejana
N_ESTACIONES_CERCANAS = 10

# Variables meteorológicas que se asignan a cada concello
VARIABLES_METEO = ["tmax", "tmin", "tmed", "prec", "velmedia", "racha", "hrMedia", "hrMin"]

# La meteorología empieza un año antes del Gold para poder calcular variables
FECHA_INICIO_METEO = FECHA_INICIO - pd.DateOffset(years=1)

# A partir de esta cantidad de lluvia diaria se considera que ha llovido de forma apreciable (criterio utilizado por AEMET)
UMBRAL_LLUVIA_MM = 1.0

# Primer año con concello en los partes de la EGIF
ANIO_INICIO_HISTORIAL = 1983

if __name__ == "__main__":
    # ======================================================
    # 2. LECTURA DE LA CAPA SILVER
    # ======================================================

    incendios = pd.read_parquet(CARPETA_SILVER / "egif_galicia.parquet")
    concellos_anual = pd.read_parquet(CARPETA_SILVER / "concellos_anual.parquet")
    estaciones = pd.read_parquet(CARPETA_SILVER / "aemet_estaciones.parquet")
    concellos_geo = gpd.read_parquet(CARPETA_SILVER / "concellos_geo.parquet")
    meteo_estaciones = pd.read_parquet(CARPETA_SILVER / "aemet_diaria.parquet")

    # ======================================================
    # 3. REJILLA BASE: TODOS LOS CONCELLOS X TODOS LOS DÍAS
    # ======================================================

    codigos = sorted(concellos_anual["cod_ine"].unique())
    fechas = pd.date_range(FECHA_INICIO, FECHA_FIN, freq="D")

    gold = (pd.MultiIndex.from_product([codigos, fechas], names=["cod_ine", "fecha"]).to_frame(index=False))
    print(f"Concellos: {len(codigos)} | Días: {len(fechas)} | Filas: {len(gold):,}")

    # ======================================================
    # 4. VARIABLE OBJETIVO
    # ======================================================

    # Solo incendios asignados a un concello real
    validos = incendios[incendios["concello_valido"]]

    # Número de incendios y superficie quemada por concello y día
    por_dia = (validos.groupby(["cod_ine", "fecha"]).agg(n_incendios=("idpif", "size"), superficie_quemada=("superficie_total", "sum")).reset_index())

    gold = gold.merge(por_dia, on=["cod_ine", "fecha"], how="left")
    gold["n_incendios"] = gold["n_incendios"].fillna(0).astype(int)
    gold["superficie_quemada"] = gold["superficie_quemada"].fillna(0)

    # Variable objetivo: 1 si ese día hubo al menos un incendio en el concello
    gold["incendio"] = (gold["n_incendios"] > 0).astype(int)

    # Compruebo que no se pierde ningún incendio del periodo al cruzar
    en_periodo = validos["fecha"].between(FECHA_INICIO, FECHA_FIN).sum()
    print(f"\nIncendios del periodo en Silver: {en_periodo:,}")
    print(f"Incendios en el Gold:            {gold['n_incendios'].sum():,}")
    assert gold["n_incendios"].sum() == en_periodo, "Se han perdido incendios al construir el Gold"
    print(f"% de días con incendio: {gold['incendio'].mean() * 100:.2f} %")

    # ======================================================
    # 5. ESTACIONES MÁS CERCANAS A CADA CONCELLO
    # ======================================================

    # Puntos de concellos y estaciones, pasados de grados a metros (UTM 29N) para poder medir distancias en km
    puntos_concellos = gpd.GeoSeries(gpd.points_from_xy(concellos_geo["longitud"], concellos_geo["latitud"]), crs="EPSG:4258").to_crs(epsg=25829)
    puntos_estaciones = gpd.GeoSeries(gpd.points_from_xy(estaciones["longitud"], estaciones["latitud"]), crs="EPSG:4258").to_crs(epsg=25829)

    # Matriz de distancias: una fila por concello (313) y una columna por estación (58). [:, None] y [None, :] hacen que numpy reste cada concello con cada estación
    dx = puntos_concellos.x.to_numpy()[:, None] - puntos_estaciones.x.to_numpy()[None, :]
    dy = puntos_concellos.y.to_numpy()[:, None] - puntos_estaciones.y.to_numpy()[None, :]
    distancias_km = np.sqrt(dx**2 + dy**2) / 1000

    orden = np.argsort(distancias_km, axis=1)[:, :N_ESTACIONES_CERCANAS]

    filas = []
    for i, cod in enumerate(concellos_geo["cod_ine"]):
        for rango, j in enumerate(orden[i], start=1):
            filas.append({
                "cod_ine": cod,
                "rango": rango,
                "indicativo": estaciones["indicativo"].iloc[j],
                "distancia_km": round(distancias_km[i, j], 1),
            })
    cercanas = pd.DataFrame(filas)

    # ======================================================
    # 6. METEOROLOGÍA DE LA ESTACIÓN MÁS CERCANA CON DATO
    # ======================================================

    fechas_meteo = pd.date_range(FECHA_INICIO_METEO, FECHA_FIN, freq="D")
    meteo = (pd.MultiIndex.from_product([codigos, fechas_meteo], names=["cod_ine", "fecha"]).to_frame(index=False))

    for var in VARIABLES_METEO:
        # Columnas vacías que se irán rellenando
        meteo[var] = np.nan
        meteo[f"dist_{var}"] = np.nan

    for rango in range(1, N_ESTACIONES_CERCANAS + 1):
        # La estación de este rango para cada concello (una por concello)
        estacion_rango = cercanas[cercanas["rango"] == rango][["cod_ine", "indicativo", "distancia_km"]]

        candidatos = (meteo[["cod_ine", "fecha"]].merge(estacion_rango, on="cod_ine", how="left", validate="many_to_one")
                      .merge(meteo_estaciones, on=["indicativo", "fecha"], how="left", validate="many_to_one"))

        for var in VARIABLES_METEO:
            # Solo se rellenan los huecos que siguen vacíos y que esta estación si tiene
            rellenar = meteo[var].isna() & candidatos[var].notna()
            meteo.loc[rellenar, var] = candidatos.loc[rellenar, var]
            meteo.loc[rellenar, f"dist_{var}"] = candidatos.loc[rellenar, "distancia_km"]

        print(f"Rango {rango} aplicado")

    # Resumen para el periodo del Gold: % de huecos y distancia de la estación usada
    periodo_gold = meteo["fecha"] >= FECHA_INICIO
    resumen_meteo = pd.DataFrame({
        "% vacíos": (meteo.loc[periodo_gold, VARIABLES_METEO].isna().mean() * 100).round(2),
        "dist. media (km)": [meteo.loc[periodo_gold, f"dist_{v}"].mean().round(1) for v in VARIABLES_METEO],
        "dist. máx. (km)": [meteo.loc[periodo_gold, f"dist_{v}"].max().round(1) for v in VARIABLES_METEO],
    })
    print("\nMeteorología asignada (2009-2023):")
    print(resumen_meteo.to_string())

    # ======================================================
    # 7. VARIABLES DE SEQUEDAD
    # ======================================================

    meteo = meteo.sort_values(["cod_ine", "fecha"]).reset_index(drop=True)
    lluvia_por_concello = meteo.groupby("cod_ine")["prec"]

    # Lluvia acumulada en los 7 y 30 días anteriores
    meteo["prec_7d"] = lluvia_por_concello.transform(lambda s: s.shift(1).rolling(7, min_periods=1).sum())      # shift(1) desplaza la serie un día
    meteo["prec_30d"] = lluvia_por_concello.transform(lambda s: s.shift(1).rolling(30, min_periods=1).sum())

    # Días seguidos sin lluvia apreciable hasta el día anterior
    llueve = meteo["prec"] >= UMBRAL_LLUVIA_MM
    tramo = llueve.groupby(meteo["cod_ine"]).cumsum()   # cumsum() va sumando 1 en cada día de lluvia
    secos_seguidos = (~llueve).astype(int).groupby([meteo["cod_ine"], tramo]).cumsum()
    meteo["dias_sin_lluvia"] = secos_seguidos.groupby(meteo["cod_ine"]).shift(1)

    # ======================================================
    # 8. UNIÓN DE LA METEOROLOGÍA CON EL GOLD
    # ======================================================

    columnas_meteo = ["cod_ine", "fecha"] + VARIABLES_METEO + ["prec_7d", "prec_30d", "dias_sin_lluvia"]
    gold = gold.merge(meteo[columnas_meteo], on=["cod_ine", "fecha"], how="left", validate="one_to_one")

    # ======================================================
    # 9. HISTORIAL DE INCENDIOS DE CADA CONCELLO
    # ======================================================

    fechas_historial = pd.date_range(f"{ANIO_INICIO_HISTORIAL}-01-01", FECHA_FIN, freq="D")
    historial = (pd.MultiIndex.from_product([codigos, fechas_historial], names=["cod_ine", "fecha"]).to_frame(index=False))

    # 1 si ese concello tuvo al menos un incendio ese día (todo el periodo desde 1983)
    dias_con_incendio = validos[["cod_ine", "fecha"]].drop_duplicates()
    dias_con_incendio["hubo"] = 1
    historial = historial.merge(dias_con_incendio, on=["cod_ine", "fecha"], how="left")
    historial["hubo"] = historial["hubo"].fillna(0)

    # Suma móvil de los días con incendio de los 365 y 1825 días anteriores
    por_concello = historial.groupby("cod_ine")["hubo"]
    historial["incendios_365d"] = por_concello.transform(lambda s: s.shift(1).rolling(365, min_periods=1).sum())
    historial["incendios_5a"] = por_concello.transform(lambda s: s.shift(1).rolling(5 * 365, min_periods=1).sum())

    gold = gold.merge(historial[["cod_ine", "fecha", "incendios_365d", "incendios_5a"]], on=["cod_ine", "fecha"], how="left", validate="one_to_one")

    # ======================================================
    # 10. PERFIL DEL CONCELLO
    # ======================================================

    # Población, envejecimiento y densidad del concello en el año de cada fila
    gold["anio"] = gold["fecha"].dt.year
    gold = gold.merge(concellos_anual[["cod_ine", "anio", "poblacion", "pct_mayores_65", "densidad"]], on=["cod_ine", "anio"], how="left", validate="many_to_one")

    # ======================================================
    # 11. CALENDARIO
    # ======================================================

    # El factor humano tiene un patrón semanal y estacional
    gold["mes"] = gold["fecha"].dt.month
    gold["dia_semana"] = gold["fecha"].dt.day_of_week
    gold["fin_de_semana"] = (gold["dia_semana"] >= 5).astype(int)
    gold["dia_del_anio"] = gold["fecha"].dt.day_of_year

    # ======================================================
    # 12. COMPROBACIONES FINALES Y GUARDADO DEL GOLD
    # ======================================================

    duplicados = gold.duplicated(subset=["cod_ine", "fecha"]).sum()
    print(f"\nFilas duplicadas (concello y día): {duplicados}")
    assert duplicados == 0, "Hay concellos con más de una fila el mismo día"
    print(f"Forma del Gold: {gold.shape}")
    print("\nVacíos por columna (solo las que tienen alguno):")
    vacios = gold.isna().sum()
    print(vacios[vacios > 0].to_string())

    RUTA_GOLD.parent.mkdir(parents=True, exist_ok=True)
    gold.to_parquet(RUTA_GOLD, index=False)
    print(f"\nGuardado {RUTA_GOLD}")

    # ======================================================
    # 13. MUESTRA DEL GOLD
    # ======================================================

    gold_anio = gold[gold["anio"] == ANIO_MUESTRA]
    concello_muestra = gold_anio.groupby("cod_ine")["incendio"].sum().idxmax()
    muestra = gold_anio[gold_anio["cod_ine"] == concello_muestra]

    RUTA_MUESTRA.parent.mkdir(parents=True, exist_ok=True)
    muestra.to_csv(RUTA_MUESTRA, index=False)
    print(f"\nGuardada {RUTA_MUESTRA}: concello {concello_muestra}, {len(muestra)} filas, {muestra['incendio'].sum()} días con incendio")