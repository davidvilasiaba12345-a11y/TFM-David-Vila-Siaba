# Entrega 4 – Diseño del frontal y experiencia de usuario

**Proyecto:** PIROGAL – Priorización diaria del riesgo de incendio forestal por concello en Galicia

## 1. Utilidad y valor

PIROGAL está pensado para quien tiene que decidir cada mañana dónde poner unos medios de prevención que no llegan a todo: los técnicos de los distritos forestales de la Consellería do Medio Rural, los coordinadores de las brigadas y, a escala local, los responsables de protección civil de cada concello. Hoy esa decisión se apoya en el índice de riesgo meteorológico, que se da por zonas amplias, y en la experiencia de quien conoce el territorio. Lo que no tienen es una lista concreta, concello a concello, que junte en un mismo sitio la meteorología, la sequedad acumulada y lo que ha ardido históricamente en cada lugar.

El frontal sirve para responder tres preguntas, por este orden:

- **¿Cómo de complicado viene el día en Galicia?** Para saber si basta con la vigilancia habitual o hay que reforzar turnos, retrasar permisos de quema o activar avisos a la población.
- **¿Qué concellos conviene vigilar primero?** Para decidir hacia dónde se mueven las patrullas, dónde se colocan las motobombas o dónde se refuerzan los puntos de vigilancia.
- **¿Por qué está ese concello arriba?** Para que el técnico pueda contrastar la propuesta con lo que él sabe del terreno y no tenga que fiarse de un número sin explicación.

El valor no está en adivinar dónde habrá un incendio, algo imposible con un 1% de días con fuego, sino en ordenar. En el test (2022–2023), los 31 concellos que el modelo pone arriba cada día concentraron cerca del 28% de los incendios, casi el triple de lo que se conseguiría repartiendo la vigilancia al azar, y casi el doble en los incendios de más de 100 hectáreas frente a la tasa histórica. El frontal tiene que hacer que ese orden se entienda en un minuto y que se pueda llevar a la reunión de la mañana.

## 2. Flujo de usuario

El uso principal es diario y corto. La predicción para el día D se publica a las 8:00 del día anterior, así que el técnico la consulta por la mañana para preparar el despliegue del día siguiente.

1. **Entra en la aplicación.** Se abre directamente en la predicción más reciente, sin pasos previos. En la cabecera ve para qué día es, cuándo se emitió y hasta qué fecha llegan los datos que la alimentan.
2. **Mira el nivel de riesgo de Galicia.** La primera tarjeta le dice si el día viene bajo, moderado, alto o muy alto. Con eso decide cuánto esfuerzo extra pedir.
3. **Localiza los concellos prioritarios.** En el mapa ve dónde se concentran los concellos de nivel alto; en la tabla, el orden exacto y si cada uno sube o baja respecto a la predicción de ayer. Si solo le interesa su zona, filtra por provincia o busca su concello por nombre.
4. **Abre el detalle de un concello.** Al pulsar en el mapa o en la tabla se carga el panel de detalle con los datos que explican su posición: días sin lluvia, lluvia acumulada, historial de incendios y la estación meteorológica de la que salen los datos. Aquí decide si se fía de la propuesta o si hay algo que el modelo no ve (una brigada ya desplegada, una zona recién quemada).
5. **Se lleva la decisión.** Descarga la lista de concellos prioritarios para repartirla o imprime un parte del día con el mapa y la tabla.
6. **Revisa la evolución si lo necesita.** El gráfico de los últimos 30 días le permite ver si el riesgo viene subiendo, algo útil para anticipar los días siguientes y para justificar un refuerzo.

Hay un segundo uso, menos frecuente: el responsable de un concello concreto que solo quiere saber cómo está el suyo. Para él el flujo se reduce a buscar el concello y leer el panel de detalle.

## 3. Diseño del frontal

He preparado un mockup de la pantalla principal en HTML y CSS (`docs/mockup/`), capturado después como imagen desde el navegador. Todos los datos que muestra son reales: corresponden al domingo 14 de agosto de 2022, el día con más riesgo medio del periodo de test, y salen de la salida del modelo LightGBM. La sección 13 del notebook `03_machine_learning.ipynb` calcula las cifras de las tarjetas, la tabla y el detalle, y genera las dos imágenes que carga el mockup: el mapa de prioridad, dibujado con los límites municipales del CNIG de la tabla Silver (`docs/img/mapa_prioridad.png`), y el gráfico de los últimos 30 días (`docs/img/grafico_riesgo_30_dias.png`). Lo único que no funciona son los controles: los filtros, el buscador y los botones están dibujados para mostrar el diseño, pero todavía no hacen nada.

