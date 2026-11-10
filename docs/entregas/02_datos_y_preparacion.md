# Entrega 2 — Datos y preparación

Proyecto: **PIROGAL**, priorización del riesgo de incendio forestal por concello en Galicia.

## 1. Qué datos necesita el producto

PIROGAL tiene que responder a una pregunta concreta: dado un concello y un día, ¿qué probabilidad hay de que se declare un incendio forestal? Por eso la observación que voy a usar es **un concello en un día** (313 concellos × cada día del periodo). Cada fila dirá si ese día hubo o no incendio en ese concello y en qué condiciones se dio.

Lo imprescindible son tres bloques de información:

- **Historial de incendios**: qué incendios hubo, en qué concello, cuándo, cuántas hectáreas ardieron y por qué causa. Es lo que quiero predecir y a la vez la memoria del territorio, porque hay concellos que arden una y otra vez.
- **Meteorología diaria**: temperatura, precipitación, viento y humedad cuando la estación los registra. Es lo que ya se usa hoy en prevención, así que sirve también como punto de comparación.
- **Perfil socioeconómico del concello**: población, densidad y porcentaje de población mayor, para recoger la parte estructural del riesgo (despoblación, envejecimiento, abandono del monte).

Como deseable, y solo si me da tiempo, dejo la vegetación o uso del suelo y los focos de calor detectados por satélite.

En cuanto a granularidad e histórico, necesito datos diarios y por concello, y no todos los años sirven para lo mismo. La EGIF tiene incendios desde **1968 hasta 2023**, el último año publicado, y descargo la serie completa. Toda ella se usa en el análisis exploratorio (cómo ha evolucionado el fuego en Galicia en más de cincuenta años, qué concellos arden de forma recurrente, cómo han cambiado las causas) y para calcular el historial de incendios de cada concello. El dataset del modelo, en cambio, cubre solo **2009–2023**. Al revisar los datos vi que antes de 2009 no tenía sentido: entre 1968 y 1982 los partes no indican el concello, el padrón anual por concello empieza en 1996 y, sobre todo, la humedad relativa, que es de las variables que más influyen en el riesgo de incendio, apenas se medía. Hasta 2008 solo entre el 18% y el 30% de los registros diarios de AEMET en Galicia traen la humedad mínima, y a partir de 2009 la traen más del 87%. Ese mismo año la red de estaciones con datos se estabiliza en torno a 52–55, frente a las 25–30 de los años noventa. Hay además un motivo de fondo: el número de incendios en Galicia ha caído muchísimo (de más de 15.000 en 1995 a menos de 1.000 en 2023), y entrenar con los años noventa haría que el modelo sobrestimase el riesgo actual. Con 15 años y unos 39.000 incendios hay suficiente para entrenar con los primeros años y validar con los más recientes.

## 2. Fuentes reales y viabilidad

| Dato | Fuente | Cómo se accede |
|---|---|---|
| Incendios | Estadística General de Incendios Forestales (EGIF), MITECO | Buscador web de la EGIF, exportando en XML por tramos de años (14 tramos de 1968 a 2023). Existe además una copia consolidada publicada por Civio (datos.civio.es) |
| Meteorología | AEMET OpenData | API REST con clave gratuita: inventario de estaciones y valores climatológicos diarios de todas las estaciones, en tramos de 15 días |
| Población | INE, Estadística del Padrón Continuo | Descarga directa en CSV de la tabla "Población por sexo, municipios y edad (grupos quinquenales)" de cada provincia, sin clave |
| Lista de municipios | INE, Relación de municipios y sus códigos | Fichero Excel con los códigos oficiales a 1 de enero de 2026, que sirve de referencia para cruzar el resto de fuentes |
| Límites municipales | CNIG (Centro de Descargas) | Descarga manual de "Límites y Unidades Administrativas Actuales" en formato shapefile, del que se usan los polígonos municipales |

**EGIF.** Es la fuente principal. Recoge un parte por cada incendio, con más de 150 campos, entre ellos la localización (coordenadas, concello y provincia), la causa, los tiempos de control y extinción y la superficie quemada. La serie histórica empieza en 1968, así que el periodo que me interesa está cubierto de sobra. En cuanto a estabilidad, es la estadística oficial del Estado y lleva más de cincuenta años publicándose, por lo que no espero que desaparezca. Su punto débil es la actualización: los datos se publican con unos dos años de retraso y el último año disponible es 2023. Para entrenar un modelo no es un problema, pero sí limita su uso en tiempo real.

