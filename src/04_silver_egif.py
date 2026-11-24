"""
04_silver_egif.py

Capa Silver de la EGIF: convierte los XML de Bronze en una tabla limpia con un incendio por fila, luego la guarda en "data/silver/egif_galicia.parquet".

Pasos principales:
    - Lectura de los campos necesarios de cada incendio
    - Vacíos, tipos de datos y filtro de Galicia
    - Columnas derivadas: código INE, fecha, superficie total y grupo de causa
    - Revisión de los códigos de concello frente a la lista oficial del INE
    - Equivalencias de las fusiones de concellos (Oza-Cesuras y Cerdedo-Cotobade)
"""

# ======================================================
# 1. IMPORTACIONES Y CONFIGURACIÓN
# ======================================================

from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd

CARPETA_EGIF = Path("data/bronze/egif")
RUTA_INE = Path("data/bronze/ine/diccionario26.xlsx")
RUTA_SILVER = Path("data/silver/egif_galicia.parquet")

# Códigos antiguos de concellos fusionados -> código del concello actual
EQUIVALENCIAS_FUSIONES = {
    "15026": "15902",  # Oza-Cesuras (fusión 2013)
    "15063": "15902",
    "36011": "36902",  # Cerdedo-Cotobade (fusión 2016)
    "36012": "36902",
}

# Grupos de causa de la EGIF (centenas del código idcausa)
NOMBRES_CAUSA = {
    1: "rayo",
    2: "negligencia",
    3: "accidente",
    4: "intencionado",
    5: "desconocida",
    6: "reproducido",
}

# Campos que se extraen de cada incendio: nombre de la columna -> ruta en el XML
CAMPOS = {
    "idpif": "idpif",
    "anio": "pif_comun/anio",
    "estado": "pif_comun/idestadopif",
    "idcomunidad": "pif_localizacion/idcomunidad",
    "idprovincia": "pif_localizacion/idprovincia",
    "idmunicipio": "pif_localizacion/idmunicipio",
    "huso": "pif_localizacion/huso",
    "x": "pif_localizacion/x",
    "y": "pif_localizacion/y",
    "iddatum": "pif_localizacion/iddatum",
    "latitud": "pif_localizacion/latitud",
    "longitud": "pif_localizacion/longitud",
    "deteccion": "pif_tiempos/deteccion",
    "controlado": "pif_tiempos/controlado",
    "extinguido": "pif_tiempos/extinguido",
    "idcausa": "pif_causa/idcausa",
    "idcertidumbrecausa": "pif_causa/idcertidumbrecausa",
    "sup_arbolada": "pif_perdidas/superficiearboladatotal",
    "sup_no_arbolada": "pif_perdidas/superficienoarboladatotal",
    "dias_ultima_lluvia": "pif_condiciones/diasultimalluvia",
    "temp_maxima": "pif_condiciones/tempmaxima",
    "hum_relativa": "pif_condiciones/humrelativa",
    "vel_viento": "pif_condiciones/velocidadviento",
}

# ======================================================
# 2. FUNCIÓN DE LECTURA DE LOS ZIP
# ======================================================

def leer_incendios(ruta_zip):
    """Convierte cada incendio de un ZIP en un diccionario con los CAMPOS elegidos"""
    filas = []
    with zipfile.ZipFile(ruta_zip) as z:
        for nombre in z.namelist():
            if not nombre.endswith(".xml"):
                continue
            with z.open(nombre) as f:
                for _, elem in ET.iterparse(f, events=("end",)):
                    if elem.tag == "Pif":
                        fila = {col: elem.findtext(ruta) for col, ruta in CAMPOS.items()}
                        filas.append(fila)
                        elem.clear()

    return filas

