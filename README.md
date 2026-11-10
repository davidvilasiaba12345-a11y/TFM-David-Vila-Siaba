# PIROGAL

Priorización del riesgo de incendio forestal por concello en Galicia. Trabajo Fin de Máster en Data Science e IA.

Galicia concentra la mitad de los incendios forestales de España en apenas el 6% de su territorio. PIROGAL combina el historial de incendios, la meteorología diaria y el perfil demográfico de cada concello para estimar qué concellos tienen más riesgo cada día, de forma que la prevención pueda priorizar unos recursos que siempre son limitados.

## Estructura

```
data/
  bronze/    datos tal como llegan de cada fuente (solo se suben la EGIF y la lista del INE)
  silver/    una tabla limpia por fuente (no se sube)
  gold/      tabla final concello x día (no se sube)
  sample/    muestra del Gold: un concello durante 2017
docs/entregas/   documentos de cada entrega
src/             scripts del flujo, numerados en orden de ejecución
```

## Puesta en marcha

Requiere Python 3.11 o superior.

```
pip install -r requirements.txt
```

Para descargar los datos de AEMET hace falta una clave gratuita de [AEMET OpenData](https://opendata.aemet.es/centrodedescargas/altaUsuario). Copia `.env.example` como `.env` y pega en él tu clave.

## Descarga de los datos

AEMET y el padrón del INE se descargan solos al ejecutar los scripts. Los incendios de la EGIF y la lista de municipios del INE ya vienen incluidos en el repositorio. Solo hay que descargar a mano los límites municipales:

**Límites municipales (CNIG)** → `data/bronze/cnig/`

En el [Centro de Descargas del CNIG](https://centrodedescargas.cnig.es/CentroDescargas/), dentro de *Límites municipales, provinciales y autonómicos*, descarga *Límites y Unidades Administrativas Actuales* en formato SHAPEFILE y guarda el ZIP sin descomprimir. No se incluye en el repositorio porque pesa 156 MB.

**Cómo se obtuvieron los ficheros incluidos.** Los incendios salen del [buscador de la EGIF](https://servicio.mapa.gob.es/incendios/Search/Publico), filtrando por Galicia y exportando en XML (Pif/Monte) los capítulos *Localización*, *Tiempos*, *Causas*, *Pérdidas* y *Condiciones de Peligro*. Como el buscador no exporta los 264.000 incendios de una vez, se descargaron en 14 tramos de años, cada uno en su subcarpeta (`1968_1972`, …, `2023`). La lista de municipios es el *Fichero completo* de [Relación de municipios y sus códigos](https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736177031&menu=ultiDatos&idp=1254734710990) del INE a 1 de enero de 2026.

## Ejecución

Los scripts se ejecutan en orden desde la raíz del proyecto:

| Script | Qué hace |
|---|---|
| `01_bronze_egif.py` | Comprueba que la descarga de la EGIF está completa y sin duplicados |
| `02_bronze_aemet.py` | Descarga el inventario de estaciones y los datos diarios de AEMET (1995–2023) |
| `03_bronze_padron.py` | Descarga el padrón por concello y edad del INE |
| `04_silver_egif.py` | Limpia los incendios y unifica los códigos de concello |
| `05_silver_aemet.py` | Limpia la meteorología y prepara las estaciones |
| `06_silver_concellos.py` | Población, envejecimiento, superficie, densidad y punto central de cada concello |
| `07_gold.py` | Construye la tabla final y la muestra |

```
python src/01_bronze_egif.py
python src/02_bronze_aemet.py
...
python src/07_gold.py
```

La descarga de AEMET tarda un rato; si se interrumpe, al volver a ejecutar el script continúa donde se quedó.

## Resultado

`data/gold/concello_dia.parquet`: una fila por concello y día entre 2009 y 2023 (1.714.614 filas), con la variable objetivo `incendio`, la meteorología de la estación más cercana, variables de sequedad, el historial de incendios del concello, su perfil demográfico y el calendario. El detalle de cada columna y de las decisiones de limpieza está en [docs/entregas/02_datos_y_preparacion.md](docs/entregas/02_datos_y_preparacion.md).

## Fuentes

Datos de la Estadística General de Incendios Forestales (MITECO), AEMET OpenData, Instituto Nacional de Estadística y Centro Nacional de Información Geográfica, utilizados con fines académicos y citando su origen.
