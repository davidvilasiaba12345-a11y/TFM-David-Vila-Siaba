"""
06_silver_concellos.py

Capa Silver de los concellos: junta la información que describe a cada concello.

- Padrón (INE): junta las tablas de las cuatro provincias, se queda con la población total (sin desglose por sexo) de cada concello y año, calcula el porcentaje de
mayores de 65 años y aplica las fusiones de concellos.
- Límites municipales (CNIG): polígono de cada concello, del que se obtienen su superficie, su punto central y la densidad de población.
"""

# ======================================================
# 1. IMPORTACIONES Y CONFIGURACIÓN
# ======================================================

from pathlib import Path
import pandas as pd
import zipfile
import geopandas as gpd

CARPETA_PADRON = Path("data/bronze/padron")
CARPETA_CNIG = Path("data/bronze/cnig")
RUTA_INE = Path("data/bronze/ine/diccionario26.xlsx")
RUTA_SILVER_ANUAL = Path("data/silver/concellos_anual.parquet")
RUTA_SILVER_GEO = Path("data/silver/concellos_geo.parquet")
NOMBRE_SHP_MUNICIPIOS = "recintos_municipales_inspire_peninbal_etrs89.shp"

# Mismas equivalencias que en la EGIF: códigos antiguos -> concello actual
EQUIVALENCIAS_FUSIONES = {
    "15026": "15902",  # Oza-Cesuras (fusión 2013)
    "15063": "15902",
    "36011": "36902",  # Cerdedo-Cotobade (fusión 2016)
    "36012": "36902",
}

# Grupos de edad que forman la población de 65 años o más
GRUPOS_65_O_MAS = [
    "De 65 a 69 años", "De 70 a 74 años", "De 75 a 79 años", "De 80 a 84 años",
    "De 85 a 89 años", "De 90 a 94 años", "De 95 a 99 años", "100 y más años",
]

ANIO_INICIO = 2009  # Primer año del Gold
ANIO_FIN_GOLD = 2023    # El padrón llega a 2022 pero 2023 va a tomar los valores de 2022

