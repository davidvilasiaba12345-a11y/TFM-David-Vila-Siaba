# Entrega 3 — Machine Learning

Proyecto: **PIROGAL**, priorización del riesgo de incendio forestal por concello en Galicia.

Los experimentos están en `notebooks/03_machine_learning.ipynb` y parten del Gold de la entrega 2 (`data/gold/concello_dia.parquet`).

## 1. Qué problema resuelve el modelo

Cada día de campaña, el servicio de prevención y defensa contra incendios forestales de la Xunta decide dónde reforzar la vigilancia y dónde situar los medios del día siguiente, con brigadas, patrullas y medios aéreos siempre limitados. Hoy esa decisión se apoya sobre todo en índices meteorológicos generales, que no distinguen bien entre un concello que arde casi todos los años y otro que rara vez lo hace.

PIROGAL necesita Machine Learning para **ordenar los 313 concellos de Galicia según su riesgo de incendio para el día siguiente**, combinando el historial de cada territorio, la meteorología y su perfil demográfico. La predicción para el día D se emite a las 8:00 del día anterior, que es cuando se planifica el despliegue.

- **Quién lo usa:** los técnicos del servicio de prevención (Consellería do Medio Rural) que planifican la vigilancia diaria.
- **Qué decisión permite:** concentrar la vigilancia y el pre-posicionamiento de medios en los concellos de más riesgo de cada día, y saber qué días van a ser peores en toda Galicia para reforzar medios o activar alertas.
- **Tipo de problema:** clasificación binaria (¿habrá al menos un incendio en este concello este día?), usada en la práctica como un problema de **priorización**: lo que importa es ordenar bien los concellos, más que el valor exacto de la probabilidad.

## 2. Datos de entrada y salida

Cada fila del Gold es un concello en un día entre 2009 y 2023 (1.714.614 filas). La **variable objetivo** es `incendio`: 1 si ese día hubo al menos un incendio en el concello y 0 si no. Solo el 1,9% de las filas son positivas, y ese porcentaje baja del 2,5% en 2009–2017 a en torno al 1% en 2020–2023.

Las **variables de entrada** son 21, todas disponibles a las 8:00 del día anterior:

| Bloque | Variables |
|---|---|
| Meteorología del último día publicado (D-5) | `tmax_ult`, `tmin_ult`, `tmed_ult`, `prec_ult`, `velmedia_ult`, `racha_ult`, `hrMedia_ult`, `hrMin_ult` |
| Sequedad acumulada hasta D-5 | `prec_7d_ult`, `prec_30d_ult`, `dias_sin_lluvia_ult` |
| Historial de incendios publicado | `incendios_ultimo_anio_publicado`, `incendios_5a_publicados`, `incendios_mes_10a_publicados` |
| Perfil del concello (último padrón publicado) | `poblacion`, `pct_mayores_65`, `densidad` |
| Calendario del día que se predice | `mes`, `dia_semana`, `fin_de_semana`, `dia_del_anio` |

Para esta entrega añadí al Gold la variable `incendios_mes_10a_publicados`: la media de días con incendio de cada concello en ese mes durante los 10 últimos años publicados. También añadí el nombre del concello, que no se usa como variable pero el producto necesita para mostrar la salida.

**Riesgos de fuga de información y cómo los controlo.** Es el punto más delicado del problema, porque es muy fácil usar sin querer información que no se tendría al predecir:

- **Meteorología del propio día:** no se usa. AEMET publica los datos diarios con unos 4 días de retraso, así que la meteorología disponible es la de D-5 (resuelto en la entrega 2).
- **Historial reciente:** los incendios se publican con unos tres años de retraso, así que el historial solo cuenta años ya publicados.
- **Columnas que se conocen después del incendio:** `n_incendios` y `superficie_quemada` están en el Gold, pero no se usan como entrada. Solo sirven para el análisis de errores.
- **Etiquetas de entrenamiento:** el mismo retraso afecta a los incendios con los que se entrena. Un modelo usado en 2020 no podría haberse entrenado con 2018 y 2019, porque todavía no estaban publicados. Por eso se deja un **hueco de dos años** entre entrenamiento y evaluación (apartado 4).
- **Baseline:** en una primera versión, el baseline calculaba la tasa histórica con todos los años de entrenamiento, incluidos los dos últimos no publicados, y salía favorecido. Lo corregí para que use solo años publicados.
- **Transformaciones:** las medianas para rellenar huecos, el escalado y los umbrales de los niveles de riesgo se calculan siempre con datos anteriores al periodo evaluado.

