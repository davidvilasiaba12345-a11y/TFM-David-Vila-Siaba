# Entrega 2 — Datos y preparación

Proyecto: **PIROGAL**, priorización del riesgo de incendio forestal por concello en Galicia.

## 1. Qué datos necesita el producto

PIROGAL tiene que responder a una pregunta concreta: dado un concello y un día, ¿qué probabilidad hay de que se declare un incendio forestal? Por eso la observación que voy a usar es **un concello en un día** (313 concellos × cada día del periodo). Cada fila dirá si ese día hubo o no incendio en ese concello y qué información se habría tenido disponible para anticiparlo.

**Momento de la predicción.** La predicción para el día D se emite **a las 8:00 del día anterior (D-1)**, que es cuando se planifica el despliegue de vigilancia del día siguiente. Por eso cada fila solo puede usar datos que a esa hora ya estuvieran publicados, y no la meteorología observada el propio día D, que todavía no se conoce:

| Fuente | Retraso de publicación | Último dato disponible para predecir el día D |
|---|---|---|
| Meteorología (AEMET, valores climatológicos diarios) | Unos 4 días, según la documentación de AEMET OpenData | Día **D-5** (1 día de antelación + 4 de retraso) |
| Incendios (EGIF) | Varios años: en octubre de 2026 el último año publicado era 2023 | Año completo **Y-3**, siendo Y el año de D |
| Padrón (INE) | El de 1 de enero de cada año se publica a finales de enero del año siguiente | Padrón de **Y-1**, y en enero, el de **Y-2** |

No es posible entrenar con predicciones meteorológicas, porque no hay un archivo público de las predicciones que se emitieron entre 2009 y 2023; se usan, por tanto, los últimos datos observados ya publicados. El código comprueba que ninguna fila usa meteorología posterior a D-5 ni un padrón que aún no estuviera publicado.

Lo imprescindible son tres bloques de información:

- **Historial de incendios**: qué incendios hubo, en qué concello, cuándo, cuántas hectáreas ardieron y por qué causa. Es lo que quiero predecir y a la vez la memoria del territorio, porque hay concellos que arden una y otra vez.
- **Meteorología diaria**: temperatura, precipitación, viento y humedad cuando la estación los registra. Es lo que ya se usa hoy en prevención, así que sirve también como punto de comparación.
- **Perfil socioeconómico del concello**: población, densidad y porcentaje de población mayor, para recoger la parte estructural del riesgo (despoblación, envejecimiento, abandono del monte).

Como deseable, y solo si me da tiempo, dejo la vegetación o uso del suelo y los focos de calor detectados por satélite. No hacen falta para tener una primera versión que funcione.

En cuanto a granularidad e histórico, necesito datos diarios y por concello, y no todos los años sirven para lo mismo. La EGIF tiene incendios desde **1968 hasta 2023**, el último año publicado, y descargo la serie completa. Toda ella se usa en el análisis exploratorio (cómo ha evolucionado el fuego en Galicia en más de cincuenta años, qué concellos arden de forma recurrente, cómo han cambiado las causas) y para calcular el historial de incendios de cada concello. El dataset del modelo, en cambio, cubre solo **2009–2023**. Al revisar los datos vi que antes de 2009 no tenía sentido: entre 1968 y 1982 los partes no indican el concello, el padrón anual por concello empieza en 1996 y, sobre todo, la humedad relativa, que es de las variables que más influyen en el riesgo de incendio, apenas se medía. Hasta 2008 solo entre el 18% y el 30% de los registros diarios de AEMET en Galicia traen la humedad mínima, y a partir de 2009 la traen más del 87%. Ese mismo año la red de estaciones con datos se estabiliza en torno a 52–55, frente a las 25–30 de los años noventa. Hay además un motivo de fondo: el número de incendios en Galicia ha caído muchísimo (de más de 15.000 en 1995 a menos de 1.000 en 2023), y entrenar con los años noventa haría que el modelo sobrestimase el riesgo actual. Con 15 años y unos 39.000 incendios hay suficiente para entrenar con los primeros años y validar con los más recientes.