if __name__ == "__main__":

    # ======================================================
    # 3. DEL XML A UNA TABLA
    # ======================================================

    filas = []
    for ruta_zip in sorted(CARPETA_EGIF.glob("*/*.zip")):
        filas.extend(leer_incendios(ruta_zip))

    df = pd.DataFrame(filas)
    print(f"Incendios leídos: {len(df)}")

    # ======================================================
    # 4. VACÍOS REALES
    # ======================================================

    # Las etiquetas vacías se convierten a NA para que pandas las identifique como vacios reales
    df = df.replace("", pd.NA)

    # ======================================================
    # 5. FILTRO DE GALICIA Y TIPOS DE DATOS
    # ======================================================

    df = df[df["idcomunidad"] == "3"].copy()

    columnas_numericas = [
        "anio", "estado", "idprovincia", "idmunicipio", "idcausa", "idcertidumbrecausa",
        "huso", "x", "y", "latitud", "longitud",
        "sup_arbolada", "sup_no_arbolada",
        "dias_ultima_lluvia", "temp_maxima", "hum_relativa", "vel_viento",
    ]
    for col in columnas_numericas:
        df[col] = pd.to_numeric(df[col], errors="coerce")   # errors="coerce" deja vacío lo que no se pueda convertir en vez de fallar

    for col in ["deteccion", "controlado", "extinguido"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # ======================================================
    # 6. COLUMNAS DERIVADAS
    # ======================================================
    
    # Código INE de 5 cifras: 2 de provincia + 3 de municipio
    df["cod_ine"] = (df["idprovincia"].astype("Int64") * 1000 + df["idmunicipio"].astype("Int64")).astype(str).str.zfill(5)
    df["fecha"] = df["deteccion"].dt.normalize()
    df["superficie_total"] = df["sup_arbolada"] + df["sup_no_arbolada"]
    # EGIF agrupa las causas por centenas: 400 -> 4 (intencionado)
    df["grupo_causa"] = df["idcausa"] // 100
    # Nombre legible de cada grupo de causa (4 -> "intencionado")
    df["causa"] = df["grupo_causa"].map(NOMBRES_CAUSA)

    # ======================================================
    # 7. LISTA OFICIAL DE CONCELLOS DEL INE
    # ======================================================

    ine = pd.read_excel(RUTA_INE, header=1, dtype=str)
    ine = ine[ine["CPRO"].isin(["15", "27", "32", "36"])].copy()
    ine["cod_ine"] = ine["CPRO"] + ine["CMUN"]

    codigos_ine = set(ine["cod_ine"])
    
    # ======================================================
    # 8. EQUIVALENCIAS DE FUSIONES Y CONCELLOS VÁLIDOS
    # ======================================================

    df["cod_ine"] = df["cod_ine"].replace(EQUIVALENCIAS_FUSIONES)
    df["concello_valido"] = df["cod_ine"].isin(codigos_ine)

    n_concellos = df.loc[df["concello_valido"], "cod_ine"].nunique()
    print(f"Incendios en Galicia: {len(df)} | con concello válido: {df['concello_valido'].sum()}")
    print(f"Concellos distintos: {n_concellos}")
    assert n_concellos == 313, "Tras las equivalencias deberían quedar los 313 concellos actuales"
    # Todos los códigos de concellos válidos tienen exactamente 5 dígitos
    assert df.loc[df["concello_valido"], "cod_ine"].str.fullmatch(r"\d{5}").all(), "Hay códigos INE que no tienen 5 dígitos"

    # ======================================================
    # 9. NOMBRE DEL CONCELLO, SELECCIÓN DE COLUMNAS Y GUARDADO
    # ======================================================

    # how="left" conserva todos los incendios, los no válidos quedan sin nombre
    df = df.merge(ine[["cod_ine", "NOMBRE"]].rename(columns={"NOMBRE": "concello"}), on="cod_ine", how="left")

    columnas_silver = [
        "idpif", "anio", "fecha", "cod_ine", "concello", "idprovincia", "concello_valido",
        "deteccion", "controlado", "extinguido",
        "idcausa", "grupo_causa", "causa", "idcertidumbrecausa",
        "sup_arbolada", "sup_no_arbolada", "superficie_total",
        "latitud", "longitud", "huso", "x", "y", "iddatum",
        "dias_ultima_lluvia", "temp_maxima", "hum_relativa", "vel_viento",
        "estado",
    ]
    df = df[columnas_silver]

    RUTA_SILVER.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(RUTA_SILVER, index=False)
    print(f"\nGuardado {RUTA_SILVER}: {df.shape}")