Quedan fuera también `anio`, que llevaría al modelo a aprender una tendencia que no sabría aplicar a años futuros, y `cod_ine`, que es solo un identificador.

**Sesgos y calidad.**
- El número de incendios ha caído mucho, así que los modelos aprenden con años en los que ardía más y sus puntuaciones salen infladas.
- Los partes de 2016 a 2023 son todavía provisionales, y son precisamente los años de validación y test.
- La meteorología procede de unas 55 estaciones, a 11 km de media de cada concello, así que concellos vecinos comparten casi los mismos valores.
- Los huecos son mínimos (unas decenas de valores en más de un millón de filas): LightGBM los admite y en la regresión logística se rellenan con la mediana de entrenamiento.

## 3. Baseline y selección de modelos

| Enfoque | Por qué |
|---|---|
| **Baseline: tasa histórica publicada** por concello y mes (`incendios_mes_10a_publicados`) | Regla sencilla y sin entrenamiento: "arden los concellos que siempre arden, en los meses en que siempre arden". Recoge las dos pautas más fuertes del problema, el territorio y la estación, y se podría aplicar tal cual |
| **Regresión logística** | Modelo lineal e interpretable, cuyos coeficientes permiten ver qué variables suben o bajan el riesgo. Mes y día de la semana codificados con one-hot, logaritmo de población y densidad, escalado y `class_weight="balanced"` |
| **LightGBM** | Árboles por *boosting*: capta relaciones no lineales e interacciones (por ejemplo, que la sequedad pese más en verano o en unos concellos que en otros) y admite datos ausentes. Se ajustó con optuna (20 intentos), optimizando directamente la métrica del producto |

No busqué algoritmos más complejos: con la información disponible al predecir, el límite está en los datos más que en el modelo, y la propia comparación lo confirma.

## 4. Validación y evaluación

**Separación temporal con hueco de publicación.** Los datos se separan por años, nunca al azar: días consecutivos de un mismo concello se parecen mucho, y una separación aleatoria dejaría al modelo ver casi lo mismo que luego tiene que predecir. Además, entre entrenamiento y evaluación quedan dos años sin usar, que son los que todavía no estarían publicados:

| Uso | Entrenamiento | Hueco | Evaluación |
|---|---|---|---|
| Comparar y ajustar modelos | 2009–2017 | 2018–2019 | Validación: 2020–2021 |
| Evaluación final | 2009–2019 | 2020–2021 | Test: 2022–2023 |

El test solo se usó una vez, al final, con los modelos ya elegidos y reentrenados con 2009–2019.

**Métricas.** Con un 1% de positivos, la exactitud no sirve: decir siempre "no hay incendio" acertaría el 99% de las veces. Uso tres métricas:

- **ROC-AUC:** probabilidad de que un día con incendio reciba más riesgo que uno sin incendio.
- **PR-AUC:** más exigente con clases desbalanceadas. Al azar valdría lo mismo que el porcentaje de positivos, en torno a 0,01.
- **Captura en el top 10%:** cada día se ordenan los 313 concellos y se toman los 31 de más riesgo. Mide qué porcentaje de los días con incendio caen en ese grupo. Es la métrica más cercana a la decisión del producto, y al azar valdría un 10%.

**Resultados en validación (2020–2021):**

| Modelo | ROC-AUC | PR-AUC | Captura top 10% |
|---|---|---|---|
| Baseline (tasa histórica publicada) | 0,777 | 0,040 | **30,7%** |
| Regresión logística | 0,805 | 0,050 | 28,5% |
| LightGBM | 0,815 | 0,050 | 28,3% |
| LightGBM ajustado | **0,819** | **0,054** | 29,8% |

**Resultados en test (2022–2023):**

| Modelo | ROC-AUC | PR-AUC | Captura top 10% |
|---|---|---|---|
| Baseline (tasa histórica publicada) | 0,761 | 0,038 | **28,8%** |
| Regresión logística | 0,782 | 0,041 | 26,8% |
| LightGBM ajustado | **0,795** | **0,043** | 27,7% |