**AEMET.** La clave se pide por correo, es gratuita y tiene una validez de tres meses, así que hay que renovarla si se vuelve a descargar pasado ese tiempo; quien quiera reproducir el flujo necesita pedir su propia clave. Hay un límite de peticiones por minuto y, si se supera, responde con un error 429, así que el script de descarga hace una pausa entre peticiones y reintenta las que reciben ese error. Los datos diarios se publican con unos cuatro días de retraso. Al pedir todas las estaciones a la vez, la API admite como máximo 15 días por petición, así que la descarga se hace en 707 tramos de 1995 a 2023 (un año antes del Gold, para poder calcular variables que miran hacia atrás, como la lluvia acumulada). De cada tramo se guardan solo los registros de las provincias gallegas, sin modificar ningún valor. En Galicia hay 58 estaciones en el inventario y, como no todas miden todas las variables (el viento, por ejemplo, solo lo mide la mitad), a cada concello se le asigna la estación más cercana que tenga datos de cada variable. Es un servicio oficial que lleva años funcionando de forma estable, aunque de vez en cuando tiene caídas puntuales, por eso la descarga se puede reanudar: si se corta, al volver a ejecutar el script se salta los tramos ya guardados.

**Padrón (INE).** En un primer momento pensaba usar el IGE, pero el INE publica para cada provincia una tabla con la población por concello, año y grupo de edad de cinco años, que se descarga en CSV desde una dirección fija que solo cambia por el identificador de la tabla (33770 para A Coruña, 33836 para Lugo, 33866 para Ourense y 33884 para Pontevedra). Eso permite automatizar la descarga en un script, y además los códigos de concello son los mismos que los de la lista oficial de municipios del INE que uso para cruzar el resto de fuentes. La serie va de 2003 a 2022, el último año publicado de esta estadística; para 2023 tomo los valores de 2022, ya que la población y el envejecimiento de un concello apenas cambian de un año a otro, y lo dejo indicado en una columna (`anio_dato`).

**CNIG.** Los límites municipales sirven para tres cosas: calcular la posición central de cada concello y, con ella, la distancia a cada estación meteorológica; calcular su superficie, necesaria para la densidad de población, y dibujar mapas por concello en el análisis. Es un fichero que apenas cambia y solo se descarga una vez.

**Si una fuente clave fallase.** Para los incendios tengo dos salidas: la copia de Civio, que ya reúne la EGIF de 1968 a 2023, o los focos de calor detectados por satélite (EFFIS o NASA FIRMS), aunque habría que reformular parte del problema. Para la meteorología, la alternativa más natural es MeteoGalicia, que cubre mejor el territorio gallego, o un reanálisis como ERA5 si prefiero datos en malla en lugar de estaciones. Para la población, el IGE publica las mismas cifras del padrón que el INE.

## 3. Uso, privacidad y datos personales

Todas las fuentes son de organismos públicos y de uso gratuito, aunque las condiciones no son idénticas:

- **EGIF**: la página del MITECO no indica una licencia concreta. Se trata de información pública que cualquiera puede descargar del buscador, así que incluyo en el repositorio los ficheros originales comprimidos (unos 23 MB) citando siempre la fuente, para que no haya que repetir la descarga manual por tramos.
- **AEMET**: uso libre y gratuito según su nota legal, que no permite emplear ni copiar los datos para fines distintos de aquel para el que se obtuvieron. Mi uso es académico y de análisis, así que no subo sus datos al repositorio: el script de descarga permite obtenerlos de nuevo con una clave propia.
- **INE**: datos de libre reutilización citando la fuente.
- **CNIG**: datos geográficos de libre uso citando la fuente.

No necesito datos personales. Los partes de incendio describen siniestros, no personas, y no me hace falta ninguno de sus campos de texto libre ni de los que pudieran identificar a alguien. La minimización la aplico desde la propia descarga, exportando solo cinco de los capítulos del parte, y después en la capa Silver, donde me quedo solo con las columnas necesarias (fecha, concello, causa, superficie, tiempos y coordenadas) y descarto el resto, incluida la motivación de los incendios intencionados. El resultado final trabaja con concellos y días, nunca con individuos. Con el padrón hago lo mismo: la tabla del INE viene desglosada por sexo, pero me quedo solo con la población total de cada grupo de edad, porque el sexo no aporta nada a la pregunta que quiere responder el producto.

## 4. Del dato bruto al dato utilizable

El flujo es pequeño y se puede repetir de principio a fin con siete scripts numerados en el orden en que se ejecutan. Cada uno incluye comprobaciones (`assert`) que detienen el proceso si algo no cuadra: incendios duplicados, concellos que no son los 313 oficiales o incendios que se pierden al construir el Gold.