## 2. Fuentes reales y viabilidad

| Dato | Fuente | Cómo se accede |
|---|---|---|
| Incendios | Estadística General de Incendios Forestales (EGIF), MITECO | Buscador web de la EGIF, exportando en XML por tramos de años (14 tramos de 1968 a 2023). Existe además una copia consolidada publicada por Civio (datos.civio.es) |
| Meteorología | AEMET OpenData | API REST con clave gratuita: inventario de estaciones y valores climatológicos diarios de todas las estaciones, en tramos de 15 días |
| Población | INE, Estadística del Padrón Continuo | Descarga directa en CSV de la tabla "Población por sexo, municipios y edad (grupos quinquenales)" de cada provincia, sin clave |
| Lista de municipios | INE, Relación de municipios y sus códigos | Fichero Excel con los códigos oficiales a 1 de enero de 2026, que sirve de referencia para cruzar el resto de fuentes |
| Límites municipales | CNIG (Centro de Descargas) | Descarga manual de "Límites y Unidades Administrativas Actuales" en formato shapefile, del que se usan los polígonos municipales |

**EGIF.** Es la fuente principal. Recoge un parte por cada incendio, con más de 150 campos, entre ellos la localización (coordenadas, concello y provincia), la causa, los tiempos de control y extinción y la superficie quemada. La serie histórica empieza en 1968, así que el periodo que me interesa está cubierto de sobra. En cuanto a estabilidad, es la estadística oficial del Estado y lleva más de cincuenta años publicándose, por lo que no espero que desaparezca. Su punto débil es la actualización: en octubre de 2026 el último año disponible en el buscador era 2023, y los años a partir de 2016 todavía son provisionales. Para entrenar un modelo no es un problema, pero sí obliga a que el historial de incendios que usa cada predicción sea solo el ya publicado (hasta tres años antes).

