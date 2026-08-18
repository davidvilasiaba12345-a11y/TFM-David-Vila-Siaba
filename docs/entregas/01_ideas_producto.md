# Entrega 1 - Propuesta Inicial de Ideas de Producto

---

## Idea 1 - PyroRisk: Sistema de Evaluación Espacio-Temporal para la Gestión Preventiva de Incendios Forestales

### Problema que resuelve
* **Qué ocurre actualmente:** Las brigadas de extinción y los servicios de protección civil planifican la vigilancia y la preasignación de recursos (patrullas terrestres y retenes) basándose en índices meteorológicos generales a nivel regional. No se realiza un análisis micro-local integrado que combine la meteorología en tiempo real con la topografía, la proximidad a infraestructuras y el histórico espacial de igniciones.
* **Por qué supone un problema:** Un índice meteorológico genérico indica que "toda una provincia está en riesgo alto", pero no ayuda a priorizar en qué municipio o cuadrícula concreta de $1\text{ km} \times 1\text{ km}$ es más probable que se origine un foco. Esto genera ineficiencias en las rutas de patrullaje, tiempos de respuesta más lentos en la primera intervención y un mayor riesgo de que un conato se transforme en un Gran Incendio Forestal (GIF).
* **Qué decisión, proceso o situación podría mejorar con datos:** Se optimiza el **despliegue diario de recursos de extinción y vigilancia**. Con un análisis de datos integrados, el responsable de operaciones puede decidir por qué carreteras secundarias deben circular las patrullas y en qué zonas estratégicas pre-posicionar los retenes según el riesgo relativo de cada celda.
* **Por qué es un caso de uso con sentido:** No es un simple ejercicio de clasificación algorítmica; aborda una necesidad crítica de protección civil y ambiental donde la anticipación basada en datos reduce directamente los tiempos de respuesta y el impacto socioeconómico del fuego.

### Motivación para realizar el proyecto
* **Relevancia ambiental y social:** Los incendios forestales destruyen ecosistemas, degradan el suelo y amenazan directamente a poblaciones en zonas de interfaz urbano-forestal.
* **Interés técnico y profesional:** Permite abordar un reto completo de Data Science: integración de capas geoespaciales (GIS), procesamiento de series temporales meteorológicas, ingeniería de variables acumuladas (*lags* de sequía) y modelos predictivos explicables sobre datos tabulares.
* **Utilidad para un colectivo concreto:** Directamente aplicable por servicios de prevención de incendios de Comunidades Autónomas, agentes forestales y consorcios provinciales de bomberos.
* **Aplicación de contenidos del máster:** Cubre análisis exploratorio de datos (EDA), geoprocesamiento, tratamiento de datos desbalanceados, algoritmos de *tree-based ensemble* (XGBoost/LightGBM) e interpretación de modelos mediante SHAP values.
* **Existencia de datos:** Gran disponibilidad de datos públicos de fácil acceso: la Base de Datos Nacional de Incendios Forestales (EGIF del Ministerio para la Transición Ecológica), registros meteorológicos históricos y diarios de AEMET y la API de Open-Meteo, junto con datos de usos del suelo de Corine Land Cover e información vectorial del Instituto Geográfico Nacional (IGN).

### A quién impacta
* **Usuarios de la solución:** Coordinadores de centros de emergencias (112), mandos operativos de agentes forestales y técnicos de gestión ambiental autonómicos o municipales.
* **Beneficiarios finales:** Comunidades locales en entornos rurales, explotaciones forestales/agrícolas y la ciudadanía en general.

### Por qué tiene valor
* **Mejor toma de decisiones:** Sustituye estimaciones genéricas por una priorización cuantitativa de zonas con alto riesgo de ignición.
* **Optimización de recursos y reducción de costes:** Disminuye el gasto operativo y el desgaste de la flota al trazar rutas de prevención eficientes.
* **Detección de riesgos y planificación:** Anticipa escenarios críticos al evaluar la combinación de olas de calor acumuladas, dirección del viento y tipo de combustible vegetal.

---

## Idea 2 - SafeRoute Urban: Análisis de Puntos Críticos y Factores de Siniestralidad Vial Urbana

### Problema que resuelve
* **Qué ocurre actualmente:** Los ayuntamientos analizan los accidentes de tráfico de forma fundamentalmente reactiva, interviniendo en la señalización o infraestructura urbana solo cuando una intersección o calle ya acumula un número elevado de colisiones o atropellos.
* **Por qué supone un problema:** La falta de identificación preventiva de factores de riesgo (como combinación de visibilidad, tipo de vía, condiciones de iluminación, estado del firme o densidad de tráfico) cuesta vidas humanas y causa lesiones graves a peatones y conductores.
* **Qué decisión, proceso o situación podría mejorar con datos:** Permite a las concejalías de movilidad y policía local identificar **tramos urbanos con alta vulnerabilidad implícita** antes de que ocurran accidentes graves, así como priorizar qué medidas correctoras (radares pedagógicos, pasos de peatones elevados, cambios de fase semafórica) implementar según las variables de mayor impacto.
* **Por qué es un caso de uso con sentido:** Va más allá de mapear accidentes pasados; analiza las correlaciones estructurales de la vía y el entorno para transformar la planificación de la seguridad vial de reactiva a preventiva.