| Capa | Qué contiene | Qué se hace |
|---|---|---|
| **Bronze / Raw** | Los ficheros tal como llegan: ZIP con los XML de la EGIF, JSON de AEMET, CSV del padrón, lista de municipios del INE y shapefile del CNIG | AEMET y el padrón se descargan con un script. La EGIF y la lista del INE se descargaron a mano y se incluyen en el repositorio, y los límites del CNIG se descargan a mano siguiendo las instrucciones del README. Todo se guarda sin modificar, y un script comprueba que la descarga de la EGIF está completa. Es la única capa que depende de las fuentes externas |
| **Silver** | Una tabla limpia por fuente | Se convierten tipos y fechas, se unifican los códigos de concello entre fuentes, se revisan duplicados, nulos y valores extremos y se seleccionan solo las columnas necesarias |
| **Gold** | La tabla que usará el modelo | Una fila por concello y día, con el resultado del día y las variables explicativas |

En la capa Silver aparecieron varios problemas concretos que conviene dejar por escrito:

- **Fusiones de concellos.** Dentro del periodo hubo dos fusiones: Oza dos Ríos y Cesuras se unieron en Oza-Cesuras en 2013, y Cerdedo y Cotobade en Cerdedo-Cotobade en 2016. Comparando los códigos de la EGIF con la lista oficial del INE, los de Oza dos Ríos y Cesuras (`15063` y `15026`) desaparecen en 2013, mientras que la EGIF **siguió usando los códigos antiguos de Cerdedo y Cotobade (`36011` y `36012`) hasta 2023**. Si no se corrigiera, Cerdedo-Cotobade aparecería sin un solo incendio desde 2016, cuando entre los dos códigos suman más de 3.000. Los cuatro códigos antiguos se reasignan al concello actual (`15902` y `36902`), y así todas las fuentes hablan de los mismos 313 concellos. En el padrón se aplican las mismas equivalencias, sumando los habitantes de los dos concellos antiguos en los años anteriores a la fusión.
- **Incendios sin concello válido.** Entre 1968 y 1982 ningún parte indica el concello, y hay 136 incendios con códigos especiales (`15999`, `27999`, `32998`, `32999` y `36998`) que no corresponden a ningún concello. No se borran: se marcan con una columna `concello_valido` y siguen sirviendo para el análisis histórico, pero no entran en el Gold.
- **Otras inconsistencias.** Las etiquetas vacías del XML llegan como texto vacío y no como valor nulo, lo que escondía, por ejemplo, que la hora de control falta en el 40% de los partes. La descarga por tramos incluyó además 4 incendios iniciados en Castilla y León que afectaron a Galicia, y que se eliminan. Las coordenadas solo existen desde 1999, así que el cruce se hace siempre por el código de concello y no por posición.
- **Meteorología.** Los valores de AEMET llegan como texto y con coma decimal, y la precipitación puede traer códigos como `Ip` (inapreciable) en lugar de un número; se convierten a valores numéricos. Las coordenadas de las estaciones vienen en grados, minutos y segundos (`424607N`) y se pasan a grados decimales para calcular distancias a cada concello. Antes de borrar valores extremos los investigué: las rachas de más de 200 km/h coinciden con el ciclón Klaus (enero de 2009) y otros temporales, y las humedades mínimas por debajo del 10% aparecen a la vez en muchas estaciones en días concretos (por ejemplo, el 27 de marzo de 2019), lo que indica episodios secos reales y no fallos de sensor, así que se mantienen. Lo mismo ocurre con la lluvia acumulada de hasta 1.383 mm en 30 días que registró una estación de A Coruña en noviembre de 2023: otras cinco estaciones pasaron de 1.000 mm en esas mismas fechas y la mediana gallega fue de 538 mm, así que fue un episodio de lluvias excepcional y no un error.
- **Concellos.** Los polígonos del CNIG vienen en grados (ETRS89, EPSG:4258), donde no se pueden medir superficies, así que se transforman al sistema oficial en metros para Galicia (ETRS89 / UTM 29N, EPSG:25829). De ahí salen la superficie de cada concello (la suma da 29.577 km², prácticamente la cifra oficial), la densidad de población y su punto central. En Barbadás, que tiene forma de U, el centro geométrico cae fuera del propio concello, así que se sustituye por un punto garantizado dentro del polígono. El resultado son dos tablas: una por concello y año (población, envejecimiento, densidad) y otra por concello con su geometría.

**Qué significa una fila del Gold.** El fichero `data/gold/concello_dia.parquet` tiene **una fila por concello y día entre 2009 y 2023**: 313 concellos × 5.478 días = 1.714.614 filas, sin duplicados. La rejilla incluye todos los días, también los que no hubo incendio, porque el modelo tiene que aprender de ambos. Sus columnas son:

