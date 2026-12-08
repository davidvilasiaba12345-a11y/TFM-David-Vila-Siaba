# PIROGAL

Priorización del riesgo de incendio forestal por concello en Galicia. Trabajo Fin de Máster en Data Science e IA.

Galicia concentra la mitad de los incendios forestales de España en apenas el 6% de su territorio. PIROGAL combina el historial de incendios, la meteorología diaria y el perfil demográfico de cada concello para estimar qué concellos tienen más riesgo cada día, de forma que la prevención pueda priorizar unos recursos que siempre son limitados.

## Estructura

```
data/
  bronze/    datos tal como llegan de cada fuente (solo se suben la EGIF y la lista del INE)
  silver/    una tabla limpia por fuente (no se sube)
  gold/      tabla final concello x día (no se sube)
  predicciones/  predicciones de 2022-2023 y límites de los concellos para el frontal (se suben)
  sample/    muestra del Gold: un concello durante 2017
docs/entregas/   documentos de cada entrega
docs/img/        imágenes enlazadas desde los documentos (mapa, gráfico y mockup)
docs/mockup/     fuente HTML y CSS del mockup de la pantalla principal
frontal/         informe de Power BI del MVP (pirogal.pbix)
modelos/         parámetros del modelo elegidos con optuna y umbrales del nivel del día
notebooks/       experimentos de Machine Learning
src/             scripts del flujo de datos, numerados en orden de ejecución
```

## Puesta en marcha

Requiere Python 3.11 o superior.

```
pip install -r requirements.txt
```