**AEMET.** La clave se pide por correo, es gratuita y tiene una validez de tres meses, así que hay que renovarla si se vuelve a descargar pasado ese tiempo; quien quiera reproducir el flujo necesita pedir su propia clave. Hay un límite de peticiones por minuto y, si se supera, responde con un error 429, así que el script de descarga hace una pausa entre peticiones y reintenta las que reciben ese error. Según las [preguntas frecuentes de AEMET OpenData](https://opendata.aemet.es/centrodedescargas/docs/FAQs220424.pdf), los valores climatológicos diarios se publican con unos 4 días de retraso, y ese retraso se aplica en el Gold (apartado 1). Al pedir todas las estaciones a la vez, la API admite como máximo 15 días por petición, así que la descarga se hace en 707 tramos de 1995 a 2023 (un año antes del Gold, para poder calcular variables que miran hacia atrás, como la lluvia acumulada). De cada tramo se guardan solo los registros de las provincias gallegas, sin modificar ningún valor. En Galicia hay 58 estaciones en el inventario y, como no todas miden todas las variables (el viento, por ejemplo, solo lo mide la mitad), a cada concello se le asigna la estación más cercana que tenga datos de cada variable. Es un servicio oficial que lleva años funcionando de forma estable, aunque de vez en cuando tiene caídas puntuales; por eso la descarga se puede reanudar: si se corta, al volver a ejecutar el script se salta los tramos ya guardados.

**Padrón (INE).** En un primer momento pensaba usar el IGE, pero el INE publica para cada provincia una tabla con la población por concello, año y grupo de edad de cinco años, que se descarga en CSV desde una dirección fija que solo cambia por el identificador de la tabla (33770 para A Coruña, 33836 para Lugo, 33866 para Ourense y 33884 para Pontevedra). Eso permite automatizar la descarga en un script, y además los códigos de concello son los mismos que los de la lista oficial de municipios del INE que uso para cruzar el resto de fuentes. La serie va de 2003 a 2022, el último año publicado de esta estadística, y uso desde 2007. Como cada padrón se publica a finales de enero del año siguiente, cada fila del Gold usa el último padrón publicado en ese momento (el del año anterior, o el de dos años antes en enero), y la columna `anio_dato` indica cuál. Así, 2023 usa el padrón real de 2022 sin necesidad de inventar datos.

**CNIG.** Los límites municipales sirven para tres cosas: calcular la posición central de cada concello y, con ella, la distancia a cada estación meteorológica; calcular su superficie, necesaria para la densidad de población, y dibujar mapas por concello en el análisis. Es un fichero que apenas cambia y solo se descarga una vez.

**Si una fuente clave fallase.** Para los incendios tengo dos salidas: la copia de Civio, que ya reúne la EGIF de 1968 a 2023, o los focos de calor detectados por satélite (EFFIS o NASA FIRMS), aunque habría que reformular parte del problema. Para la meteorología, la alternativa más natural es MeteoGalicia, que cubre mejor el territorio gallego, o un reanálisis como ERA5 si prefiero datos en malla en lugar de estaciones. Para la población, el IGE publica las mismas cifras del padrón que el INE.

## 3. Uso, privacidad y datos personales

Todas las fuentes son de organismos públicos y permiten la reutilización, cada una con sus condiciones:

| Fuente | Condiciones de reutilización | Cómo las cumplo |
|---|---|---|
| **EGIF (MITECO)** | [Aviso legal del MITECO](https://www.miteco.gob.es/es/atencion-al-ciudadano/aviso-legal.html): reutilización sin autorización expresa, citando la fuente, sin sugerir que el Ministerio participa o respalda el trabajo y conservando la fecha de actualización | Cito la EGIF como fuente con su fecha de descarga. Incluyo en el repositorio los ficheros originales comprimidos (unos 23 MB) para no repetir la descarga manual por tramos |
| **AEMET** | [Nota legal de AEMET](https://www.aemet.es/es/nota_legal): permite la reutilización **comercial y no comercial**, siempre que no se desnaturalice la información, se cite a AEMET como fuente, se indique la fecha de última actualización, no se sugiera que AEMET respalda el uso y se conserven los metadatos | Cito "Fuente: AEMET" y que los datos están elaborados a partir de sus valores climatológicos diarios. No subo sus datos al repositorio por su tamaño; el script permite descargarlos de nuevo con una clave propia |
| **INE** | [Aviso legal del INE](https://ine.es/dyngs/AYU/es/index.htm?cid=125): licencia Creative Commons Reconocimiento 4.0, que permite uso comercial y no comercial citando la fuente | Cito "Elaboración propia con datos extraídos del sitio web del INE: www.ine.es" |
| **CNIG (IGN)** | [Política de datos del IGN](https://www.ign.es/web/politica-datos): licencia de uso libre y gratuito compatible con CC BY 4.0 (Orden FOM/2807/2015), con reconocimiento del origen | Cito al CNIG/IGN como fuente de los límites municipales |

En la versión anterior de este documento indiqué que la nota legal de AEMET restringía el uso de los datos al fin para el que se obtuvieron. Era un error: esa frase aparece en la cabecera de un documento de ayuda de AEMET OpenData y se refiere a ese documento, no a las condiciones del servicio, que sí permiten la reutilización comercial y no comercial con las condiciones anteriores.

No necesito datos personales. Los partes de incendio describen siniestros, no personas, y no me hace falta ninguno de sus campos de texto libre ni de los que pudieran identificar a alguien. La minimización la aplico desde la propia descarga, exportando solo cinco de los capítulos del parte, y después en la capa Silver, donde me quedo solo con las columnas necesarias (fecha, concello, causa, superficie, tiempos y coordenadas) y descarto el resto, incluida la motivación de los incendios intencionados. El resultado final trabaja con concellos y días, nunca con individuos. Con el padrón hago lo mismo: la tabla del INE viene desglosada por sexo, pero me quedo solo con la población total de cada grupo de edad, porque el sexo no aporta nada a la pregunta que quiere responder el producto.

## 4. Del dato bruto al dato utilizable

El flujo es pequeño y se puede repetir de principio a fin con siete scripts numerados en el orden en que se ejecutan. Cada uno incluye comprobaciones (`assert`) que detienen el proceso si algo no cuadra: incendios duplicados, concellos que no son los 313 oficiales, códigos INE que no tienen 5 dígitos, incendios que se pierden al construir el Gold o filas que usan datos todavía no publicados.

| Capa | Qué contiene | Qué se hace |
|---|---|---|
| **Bronze / Raw** | Los ficheros tal como llegan: ZIP con los XML de la EGIF, JSON de AEMET, CSV del padrón, lista de municipios del INE y shapefile del CNIG | AEMET y el padrón se descargan con un script. La EGIF y la lista del INE se descargaron a mano y se incluyen en el repositorio, y los límites del CNIG se descargan a mano siguiendo las instrucciones del README. Todo se guarda sin modificar, y un script comprueba que la descarga de la EGIF está completa. Es la única capa que depende de las fuentes externas |
| **Silver** | Una tabla limpia por fuente | Se convierten tipos y fechas, se unifican los códigos de concello entre fuentes, se revisan duplicados, nulos y valores extremos y se seleccionan solo las columnas necesarias |
| **Gold** | La tabla que usará el modelo | Una fila por concello y día, con el resultado del día y las variables explicativas |

En la capa Silver aparecieron varios problemas concretos que conviene dejar por escrito:

- **Fusiones de concellos.** Dentro del periodo hubo dos fusiones: Oza dos Ríos y Cesuras se unieron en Oza-Cesuras en 2013, y Cerdedo y Cotobade en Cerdedo-Cotobade en 2016. Comparando los códigos de la EGIF con la lista oficial del INE, los de Oza dos Ríos y Cesuras (`15063` y `15026`) desaparecen en 2013, mientras que la EGIF **siguió usando los códigos antiguos de Cerdedo y Cotobade (`36011` y `36012`) hasta 2023**. Si no se corrigiera, Cerdedo-Cotobade aparecería sin un solo incendio desde 2016, cuando entre los dos códigos suman más de 3.000. Los cuatro códigos antiguos se reasignan al concello actual (`15902` y `36902`), y así todas las fuentes hablan de los mismos 313 concellos. En el padrón se aplican las mismas equivalencias, sumando los habitantes de los dos concellos antiguos en los años anteriores a la fusión.
- **Incendios sin concello válido.** Entre 1968 y 1982 ningún parte indica el concello, y hay 136 incendios con códigos especiales (`15999`, `27999`, `32998`, `32999` y `36998`) que no corresponden a ningún concello. No se borran: se marcan con una columna `concello_valido` y siguen sirviendo para el análisis histórico, pero no entran en el Gold.
- **Otras inconsistencias.** El código INE se construye a partir de la provincia y el municipio del parte. Si cualquiera de los dos faltara, pandas convertiría la columna a decimal y el código saldría como `15071.0`, de modo que ese incendio quedaría como no válido sin ningún aviso; por eso se construye con un tipo entero que admite vacíos y se comprueba que todos los códigos tienen exactamente 5 dígitos. Las etiquetas vacías del XML llegan como texto vacío y no como valor nulo, lo que escondía, por ejemplo, que la hora de control falta en el 40% de los partes. La descarga por tramos incluyó además 4 incendios iniciados en Castilla y León que afectaron a Galicia, y que se eliminan. Las coordenadas solo existen desde 1999, así que el cruce se hace siempre por el código de concello y no por posición.
- **Meteorología.** Los valores de AEMET llegan como texto y con coma decimal, y la precipitación puede traer códigos como `Ip` (inapreciable) en lugar de un número; se convierten a valores numéricos. Las coordenadas de las estaciones vienen en grados, minutos y segundos (`424607N`) y se pasan a grados decimales para calcular distancias a cada concello. Antes de borrar valores extremos los investigué: las rachas de más de 200 km/h coinciden con el ciclón Klaus (enero de 2009) y otros temporales, y las humedades mínimas por debajo del 10% aparecen a la vez en muchas estaciones en días concretos (por ejemplo, el 27 de marzo de 2019), lo que indica episodios secos reales y no fallos de sensor, así que se mantienen. Lo mismo ocurre con la lluvia acumulada de hasta 1.383 mm en 30 días que registró una estación de A Coruña en noviembre de 2023: otras cinco estaciones pasaron de 1.000 mm en esas mismas fechas y la mediana gallega fue de 538 mm, así que fue un episodio de lluvias excepcional y no un error.
- **Concellos.** Los polígonos del CNIG vienen en grados (ETRS89, EPSG:4258), donde no se pueden medir superficies, así que se transforman al sistema oficial en metros para Galicia (ETRS89 / UTM 29N, EPSG:25829). De ahí salen la superficie de cada concello (la suma da 29.577 km², prácticamente la cifra oficial), la densidad de población y su punto central. En Barbadás, que tiene forma de U, el centro geométrico cae fuera del propio concello, así que se sustituye por un punto garantizado dentro del polígono. El resultado son dos tablas: una por concello y año (población, envejecimiento, densidad) y otra por concello con su geometría.

**Qué significa una fila del Gold.** El fichero `data/gold/concello_dia.parquet` tiene **una fila por concello y día entre 2009 y 2023**: 313 concellos × 5.478 días = 1.714.614 filas, sin duplicados. La rejilla incluye todos los días, también los que no hubo incendio, porque el modelo tiene que aprender de ambos. Sus columnas son:

| Bloque | Columnas | Qué significan |
|---|---|---|
| Identificación | `cod_ine`, `concello`, `fecha`, `anio` | Concello (código INE de 5 dígitos y nombre oficial) y día que se predice (D). El nombre no es una variable del modelo: sirve para mostrar la salida en el producto |
| **Variable objetivo** | `incendio` | 1 si el día D hubo al menos un incendio en el concello, 0 si no |
| Solo para análisis | `n_incendios`, `superficie_quemada` | Número de incendios y hectáreas quemadas el día D. No se usan como predictoras, porque solo se conocen una vez ocurrido el incendio |
| Meteorología publicada | `tmax_ult`, `tmin_ult`, `tmed_ult`, `prec_ult`, `velmedia_ult`, `racha_ult`, `hrMedia_ult`, `hrMin_ult` | Meteorología del último día publicado (D-5): temperaturas (°C), lluvia (mm), viento medio y racha (m/s) y humedad media y mínima (%) |
| Sequedad publicada | `prec_7d_ult`, `prec_30d_ult`, `dias_sin_lluvia_ult` | Lluvia acumulada en los 7 y 30 días que terminan en D-5 y días seguidos sin lluvia apreciable (≥ 1 mm) hasta D-5 |
| Cobertura | `prec_7d_dias_con_dato_ult`, `prec_30d_dias_con_dato_ult` | Cuántos días de cada ventana de lluvia tienen dato, para saber si una suma esconde huecos |
| Trazabilidad meteorológica | `fecha_dato_meteo`, `est_<variable>`, `dist_<variable>` | Día del que sale la meteorología (siempre D-5) y, para cada variable, la estación de AEMET que aportó el dato y su distancia al concello (km) |
| Historial publicado | `incendios_ultimo_anio_publicado`, `incendios_5a_publicados`, `incendios_mes_10a_publicados` | Días con incendio en el concello en el último año publicado (Y-3) y en los cinco años publicados (de Y-7 a Y-3), y media de días con incendio en ese mes del año durante los 10 últimos años publicados (de Y-12 a Y-3) |
| Perfil del concello | `poblacion`, `pct_mayores_65`, `densidad`, `anio_dato` | Habitantes, porcentaje de mayores de 65 años y habitantes por km² según el último padrón publicado, y año de ese padrón |
| Calendario | `mes`, `dia_semana`, `fin_de_semana`, `dia_del_anio` | Momento del año y de la semana del día D, que sí se conoce de antemano |

La meteorología de cada concello se toma, para cada variable y día, de **la estación más cercana que tenga ese dato ese día**, buscando entre sus 10 estaciones más próximas, y se guarda qué estación se usó y a qué distancia. Así quedan prácticamente sin huecos todas las variables (solo faltan 124 valores sueltos de viento, humedad y lluvia en 1,7 millones de filas). La estación usada está de media a unos 11 km del centro del concello para temperatura, lluvia y humedad, y a unos 17 km para el viento, que solo mide la mitad de las estaciones.

Los huecos se tratan de forma explícita. En el recuento de días seguidos sin lluvia, un día sin dato de precipitación no cuenta como día seco: corta la racha, y la racha que empieza en él queda vacía hasta que vuelve a llover (en el Gold ocurre en 4 filas). En las sumas de lluvia de 7 y 30 días, que ignoran los días sin dato, las columnas de cobertura indican cuántos días de la ventana lo tenían.

Todas las variables se calculan primero para el día en que se miden y después se desplazan a la fecha en que ya estarían publicadas: la meteorología, cinco días; el historial de incendios, tres años, y el padrón, uno o dos años. Por eso la meteorología se prepara desde 2008, el historial desde 1983 y el padrón desde 2007, aunque esos años no aparezcan como filas. El Gold tiene 48 columnas: durante la entrega 3 se añadieron la tasa histórica de cada concello por mes (`incendios_mes_10a_publicados`), que también sirve de baseline del modelo, y el nombre del concello.

La clase positiva es muy minoritaria: hay incendio en 32.815 filas, el **1,91%**, y habrá que tenerlo en cuenta al entrenar y evaluar. Un primer vistazo ya muestra el peso del factor humano: los sábados y domingos hay incendio en torno al 2,0% de los días, frente al 1,8–1,9% entre semana. El Gold se usará en la fase de Machine Learning para entrenar y comparar modelos interpretables, separando los datos por tiempo (años anteriores para entrenar, los más recientes para validar).

La estructura prevista del repositorio, con el código numerado en el orden en que se ejecuta:

```
data/
  bronze/    (solo se suben la EGIF y la lista de municipios del INE; el resto se regenera con los scripts o se descarga a mano)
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
.env.example      (plantilla para la clave de AEMET; el .env real no se sube)
.gitignore        (excluye los datos salvo la EGIF, la lista del INE y la muestra, y el .env)
requirements.txt  (librerías con sus versiones exactas)
README.md         (instrucciones de descarga y ejecución)
```

Para reproducir el flujo basta con instalar las dependencias de `requirements.txt`, copiar `.env.example` a `.env` con la clave de AEMET, descargar los límites del CNIG como indica el README y ejecutar los scripts de `src/` en orden.

## 5. Riesgos y limitaciones

El dato que más me falta son los **últimos años**: la EGIF llega solo hasta 2023, de modo que 2024, 2025 y 2026 no entran y el modelo no podrá validarse con ellos; como mejora futura, los focos de satélite de NASA FIRMS podrían servir de referencia aproximada para esos años. Además, los partes de 2016 a 2023 son todavía provisionales (el MITECO no ha cerrado su revisión), y son precisamente los años que se usarán para validar el modelo. Solo se registran los incendios que llegan a notificarse, por lo que los conatos pequeños pueden estar infrarrepresentados, y la causa suele ser presunta y no confirmada, así que la tomaré con cautela. En la meteorología, asignar a cada concello la estación más cercana introduce error en los concellos alejados de una estación: la media es de 11 km, pero el concello peor cubierto tiene la suya a casi 38 km, y algunos días sueltos hubo que tomar el dato de estaciones a más de 50 km porque las cercanas no midieron. El criterio de emisión también tiene un coste: el modelo solo conoce la meteorología de cinco días antes, que se parece poco a la del día que se predice, y un historial de incendios que tiene al menos tres años. En un uso real, la predicción meteorológica de AEMET para el día D podría sustituir a la observación de D-5, pero no se puede entrenar con ella porque no existe un archivo de las predicciones emitidas en 2009–2023. Además, como los incendios son un suceso poco frecuente, la clase "hay incendio" es muy minoritaria (1,91% de las filas) y habrá que tenerlo en cuenta al evaluar. Si la EGIF o AEMET dejaran de estar disponibles, pasaría a la copia de Civio y a MeteoGalicia o ERA5 respectivamente, y como la capa Bronze está separada del resto del flujo, el cambio afectaría solo a los scripts de descarga y a la limpieza de esa fuente.
