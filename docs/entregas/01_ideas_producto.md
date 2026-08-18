# Entrega 1 - Propuesta Inicial de Ideas de Producto

---

## Idea 1 - PyroRisk: Anticipación y Gestión Preventiva del Riesgo de Incendios Forestales

### Problema que resuelve
* **Qué ocurre actualmente:** Cada verano vemos cómo miles de hectáreas quedan reducidas a cenizas. En muchos casos, los equipos de emergencia y las patrullas de vigilancia se organizan basándose en alertas meteorológicas muy generales que abarcan provincias o regiones enteras, sin bajar al detalle del terreno local.
* **Por qué supone un problema:** Que la métrica diga que "una provincia entera está en riesgo alto" no ayuda al coordinador a saber por qué carretera enviar a la patrulla esta tarde o en qué monte concreto es más probable que salte una chispa. Esta falta de precisión hace que los recursos se muevan casi siempre a remolque, perdiendo un tiempo valioso en la primera intervención antes de que el fuego se descontrole.
* **Qué decisión, proceso o situación podría mejorar con datos:** El objetivo es transformar la prevención diaria en algo mucho más estratégico. Cruzando la meteorología en tiempo real con la historia de cada zona y sus carreteras o vegetación, la persona al mando de emergencias puede planificar rutas de patrulla mucho más inteligentes y posicionar a las brigadas justo donde el riesgo relativo sea crítico ese día.
* **Por qué es un caso de uso con sentido:** No se trata de montar un algoritmo para probar suerte con los números. Es una necesidad real que toca directamente la seguridad de nuestros montes y pueblos, donde ganar 20 minutos en la respuesta gracias a un dato bien leído marca la diferencia entre un susto de media hectárea o una tragedia natural.

### Motivación para realizar el proyecto
* **Relevancia social y ambiental:** Los incendios destrozan el entorno natural, perjudican la economía rural y suponen una amenaza real para las personas que viven cerca del monte.
* **Interés técnico y profesional:** Ofrece un reto completo en el campo de la ciencia de datos: exige combinar mapas y coordenadas (GIS) con datos del tiempo a lo largo del tiempo, crear variables útiles (como los días que lleva una zona sin llover) y usar modelos predictivos que además permitan entender *por qué* señalan una zona como peligrosa.
* **Utilidad para un colectivo concreto:** Pensado para que los agentes forestales, los bomberos y los servicios de protección civil tengan una herramienta clara de apoyo en su día a día.
* **Aplicación de contenidos del máster:** Encaja de lleno con lo aprendido sobre análisis exploratorio, tratamiento de datos geoespaciales, preparación de variables y modelos explicables mediante valores SHAP.
* **Existencia de datos:** Toda la información necesaria es pública y fácil de conseguir: el registro histórico nacional de incendios (EGIF del Ministerio), la información del tiempo histórica y diaria (AEMET u Open-Meteo) y los mapas de vegetación y vías de comunicación (IGN o Corine Land Cover).

### A quién impacta
* **Usuarios de la solución:** Responsables de coordinación en centros del 112, mandos de los agentes forestales y técnicos de medio ambiente en ayuntamientos o comunidades autónomas.
* **Beneficiarios finales:** Los vecinos de zonas rurales o urbanizaciones rodeadas de monte, los agricultores y la sociedad en general, que conserva su patrimonio natural.

### Por qué tiene valor
* **Mejor toma de decisiones:** Deja atrás las intuiciones generales para apoyar el despliegue diario en datos cuantitativos concretos.
* **Ahorro de tiempo y costes:** Evita dar vueltas innecesarias en coche o furgoneta al trazar rutas de prevención directas a las zonas vulnerables.
* **Detección de riesgos y planificación:** Permite adelantarse al peligro al cruzar factores como las olas de calor acumuladas, la fuerza del viento y lo seca que esté la vegetación.

---

## Idea 2 - SafeRoute Urban: Identificación Preventiva de Puntos Negros en la Seguridad Vial de las Ciudades

### Problema que resuelve
* **Qué ocurre actualmente:** En la mayoría de ciudades, las calles y los cruces peligrosos se arreglan o se vigilan solo después de que hayan ocurrido varios accidentes graves o atropellos en ese mismo lugar.
* **Por qué supone un problema:** Trabajar a remolque en la seguridad vial significa reaccionar tarde, cuando el peligro ya ha tenido consecuencias graves o fatales para peatones, ciclistas o conductores.
* **Qué decisión, proceso o situación podría mejorar con datos:** En lugar de esperar al accidente, los datos permiten detectar qué tramos urbanos reúnen los "ingredientes" típicos del peligro (falta de visibilidad, velocidad, mala iluminación o cruces complejos) antes de que la tragedia ocurra. Esto ayuda a las concejalías a decidir dónde poner un paso elevado, un radar pedagógico o ajustar la duración de los semáforos.
* **Por qué es un caso de uso con sentido:** Va más allá de pintar chinchetas en un mapa para ver dónde se han chocado los coches en el pasado; analiza la raíz del problema urbano para que la planificación de la seguridad sea preventiva y no reactiva.