El patrón es el mismo en validación y en test. **LightGBM es el mejor para saber *cuándo* hay riesgo**: distingue mejor los días peligrosos, con una PR-AUC cuatro veces la del azar. **El baseline sigue siendo el mejor para saber *dónde*** dentro de cada día, aunque por poco: algo más de un punto, unos 25 días con incendio de 2.408. La razón es que lo que distingue a un concello de sus vecinos es sobre todo su historia, que el baseline resume directamente, mientras que la meteorología disponible, de cinco días antes y procedente de pocas estaciones, apenas los diferencia.

**Análisis de errores (test, LightGBM ajustado frente al baseline).**

- **Tamaño del incendio:** la mayoría de los días con incendio (1.921 de 2.408) son de menos de 1 ha, y en ellos el baseline es algo mejor. En los **incendios de más de 100 ha**, LightGBM captura **casi el doble** (22,5% frente a 12,5%, 9 de 40 frente a 5 de 40). Son pocos casos, pero son los que más daño causan.
- **Estación:** los dos modelos aciertan más de enero a abril (30–45%) que de mayo a octubre (21–29%). En verano arden concellos más variados, muchos sin un historial marcado.
- **Provincia:** Ourense es la mejor cubierta (41,5% con LightGBM) y Lugo la peor (16%): sus incendios están más repartidos entre concellos sin un historial tan claro.
- **Límite de la métrica:** un modelo perfecto capturaría el 99,2% (solo 2 días tuvieron más de 31 concellos ardiendo), así que el margen de mejora es grande y no lo limitan las plazas del top.
- **Nivel diario:** la probabilidad media de LightGBM en toda Galicia sigue de cerca la actividad real (correlación de Spearman de 0,587 con el número de concellos que arden cada día, frente a 0,493 del baseline).

**Limitaciones importantes.** La principal es la información disponible al predecir: meteorología de cinco días antes e historial de hasta tres años antes. Además, las puntuaciones están infladas porque el modelo se entrenó con años con más incendios, el ajuste con optuna se hizo mirando la validación (por eso la decisión se tomó con el test) y los grandes incendios son pocos para sacar conclusiones firmes.

## 5. Decisión y uso en el producto

**Elijo LightGBM ajustado** como modelo del MVP. En el test captura algo menos que el baseline en el top 10% (27,7% frente a 28,8%), pero a cambio:

- captura casi el doble de incendios de más de 100 ha;
- anticipa mejor qué días serán peores en toda Galicia;
- es el mejor en las métricas globales;
- y es el único que reacciona a la sequedad y a la meteorología, que es lo que podrá mejorar en el uso real con la predicción de AEMET.

El baseline se mantiene como referencia para vigilar el modelo y como respaldo si este fallara. Los parámetros elegidos se guardan en `modelos/parametros_lightgbm.json`.

**¿Es suficiente para el MVP?** Sí, como herramienta de **apoyo a la priorización**: reducir la vigilancia reforzada a 31 concellos que concentran casi un tercio de los incendios de cada día, y saber qué días son de alerta, ya es útil para un servicio con medios limitados. No lo es como sistema que prediga incendios concretos.

**Salida que consumirá el frontal**, para cada día:

| Campo | Significado |
|---|---|
| `cod_ine`, `concello` | Concello |
| `puntuacion_riesgo` | Puntuación de LightGBM (0 a 1), solo para ordenar |
| `posicion` | Posición del concello en el ranking del día (1 = más riesgo, 313 = menos) |
| `nivel_concello` | *Alto* (posiciones 1–31, top 10%), *medio* (32–94) o *bajo* (resto) |
| `nivel_dia` | Nivel de riesgo del día para toda Galicia: *bajo*, *moderado*, *alto* o *muy alto*, según el riesgo medio de los 313 concellos. Umbrales: percentiles 50, 80 y 95 del riesgo medio diario en validación |

En el test, los niveles del día se corresponden con la actividad real: la media de concellos que arden pasa de 1,2 en los días de nivel bajo a 3,5, 7,6 y 11,0 en los niveles moderado, alto y muy alto.

**Cautelas para el frontal:**

- **No es una lista de concellos que van a arder**, sino de dónde conviene vigilar más. Con un 1% de positivos, la mayoría de los concellos del top no arderán ese día.
- **La puntuación no es una probabilidad literal.** Está inflada por el entrenamiento con años de más incendios, así que el frontal debe mostrar la posición y el nivel, no un porcentaje.
- **El nivel bajo no garantiza un día tranquilo:** en el test hubo días de nivel bajo con hasta 20 concellos ardiendo.
- **Concellos peor cubiertos:** sobre todo en Lugo, donde el modelo capta peor el riesgo.
