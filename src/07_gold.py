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

"""
Momento de emisión: la predicción del día D se emite a las 8:00 del día anterior (D-1). AEMET publica los valores climatológicos diarios con unos 4 días de retraso, así que
a esa hora el último día con meteorología publicada es D-5
"""
RETRASO_AEMET_DIAS = 4
DESFASE_METEO_DIAS = 1 + RETRASO_AEMET_DIAS

# La EGIF se publica con alos de retraso: durante el año Y solo se conocen los incendios hasta el año Y-3
RETRASO_EGIF_ANIOS = 3
ANIOS_HISTORIAL = 5     # Años completos que suma el historial de cada concello

# Años publicados que se promedian para la tasa de incendios de cada concello en cada mes
ANIOS_TASA_MES = 10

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
        # Columnas vacías que se irán rellenando: valor, estación de la que sale y distancia
        meteo[var] = np.nan
        meteo[f"est_{var}"] = None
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
            meteo.loc[rellenar, f"est_{var}"] = candidatos.loc[rellenar, "indicativo"]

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
    # 7. VARIABLES DE SEQUEDAD Y COBERTURA
    # ======================================================
    # Se calculan para cada día X con ventanas que terminan en X (incluido). En la sección 8 se desplazan para usarlas solo cuando ya estarían publicadas

    meteo = meteo.sort_values(["cod_ine", "fecha"]).reset_index(drop=True)
    cod = meteo["cod_ine"]
    lluvia_por_concello = meteo.groupby("cod_ine")["prec"]

    # Lluvia acumulada en los 7 y 30 días que terminan en X. Como sum() ignora los huecos, se guarda también cuántos días de la ventana tienen dato (cobertura)
    meteo["prec_7d"] = lluvia_por_concello.transform(lambda s: s.rolling(7, min_periods=1).sum())
    meteo["prec_7d_dias_con_dato"] = lluvia_por_concello.transform(lambda s: s.rolling(7, min_periods=1).count())
    meteo["prec_30d"] = lluvia_por_concello.transform(lambda s: s.rolling(30, min_periods=1).sum())
    meteo["prec_30d_dias_con_dato"] = lluvia_por_concello.transform(lambda s: s.rolling(30, min_periods=1).count())

    # Días seguidos sin lluvia apreciable hasta X
    sin_dato = meteo["prec"].isna()
    corta_racha = (meteo["prec"] >= UMBRAL_LLUVIA_MM) | sin_dato
    tramo = corta_racha.groupby(cod).cumsum()   # Cada corte abre un tramo nuevo
    secos_seguidos = (meteo["prec"] < UMBRAL_LLUVIA_MM).astype(int).groupby([cod, tramo]).cumsum()

    # Si el tramo empieza en día sin dato (o es el primero de la serie), la racha es desconocida y se deja vacía hasta que llueva
    tramo_desconocido = sin_dato.groupby([cod, tramo]).transform("first") | (tramo == 0)
    meteo["dias_sin_lluvia"] = secos_seguidos.where(~tramo_desconocido)

    # ======================================================
    # 8. DESFASE DE PUBLICACIÓN Y UNIÓN CON EL GOLD
    # ======================================================
    """
    Lo calculado para el día X está publicado a tiempo para predecir el día X + DESFASE_METEO_DIAS (con 5 días, la meteorología del 1 de julio se usa para predecir el
    6 de julio). Se desplaza la fecha y se cruza con el Gold
    """
    variables_meteo_gold = VARIABLES_METEO + ["prec_7d", "prec_7d_dias_con_dato", "prec_30d", "prec_30d_dias_con_dato", "dias_sin_lluvia"]
    columnas_estacion = [f"est_{v}" for v in VARIABLES_METEO] + [f"dist_{v}" for v in VARIABLES_METEO]

    publicado = meteo[["cod_ine", "fecha"] + variables_meteo_gold + columnas_estacion].copy()
    publicado["fecha_dato_meteo"] = publicado["fecha"]  # Día al que corresponde el dato
    publicado["fecha"] = publicado["fecha"] + pd.Timedelta(days=DESFASE_METEO_DIAS)

    # Sufijo "_ult" (último dato publicado): así no se confunden con la meteorología del propio día que se predice
    publicado = publicado.rename(columns={v: f"{v}_ult" for v in variables_meteo_gold})

    gold = gold.merge(publicado, on=["cod_ine", "fecha"], how="left", validate="one_to_one")

    # ======================================================
    # 9. HISTORIAL DE INCENDIOS YA PUBLICADO
    # ======================================================
    
    # Durante el año Y solo se conocen los incendios hasta Y - RETRASO_EGIF_ANIOS, así que el historial se cuenta por años completos y se desplaza ese número de años
    gold["anio"] = gold["fecha"].dt.year
    gold["mes"] = gold["fecha"].dt.month

    # Días con incendio de cada concello en cada año (un día con varios incendios cuenta una vez)
    dias_con_incendio = validos[["cod_ine", "fecha"]].drop_duplicates()
    dias_con_incendio["anio"] = dias_con_incendio["fecha"].dt.year
    dias_con_incendio["mes"] = dias_con_incendio["fecha"].dt.month
    por_anio = dias_con_incendio.groupby(["cod_ine", "anio"]).size()

    # Rejilla concello x año para que los años sin incendios cuenten como 0
    anios = range(ANIO_INICIO_HISTORIAL, FECHA_FIN.year + 1)
    rejilla_anios = pd.MultiIndex.from_product([codigos, anios], names=["cod_ine", "anio"])
    historial = (por_anio.reindex(rejilla_anios, fill_value=0).rename("incendios_ultimo_anio_publicado").reset_index())

    # Suma de los últimos ANIOS_HISTORIAL años (solo cuando están todos)
    historial["incendios_5a_publicados"] = (historial.groupby("cod_ine")["incendios_ultimo_anio_publicado"].transform(
        lambda s: s.rolling(ANIOS_HISTORIAL, min_periods=ANIOS_HISTORIAL).sum()
    ))

    # Los incendios del año A se conocen a partir del año A + RETRASO_EGIF_ANIOS
    historial["anio"] = historial["anio"] + RETRASO_EGIF_ANIOS

    gold = gold.merge(historial, on=["cod_ine", "anio"], how="left", validate="many_to_one")

    # Media de días con incendio de cada concello en cada mes del año, en los ANIOS_TASA_MES últimos años publicados
    por_anio_mes = dias_con_incendio.groupby(["cod_ine", "anio", "mes"]).size()

    # Rejilla concello x año x mes, para que los meses sin incendios cuenten como 0
    rejilla_anio_mes = pd.MultiIndex.from_product([codigos, anios, range(1, 13)], names=["cod_ine", "anio", "mes"])
    tasa_mes = (por_anio_mes.reindex(rejilla_anio_mes, fill_value=0).rename("dias_incendio_mes").reset_index().sort_values(["cod_ine", "mes", "anio"]))

    # Para cada concello y mes, media móvil de los últimos ANIOS_TASA_MES años (se ordena por año dentro de cada concello y mes antes de calcularla)
    tasa_mes["incendios_mes_10a_publicados"] = (tasa_mes.groupby(["cod_ine", "mes"])["dias_incendio_mes"].transform(lambda s: s.rolling(
        ANIOS_TASA_MES, min_periods=ANIOS_TASA_MES
    ).mean()))

    # Igual que el resto del historial: los datos del año A se conocen en A + RETRASO_EGIF_ANIOS
    tasa_mes["anio"] = tasa_mes["anio"] + RETRASO_EGIF_ANIOS

    gold = gold.merge(tasa_mes[["cod_ine", "anio", "mes", "incendios_mes_10a_publicados"]], on=["cod_ine", "anio", "mes"], how="left", validate="many_to_one")

    # ======================================================
    # 10. PERFIL DEL CONCELLO (ÚLTIMO PADRÓN PUBLICADO)
    # ======================================================
    """
    El padrón a 1 de enero del año A se publica a finales de enero de A+1: en enero del año Y el último publicado es el de Y-2, y el resto del año, el de Y-1.
    "anio_dato" guarda qué año de padrón se usa en cada fila
    """
    gold["anio_dato"] = gold["anio"] - 1 - (gold["fecha"].dt.month == 1).astype(int)
    perfil = (concellos_anual[["cod_ine", "anio", "poblacion", "pct_mayores_65", "densidad"]].rename(columns={"anio": "anio_dato"}))
    gold = gold.merge(perfil, on=["cod_ine", "anio_dato"], how="left", validate="many_to_one")

    # Nombre oficial del concello, para mostrarlo en el producto (no es una vaiable del modelo)
    gold = gold.merge(concellos_geo[["cod_ine", "concello"]], on="cod_ine", how="left", validate="many_to_one")

    # ======================================================
    # 11. CALENDARIO
    # ======================================================

    # El factor humano tiene un patrón semanal y estacional
    gold["dia_semana"] = gold["fecha"].dt.day_of_week
    gold["fin_de_semana"] = (gold["dia_semana"] >= 5).astype(int)
    gold["dia_del_anio"] = gold["fecha"].dt.day_of_year

    # ======================================================
    # 12. COMPROBACIONES FINALES Y GUARDADO DEL GOLD
    # ======================================================

    duplicados = gold.duplicated(subset=["cod_ine", "fecha"]).sum()
    print(f"\nFilas duplicadas (concello y día): {duplicados}")
    assert duplicados == 0, "Hay concellos con más de una fila el mismo día"
    # Los códigos INE conservan sus 5 dígitos
    assert gold["cod_ine"].str.fullmatch(r"\d{5}").all(), "Hay códigos INE que no tienen 5 dígitos"
    # Ninguna fila usa meteorología posterior al último día publicado
    assert ((gold["fecha"] - gold["fecha_dato_meteo"]).dt.days == DESFASE_METEO_DIAS).all(), "Hay meteorología más reciente que la publicada en el momento de la predicción"
    # Ninguna fila usa un padrón que todavía no se había publicado
    assert (gold["anio_dato"] < gold["anio"]).all(), "Hay filas con un padrón aún no publicado"
    # Todos los concellos tienen nombre
    assert gold["concello"].notna().all(), "Hay concellos sin nombre en el Gold"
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