### Motivación para realizar el proyecto
* **Relevancia social:** Directamente alineado con la meta de lograr "cero víctimas" de tráfico en los cascos urbanos.
* **Interés técnico:** Plantea un trabajo enriquecedor de análisis espacial, buscando patrones ocultos entre la forma de la vía, la iluminación y las condiciones del tráfico.
* **Aplicación de contenidos del máster:** Ideal para practicar técnicas de *clustering* (agrupamiento de calles con problemas parecidos), modelos de clasificación de riesgo y creación de cuadros de mando sencillos e intuitivos.
* **Existencia de datos:** Abundante información pública disponible en los portales de datos abiertos de las principales ciudades (Madrid, Barcelona, Valencia...), datos de la DGT y mapas detallados de calles desde OpenStreetMap.

### AQuién impacta
* **Usuarios de la solución:** Ingenieros de tráfico de las ciudades, departamentos de movilidad municipal y la policía local al organizar sus patrullas.
* **Beneficiarios finales:** Cualquier persona que camine, vaya en bici o conduzca por la ciudad.

### Por qué tiene valor
* **Detección preventiva de riesgos:** Descubre zonas problemáticas antes de que engrosen las estadísticas de accidentes.
* **Mejor planificación:** Permite justificar cada euro invertido en obras o señalización con datos sólidos sobre la mesa.
* **Mayor transparencia:** Ofrece una visión clara de cómo está evolucionando la seguridad en los barrios.

---

## Idea 3 - EcoBikeFlow: Equilibrio y Gestión Inteligente de las Redes de Bicicletas Compartidas

### Problema que resuelve
* **Qué ocurre actualmente:** Cualquiera que use las bicicletas públicas de una ciudad sabe lo frustrante que es llegar a una estación a primera hora de la mañana y no encontrar ninguna bici para ir a trabajar, o llegar al centro y ver que no queda ni un solo enganche libre para dejarla.
* **Por qué supone un problema:** Esta falta de disponibilidad enfada al usuario y le hace perder la confianza en la movilidad sostenible. Además, les cuesta mucho dinero a las empresas gestoras, que mueven furgonetas de un lado a otro resituando bicicletas de forma intuitiva o cuando el problema ya ha saltado.
* **Qué decisión, proceso o situación podría mejorar con datos:** Si analizamos cómo se mueve la gente a lo largo del día y lo cruzamos con el tiempo que hace o si es festivo, podemos predecir qué estaciones se van a vaciar o llenar en las próximas horas. Esto permite enviar la furgoneta de reparto *antes* de que la estación se quede a cero o se colapse.
* **Por qué es un caso de uso con sentido:** Resuelve un rompecabezas logístico cotidiano y muy concreto que ayuda a que el transporte limpio de la ciudad funcione de forma fluida.

### Motivación para realizar el proyecto
* **Relevancia ambiental y económica:** Anima a más gente a dejar el coche en casa y reduce los trayectos innecesarios en furgoneta para mover bicicletas.
* **Interés técnico:** Permite jugar con flujos de movimiento (de dónde sale la gente y a dónde va), patrones temporales por horas y factores externos como la lluvia o la temperatura.
* **Aplicación de contenidos del máster:** Implica limpieza de trayectos, agrupación de estaciones según cómo se comportan sus usuarios y construcción de modelos de predicción de demanda a corto plazo.
* **Existencia de datos:** Los históricos de uso de sistemas de bicicletas (BiciMAD, Bicing, CitiBike, etc.) son públicos y muy completos, e integrar el tiempo meteorológico mediante APIs gratuitas como Open-Meteo es muy sencillo.

### A quién impacta
* **Usuarios de la solución:** Equipos de logística y mantenimiento del servicio de bicicletas, así como los técnicos de movilidad de los ayuntamientos.
* **Beneficiarios finales:** Toda la ciudadanía que utiliza la red de bicicletas públicas en su día a día.

### Por qué tiene valor
* **Ahorro de costes:** Optimiza el recorrido de los vehículos de transporte reduciendo el gasto en combustible.
* **Mejor experiencia de usuario:** Asegura que siempre haya bicis donde se necesitan y huecos donde dejarlas.
* **Mejor toma de decisiones:** Ayuda a entender si hace falta ampliar una estación o reubicarla según la demanda real demostrada en los datos.