Para descargar los datos de AEMET hace falta una clave gratuita de [AEMET OpenData](https://opendata.aemet.es/centrodedescargas/altaUsuario). Copia `.env.example` como `.env` y pega en él tu clave.

## Descarga de los datos

AEMET y el padrón del INE se descargan solos al ejecutar los scripts. Los incendios de la EGIF y la lista de municipios del INE ya vienen incluidos en el repositorio (pesan unos 23 MB y no cambian). Solo hay que descargar a mano los límites municipales:

**Límites municipales (CNIG)** → `data/bronze/cnig/`

En el [Centro de Descargas del CNIG](https://centrodedescargas.cnig.es/CentroDescargas/), dentro de *Límites municipales, provinciales y autonómicos*, descarga *Límites y Unidades Administrativas Actuales* en formato SHAPEFILE y guarda el ZIP sin descomprimir. No se incluye en el repositorio porque pesa 157 MB.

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
| `08_predicciones.py` | Entrena el modelo final y genera las predicciones de 2022–2023 y los límites de los concellos para el mapa |

```
python src/01_bronze_egif.py
python src/02_bronze_aemet.py
...
python src/07_gold.py
```

La descarga de AEMET tarda entre media hora y una hora; si se interrumpe, al volver a ejecutar el script continúa donde se quedó.

Después, los experimentos de Machine Learning están en `notebooks/03_machine_learning.ipynb`, que se ejecuta desde la carpeta `notebooks/`. Usa los parámetros guardados en `modelos/parametros_lightgbm.json`; para repetir la búsqueda con optuna (entre 10 y 30 minutos), basta con poner `EJECUTAR_OPTUNA = True` en la primera sección. Conviene cerrar el notebook antes de ejecutar `07_gold.py` o `08_predicciones.py`, porque necesitan bastante memoria.

`08_predicciones.py` se ejecuta después del notebook, porque lee de `modelos/` los parámetros de LightGBM y los umbrales del nivel del día que el notebook guarda. Escribe en `data/predicciones/` el fichero que lee el frontal (`predicciones_test.csv`, una fila por concello y día de 2022–2023) y los límites de los concellos (`concellos.geojson`). El mapa de Power BI usa una versión simplificada en TopoJSON (`concellos_topo.json`), obtenida con [mapshaper](https://mapshaper.org) al importar el GeoJSON, simplificar al 10% conservando todos los concellos y exportar en formato TopoJSON.

## Frontal (MVP)

El frontal es un informe de Power BI, `frontal/pirogal.pbix`, que se abre con [Power BI Desktop](https://www.microsoft.com/es-es/power-platform/products/power-bi/desktop) (Windows). Los datos van guardados dentro del fichero, así que se puede ver sin ejecutar nada.

Se ha hecho con **Power BI Desktop 2.160.1151.0 (noviembre de 2026)**. Conviene abrirlo con esa versión o una posterior: el fichero usa el formato de informe más reciente de Power BI y la tarjeta nueva con varios valores, y una versión anterior puede no abrirlo o mostrar mal algunos objetos. Power BI Desktop es gratuito y la última versión se instala desde Microsoft Store. El mapa usa el visual *Mapa de formas*; si no aparece, hay que activarlo en **Archivo → Opciones y configuración → Opciones → Características en versión preliminar**.

- **Principal:** la pantalla diseñada en la entrega 4. Se elige el día en el lateral (se puede escribir la fecha en el buscador, por ejemplo `14/08/2022`) y se ven el nivel de riesgo de Galicia, el mapa de los 313 concellos por nivel, los 31 concellos de nivel alto con su cambio respecto a la predicción del día anterior, la evolución del riesgo en los últimos 30 días y el detalle del concello elegido en *Buscar concello*.
- **Comprobación:** para el día elegido, qué concellos ardieron realmente y en qué posición los tenía el modelo, y la captura del nivel alto en todo el test (27,7%). Usa datos que no se conocen a las 8:00 del día anterior, así que sirve para evaluar el modelo, no para decidir.

Para actualizar los datos después de volver a ejecutar `08_predicciones.py`, basta con **Inicio → Actualizar**. Si el proyecto está en otra carpeta, primero hay que indicar la nueva ruta del CSV en **Transformar datos → Configuración de origen de datos**. El CSV usa el punto como separador decimal, así que el informe tiene la configuración regional de importación en inglés (Estados Unidos).

## Resultados

**Datos (entrega 2).** `data/gold/concello_dia.parquet`: una fila por concello y día entre 2009 y 2023 (1.714.614 filas y 48 columnas), con la variable objetivo `incendio`. La predicción del día D se emite a las 8:00 del día anterior, así que cada fila solo usa datos ya publicados a esa hora: la meteorología y la sequedad de cinco días antes (con la estación usada y su distancia), el historial de incendios publicado (hasta tres años antes), el último padrón publicado y el calendario. El detalle está en [docs/entregas/02_datos_y_preparacion.md](docs/entregas/02_datos_y_preparacion.md).

**Modelo (entrega 3).** Se comparan un baseline (la tasa histórica publicada de cada concello en cada mes), una regresión logística y LightGBM, con una separación temporal que deja dos años de hueco entre entrenamiento y evaluación. En el test (2022–2023), LightGBM ajustado es el mejor para anticipar qué días tienen más riesgo (ROC-AUC de 0,795) y captura casi el doble de incendios de más de 100 hectáreas, mientras que el baseline ordena algo mejor los concellos dentro de cada día. Se elige LightGBM para el producto, que recibe para cada día la posición y el nivel de riesgo de cada concello y un nivel de riesgo para toda Galicia. El detalle está en [docs/entregas/03_machine_learning.md](docs/entregas/03_machine_learning.md).

**Diseño del frontal (entrega 4).** Mockup de la pantalla principal con datos reales del 14 de agosto de 2022, el día de más riesgo del test: nivel de riesgo de Galicia, mapa de los 313 concellos por nivel, tabla de concellos prioritarios con su cambio respecto al día anterior, evolución de los últimos 30 días y detalle del concello seleccionado. Los datos y las imágenes del mapa y el gráfico salen de la sección 13 del notebook. El detalle está en [docs/entregas/04_diseno_frontal_ux.md](docs/entregas/04_diseno_frontal_ux.md).

**MVP (entrega final).** El script `08_predicciones.py` genera las predicciones de los 730 días del test con el modelo elegido y el informe de Power BI las presenta siguiendo el mockup. El informe reproduce las cifras del notebook (por ejemplo, la captura del 27,7%), lo que comprueba que la salida del modelo llega intacta al frontal. Como mejoras futuras quedan la ejecución diaria con datos reales de AEMET, el nombre y la posición del concello al pasar el ratón por el mapa (el visual de mapa de formas de Power BI no los muestra) y una versión para móvil.

## Fuentes

Datos reutilizados según las condiciones de cada fuente:

- **Incendios:** Estadística General de Incendios Forestales, Ministerio para la Transición Ecológica y el Reto Demográfico ([aviso legal](https://www.miteco.gob.es/es/atencion-al-ciudadano/aviso-legal.html)).
- **Meteorología:** Fuente: AEMET. Elaboración propia a partir de los valores climatológicos diarios de AEMET OpenData ([nota legal](https://www.aemet.es/es/nota_legal)).
- **Población y municipios:** Elaboración propia con datos extraídos del sitio web del INE: www.ine.es ([aviso legal](https://ine.es/dyngs/AYU/es/index.htm?cid=125), CC BY 4.0).
- **Límites municipales:** Centro Nacional de Información Geográfica, Instituto Geográfico Nacional ([política de datos](https://www.ign.es/web/politica-datos), licencia compatible con CC BY 4.0).

Ninguna de estas instituciones participa en este trabajo ni lo respalda.