if __name__ == "__main__":
    # ======================================================
    # 2. LECTURA DE LAS TABLAS DE LAS CUATRO PROVINCIAS
    # ======================================================

    tablas = []
    for ruta in sorted(CARPETA_PADRON.glob("padron_*.csv")):
        tabla = pd.read_csv(ruta, sep=";", dtype=str, encoding="utf-8-sig")
        tablas.append(tabla)

    df = pd.concat(tablas, ignore_index=True)

    # ======================================================
    # 3. FILTRADO Y TIPOS
    # ======================================================

    df = df.rename(columns={"Edad (grupos quinquenales)": "edad"})
    df = df[(df["Sexo"] == "Total") & df["Municipios"].notna()].copy()  # Solo se usa la población total sin desglose por sexo y solo las fils de concello

    df["cod_ine"] = df["Municipios"].str[:5]    # Utiliza solo los 5 primeros caracteres que aparecen en el municipio
    df["anio"] = df["Periodo"].str[-4:].astype(int)
    df["personas"] = pd.to_numeric(df["Total"].str.replace(".", "", regex=False), errors="coerce")

    df = df[df["anio"] >= ANIO_INICIO]
    df = df.dropna(subset=["personas"])     # Las filas vacias son concellos que ese año no existían (antes o despues de una fusión)

    # ======================================================
    # 4. FUSIONES DE CONCELLOS
    # ======================================================

    df["cod_ine"] = df["cod_ine"].replace(EQUIVALENCIAS_FUSIONES)
    df = df.groupby(["cod_ine", "anio", "edad"], as_index=False)["personas"].sum()  # Se suman los habitantes para cada año y grupo de edad de los concellos que se fusionaron

    # ======================================================
    # 5. POBLACIÓN TOTAL Y PORCENTAJE DE MAYORES DE 65
    # ======================================================

    poblacion = (df[df["edad"] == "Todas las edades"].set_index(["cod_ine", "anio"])["personas"])
    mayores_65 = (df[df["edad"].isin(GRUPOS_65_O_MAS)].groupby(["cod_ine", "anio"])["personas"].sum())

    padron = pd.DataFrame({"poblacion": poblacion, "mayores_65": mayores_65}).reset_index()
    padron["pct_mayores_65"] = (padron["mayores_65"] / padron["poblacion"] * 100).round(2)

    concellos_por_anio = padron.groupby("anio")["cod_ine"].nunique()
    print(f"Concellos por año: entre {concellos_por_anio.min()} y {concellos_por_anio.max()}")
    assert (concellos_por_anio == 313).all(), "Algún año no tiene los 313 concellos"

    # ======================================================
    # 6. TIPOS ENTEROS Y AÑO 2023
    # ======================================================

    # Al sumar, pandas pasó los recuentos a decimales, se convierten a enteros
    padron[["poblacion", "mayores_65"]] = padron[["poblacion", "mayores_65"]].astype(int)
    padron["anio_dato"] = padron["anio"]

    # La serie del INE termina en 2022, para 2023 se copian los valores de 2022
    ultimo_anio = padron[padron["anio"] == padron["anio"].max()].copy()
    ultimo_anio["anio"] = ANIO_FIN_GOLD
    padron = pd.concat([padron, ultimo_anio], ignore_index=True)

    # ======================================================
    # 7. COMPROBACIÓN CON LA LISTA OFICIAL DE CONCELLOS
    # ======================================================

    ine = pd.read_excel(RUTA_INE, header=1, dtype=str)
    ine = ine[ine["CPRO"].isin(["15", "27", "32", "36"])]
    codigos_ine = set(ine["CPRO"] + ine["CMUN"])

    diferencias = set(padron["cod_ine"]) ^ codigos_ine
    print("\nCódigos que no coinciden con la lista del INE:", sorted(diferencias))
    assert not diferencias, "Los concellos del padrón no coinciden con la lista del INE"

    # ======================================================
    # 8. LÍMITES MUNICIPALES DEL CNIG
    # ======================================================

    ruta_zip = next(CARPETA_CNIG.glob("*.zip"))

    with zipfile.ZipFile(ruta_zip) as z:
        ruta_interna = next(n for n in z.namelist() if n.endswith(NOMBRE_SHP_MUNICIPIOS))

    limites = gpd.read_file(f"zip://{ruta_zip.resolve().as_posix()}!{ruta_interna}")

    # ======================================================
    # 9. CONCELLOS DE GALICIA: SUPERFICIE, PUNTO CENTRAL Y DENSIDAD
    # ======================================================

    # Los 5 últimos dígitos de NATCODE son el código INE
    limites["cod_ine"] = limites["NATCODE"].str[-5:]
    galicia = limites[limites["cod_ine"].str[:2].isin(["15", "27", "32", "36"])].copy()

    galicia = galicia.to_crs(epsg=25829)    # EPSG:25829 es el sistema oficial para medir superficies en Galicia
    galicia["superficie_km2"] = galicia.area / 1_000_000

    # Punto central de cada concello pasado de nuevo a grados para poder compararlo con las coordenadas de las estaciones de AEMET
    centros = galicia.centroid
    # En concellos con formas raras o con islas, el centroid puede caer fuera del propio concello
    fuera = ~centros.within(galicia.geometry)
    print(f"\nConcellos con el centro fuera de su polígono: {fuera.sum()}")
    centros[fuera] = galicia.representative_point()[fuera]      # Garantiza un punto dentro del polígono
    centros_grados = centros.to_crs(epsg=4258)
    galicia["latitud"] = centros_grados.y
    galicia["longitud"] = centros_grados.x

    concellos_geo = galicia.rename(columns={"NAMEUNIT": "concello"})[
        ["cod_ine", "concello", "superficie_km2", "latitud", "longitud", "geometry"]
    ]

    diferencias = set(concellos_geo["cod_ine"]) ^ codigos_ine
    print(f"\nConcellos en el CNIG: {len(concellos_geo)}")
    print("Códigos que no coinciden con la lista del INE:", sorted(diferencias))
    print(f"Superficie total: {concellos_geo['superficie_km2'].sum():,.0f} km²")
    assert not diferencias, "Los concellos del CNIG no coinciden con la lista del INE"

    # Densidad de población: se añade la superficie a la tabla anual
    padron = padron.merge(concellos_geo[["cod_ine", "superficie_km2"]], on="cod_ine", how="left")
    padron["densidad"] = (padron["poblacion"] / padron["superficie_km2"]).round(2)
    padron = padron.drop(columns="superficie_km2")

    # ======================================================
    # 10. GUARDADO DE LA CAPA SILVER
    # ======================================================

    RUTA_SILVER_ANUAL.parent.mkdir(parents=True, exist_ok=True)
    RUTA_SILVER_GEO.parent.mkdir(parents=True, exist_ok=True)

    padron.to_parquet(RUTA_SILVER_ANUAL, index=False)
    concellos_geo.to_parquet(RUTA_SILVER_GEO, index=False)

    print(f"\nGuardado {RUTA_SILVER_ANUAL}: {padron.shape}")
    print(f"Guardado {RUTA_SILVER_GEO}: {concellos_geo.shape}")