| Bloque | Columnas | Qué significan |
|---|---|---|
| Identificación | `cod_ine`, `fecha`, `anio` | Concello (código INE) y día |
| **Variable objetivo** | `incendio` | 1 si ese día hubo al menos un incendio en el concello, 0 si no |
| Solo para análisis | `n_incendios`, `superficie_quemada` | Número de incendios y hectáreas quemadas ese día. No se usan como predictoras, porque solo se conocen una vez ocurrido el incendio |
| Meteorología del día | `tmax`, `tmin`, `tmed`, `prec`, `velmedia`, `racha`, `hrMedia`, `hrMin` | Temperaturas (°C), lluvia (mm), viento medio y racha (m/s) y humedad media y mínima (%) |
| Sequedad | `prec_7d`, `prec_30d`, `dias_sin_lluvia` | Lluvia acumulada en los 7 y 30 días anteriores y días seguidos sin lluvia apreciable (≥ 1 mm) hasta el día anterior |
| Historial del concello | `incendios_365d`, `incendios_5a` | Días con incendio en el concello en el año y en los 5 años anteriores, sin contar el propio día |
| Perfil del concello | `poblacion`, `pct_mayores_65`, `densidad` | Habitantes, porcentaje de mayores de 65 años y habitantes por km² en ese año |
| Calendario | `mes`, `dia_semana`, `fin_de_semana`, `dia_del_anio` | Momento del año y de la semana |

La meteorología de cada concello se toma, para cada variable y día, de **la estación más cercana que tenga ese dato ese día**, buscando entre sus 10 estaciones más próximas. Así quedan prácticamente sin huecos todas las variables (solo faltan 124 valores sueltos de viento, humedad y lluvia en 1,7 millones de filas). La estación usada está de media a unos 11 km del centro del concello para temperatura, lluvia y humedad, y a unos 17 km para el viento, que solo mide la mitad de las estaciones. Todas las variables que miran hacia atrás (sequedad e historial) se calculan **solo con días anteriores**, para que el modelo no use información que no tendría disponible ese día. Por eso la meteorología se prepara desde 2008 y el historial desde 1983, aunque esos años no aparezcan como filas.

La clase positiva es muy minoritaria: hay incendio en 32.815 filas, el **1,91%**, y habrá que tenerlo en cuenta al entrenar y evaluar. Un primer vistazo ya muestra el peso del factor humano: los sábados y domingos hay incendio en torno al 2,0% de los días, frente al 1,8–1,9% entre semana. El Gold se usará en la fase de Machine Learning para entrenar y comparar modelos interpretables, separando los datos por tiempo (años anteriores para entrenar, los más recientes para validar).

La estructura prevista del repositorio, con el código numerado en el orden en que se ejecuta:

```
data/
  bronze/    (solo se suben la EGIF y la lista de municipios del INE, el resto se regenera con los scripts o se descarga a mano)
  silver/    (no se sube)
  gold/      (no se sube)
  sample/    (muestra del Gold: el concello con más días de incendio en 2017, 365 filas en CSV)
src/
  01_bronze_egif.py
  02_bronze_aemet.py
  03_bronze_padron.py
  04_silver_egif.py
  05_silver_aemet.py
  06_silver_concellos.py
  07_gold.py
.env.example      (plantilla para la clave de AEMET)
.gitignore        (excluye los datos salvo la EGIF, la lista del INE y la muestra, y el .env)
requirements.txt  (librerías con sus versiones exactas)
README.md         (instrucciones de descarga y ejecución)
```

Para reproducir el flujo basta con instalar las dependencias de `requirements.txt`, copiar `.env.example` a `.env` con la clave de AEMET, descargar los límites del CNIG como indica el README y ejecutar los scripts de `src/` en orden.

## 5. Riesgos y limitaciones

El dato que más me falta son los **últimos años**: la EGIF llega solo hasta 2023, de modo que 2024, 2025 y 2026 no entran y el modelo no podrá validarse con ellos; como mejora futura, los focos de satélite de NASA FIRMS podrían servir de referencia aproximada para esos años. Además, los partes de 2016 a 2023 son todavía provisionales (el MITECO no ha cerrado su revisión), y son precisamente los años que se usarán para validar el modelo. Solo se registran los incendios que llegan a notificarse, por lo que los conatos pequeños pueden estar infrarrepresentados, y la causa suele ser presunta y no confirmada, así que la tomaré con cautela. En la meteorología, asignar a cada concello la estación más cercana introduce error en los concellos alejados de una estación: la media es de 11 km, pero el concello peor cubierto tiene la suya a casi 38 km, y algunos días sueltos hubo que tomar el dato de estaciones a más de 50 km porque las cercanas no midieron. Además, como los incendios son un suceso poco frecuente, la clase "hay incendio" es muy minoritaria (1,91% de las filas) y habrá que tenerlo en cuenta al evaluar. Si la EGIF o AEMET dejaran de estar disponibles, pasaría a la copia de Civio y a MeteoGalicia o ERA5 respectivamente, y como la capa Bronze está separada del resto del flujo, el cambio afectaría solo a los scripts de descarga y a la limpieza de esa fuente.