![Mockup de la pantalla principal de PIROGAL](../img/mockup_pantalla_principal.png)

La pantalla sigue la jerarquía de resumen, análisis y detalle: lo más importante arriba a la izquierda y lo más específico abajo.

| Zona | Qué muestra | De dónde sale |
|---|---|---|
| Cabecera | Día predicho, hora de emisión y antigüedad de los datos (último dato meteorológico y último año de incendios) | `fecha`, `fecha_dato_meteo` y el retraso de tres años de la EGIF |
| Filtros (izquierda) | Día, provincia, nivel del concello y buscador por nombre; botones de descarga e impresión | `fecha`, los dos primeros dígitos de `cod_ine`, `nivel_concello`, `concello` |
| Tarjetas resumen | Nivel de riesgo de Galicia, número de concellos en nivel alto, provincia con más concellos prioritarios y días sin lluvia de media | `nivel_dia`, `nivel_concello`, `dias_sin_lluvia_ult` |
| Mapa | Los 313 concellos coloreados por nivel, con la posición de los diez primeros y el concello seleccionado resaltado | `nivel_concello`, `posicion` y los límites municipales del CNIG (tabla Silver) |
| Tabla de prioritarios | Posición, concello, provincia, cambio respecto a ayer y una explicación corta (días sin lluvia e historial) | `posicion` del día y del día anterior, `dias_sin_lluvia_ult` y `incendios_mes_10a_publicados` comparado con el resto de concellos ese día |
| Evolución | Riesgo medio de Galicia en los últimos 30 días, con una línea en cada umbral de nivel | media diaria de `puntuacion_riesgo` y los umbrales de `nivel_dia` |
| Detalle del concello | Nivel y posición, días sin lluvia, lluvia de 30 días y su cobertura, historial y estación usada con su distancia | `dias_sin_lluvia_ult`, `prec_30d_ult`, `prec_30d_dias_con_dato_ult`, `incendios_mes_10a_publicados`, `est_prec`, `dist_prec`, `fecha_dato_meteo` |

Algunas decisiones de diseño:

- **Pocos colores y con un único significado.** Rojo anaranjado para nivel alto, ámbar para medio y gris claro para bajo. El granate se reserva para el nivel de Galicia cuando es alto o muy alto, de forma que el color fuerte solo aparezca cuando hay algo que vigilar. El resto de la interfaz es neutra.
- **El mapa y la tabla van juntos.** El mapa responde a "dónde" y la tabla a "en qué orden"; los números sobre el mapa unen las dos vistas sin tener que leer nombres en concellos pequeños.
- **La explicación está en la propia tabla.** La columna "Qué lo explica" resume en una frase las dos variables que más pesan en el modelo, la sequedad y el historial, para que el técnico no tenga que abrir cada concello. Con los datos reales se ve por qué hacen falta las dos: casi todos los concellos del top llevan 26 días sin lluvia, igual que muchos de sus vecinos, y lo que los separa es un historial alto o muy alto.
- **El "cambio respecto a ayer"** señala los concellos que entran o suben con fuerza, que son los que pueden pillar por sorpresa a quien ya tenía un plan. Ese día, por ejemplo, Nogueira de Ramuín entra en el nivel alto subiendo 16 puestos, y Lugo baja 17 porque en su estación había llovido.

## 4. Experiencia de usuario

**Niveles y posiciones, no probabilidades.** La puntuación del modelo no es una probabilidad bien calibrada y, aunque lo fuera, un "2,3% de riesgo" no ayuda a decidir. Por eso el frontal enseña la posición del concello en el día (de 1 a 313) y su nivel, que tienen una lectura directa: los 31 de nivel alto son el 10% de concellos donde conviene vigilar primero. Por la misma razón, el eje del gráfico de evolución no muestra la puntuación, sino los nombres de los niveles. El nivel de Galicia va acompañado de lo que significa en la práctica: en el test, los días de nivel muy alto ardieron de media 11 concellos, frente a poco más de uno en los días de nivel bajo.

**Evitar la falsa seguridad.** Un usuario podría leer la lista como "estos concellos van a arder" o, peor, "los demás no". Para evitarlo, la tabla lleva debajo una aclaración fija: la mayoría de los concellos de la lista no arderán ese día, y la lista concentra en torno al 28% de los incendios, no todos. La misma idea aparece en el lateral: la posición indica dónde conviene vigilar más.