### Motivación para realizar el proyecto
* **Relevancia social:** Directa alineación con los objetivos de "Visión Cero" muertes en carretera en entornos urbanos.
* **Interés técnico:** Tratamiento de datos de geolocalización, análisis de densidad espacial (Kernel Density Estimation), reducción de dimensionalidad y análisis factorial de causas.
* **Posibilidad de aplicar contenidos del máster:** Agrupamiento (*clustering*) de tramos viarios según tipología de riesgo, preparación de variables categóricas complejas, modelos de clasificación para severidad de accidentes y cuadros de mando interactivos.
* **Existencia de datos:** Datos abiertos de accidentes de tráfico publicados por ayuntamientos (Madrid, Barcelona, Valencia, entre otros), la Dirección General de Tráfico (DGT) e información espacial de calles desde OpenStreetMap.

### A quién impacta
* **Usuarios de la solución:** Ingenieros de tráfico municipal, técnicos de la concejalía de movilidad, policía local y analistas de seguridad vial.
* **Beneficiarios finales:** Peatones, ciclistas, usuarios de personal de movilidad reducida y conductores urbanos.

### Por qué tiene valor
* **Detección preventiva de riesgos:** Identifica vías con patrones de diseño o visibilidad que incrementan la probabilidad de colisión o atropello.
* **Mejora de la planificación:** Ayuda a justificar y priorizar las inversiones en infraestructura y señalización vial basándose en datos y no en percepciones.
* **Mayor transparencia:** Ofrece un cuadro de mando público o interno sobre la evolución real de la seguridad vial urbana.

---

## Idea 3 - EcoBikeFlow: Optimización de la Logística de Rebalanceo en Redes de Bicicletas Compartidas

### Problema que resuelve
* **Qué ocurre actualmente:** Los sistemas municipales de bicicletas públicas sufren desequilibrios continuos en sus estaciones. Durante las horas punta de entrada al trabajo o universidad, las estaciones del centro o zonas universitarias se saturan (impidiendo devolver la bici), mientras que las zonas residenciales quedan vacías.
* **Por qué supone un problema:** Provoca una baja satisfacción de los usuarios, desincentiva el uso de transporte limpio y genera un alto coste operativo a la empresa concesionaria, que mueve furgonetas de reubicación de forma poco eficiente o reactiva.
* **Qué decisión, proceso o situación podría mejorar con datos:** Permite predecir la **demanda neta por estación con horas de antelación**, orientando las rutas de las furgonetas de rebalanceo hacia las estaciones que realmente van a quedar desabastecidas o colapsadas en la siguiente ventana temporal.
* **Por qué es un caso de uso con sentido:** Resuelve un problema logístico real de movilidad sostenible mediante el uso de analítica predictiva basada en pautas de uso históricas, calendario y meteorología.

### Motivación para realizar el proyecto
* **Relevancia ambiental y económica:** Fomenta la movilidad urbana cero emisiones y optimiza el uso de recursos logísticos en concesiones públicas.
* **Interés técnico:** Análisis de flujos de origen y destino, ingeniería de variables temporales e integración de factores exógenos (lluvia, temperatura, festivos).
* **Posibilidad de aplicar contenidos del máster:** Limpieza y filtrado de trayectos, *clustering* de estaciones según patrones de comportamiento, modelos de regresión predictiva para flujo neto y dashboards de visualización de flujos.
* **Existencia de datos:** Portales de datos abiertos con históricos de trayectos de bicicletas públicas (BiciMAD, Bicing, CitiBike, entre otros) y APIs meteorológicas gratuitas (Open-Meteo).

### A quién impacta
* **Usuarios de la solución:** Gestores de operaciones de las concesionarias de bicicletas públicas y planificadores de transporte urbano de los ayuntamientos.
* **Beneficiarios finales:** Usuarios diarios del sistema de transporte público de la ciudad.

### Por qué tiene valor
* **Ahorro de tiempo y costes:** Reduce los kilómetros recorridos innecesariamente por los vehículos de redistribución de bicicletas.
* **Mejor experiencia de usuario:** Incrementa la tasa de disponibilidad efectiva de bicicletas y espacios libres de anclaje.
* **Mejor toma de decisiones:** Identifica cuellos de botella estructurales en la red que fundamentan decisiones de ampliación de estaciones.