**Frescura de los datos siempre a la vista.** La predicción no usa la meteorología de ayer sino la última publicada, que en AEMET llega con unos cuatro días de retraso, y el historial de incendios va tres años por detrás. Si eso no se dice, el usuario puede pensar que el modelo no ha visto la tormenta del día anterior. Por eso la cabecera indica hasta qué día llega la meteorología y hasta qué año el historial.

**Avisos de calidad del dato.** Cuando la estación que aporta un dato está lejos del concello, o cuando a la lluvia acumulada le faltan días, la fila lleva un aviso (⚠) y el detalle explica el motivo. Sale de las columnas de distancia y de cobertura que se guardaron en el Gold precisamente para esto. El aviso salta si la estación de la lluvia está a más de 25 km (la media es de unos 11 km) o si falta algún día en la lluvia de los últimos 30 días. No cambia la posición, pero le dice al técnico que ese concello merece una comprobación propia. El 14 de agosto de 2022 ninguno de los 31 concellos de nivel alto tiene aviso; en toda Galicia lo tienen tres (Cedeira, A Fonsagrada y Negueira de Muñiz), todos por la distancia a la estación, en zonas donde AEMET tiene pocas estaciones. Por eso en la imagen el aviso solo aparece explicado en el lateral.

**Claridad y accesibilidad.** Los niveles no dependen solo del color: el mapa lleva números, la tabla repite la posición y el filtro de niveles muestra el recuento. Los textos usan el vocabulario del usuario (concello, días sin lluvia, historial) y no el del modelo (variables, probabilidades, percentiles). La pantalla está pensada para un ordenador de oficina; en el móvil bastaría con la tarjeta de Galicia, la lista y el detalle, apilados.

**Situaciones sin datos.** Si un día no hay predicción porque falló la descarga de AEMET, el frontal no debe mostrar la del día anterior como si fuera la nueva: tiene que mostrar la última disponible con su fecha bien visible y un aviso de que está desactualizada. Si un concello no tiene un dato concreto, el detalle lo indica como "sin dato" en lugar de un cero.

## 5. Continuidad hacia el MVP final

El diseño se apoya en lo que ya está construido. El Gold (`data/gold/concello_dia.parquet`) contiene todas las variables que aparecen en la pantalla, incluido el nombre del concello, que se añadió en la entrega 3 pensando en el producto, y los parámetros del modelo elegido están guardados en `modelos/parametros_lightgbm.json`. La salida que definí en la entrega 3 (`cod_ine`, `concello`, `puntuacion_riesgo`, `posicion`, `nivel_concello` y `nivel_dia`) es lo que necesita la pantalla. Para el mockup añadí en la sección 13 del notebook lo que faltaba: la posición del día anterior para calcular el cambio, la categoría del historial y los avisos de calidad del dato.

Para llegar al MVP del 9 de diciembre quedan estos pasos:

1. **Generar las predicciones.** Un script que entrene LightGBM con los parámetros guardados y escriba un fichero de predicciones con una fila por concello y día del periodo de test, con los campos de salida y las variables que enseña el detalle. Es lo que la sección 13 del notebook ya hace para un día, extendido a todos. El frontal leerá solo ese fichero, no el modelo.
2. **Simular el "hoy".** Como los datos llegan hasta 2023, el MVP funcionará sobre los días de 2022 y 2023: el usuario elige un día y la aplicación se comporta como si fuera la mañana en que se emitió esa predicción. Así además se puede comprobar, día a día, qué concellos ardieron realmente.
3. **Construir la pantalla.** Todavía no he decidido la herramienta. Power BI, que hemos visto en clase, encaja bien con un cuadro de mando de mapa, tarjetas y tabla, y permite filtros sin programar; una aplicación web en Python daría más control sobre el mapa y los avisos. El diseño no depende de esa elección: las zonas y los campos son los mismos en los dos casos.
4. **Las explicaciones.** La columna "Qué lo explica" y el panel de detalle usan reglas sencillas sobre las variables del Gold, las mismas del mockup: los días sin lluvia, el historial clasificado por percentiles frente al resto de concellos ese día (muy alto en el 5% superior, alto hasta el 20%, medio hasta el 50%) y el aviso por distancia o cobertura. No hacen falta técnicas de explicabilidad más complejas.

Lo que quedaría fuera del MVP es la ejecución diaria automática con datos reales de AEMET, el envío de avisos y la versión para móvil. El parte imprimible y la descarga de la lista sí entran, porque son la forma en que la decisión sale de la pantalla.
