# Proyecto Final Integrador — Aplicación de Métodos Numéricos a la Ingeniería

**Materia:** Métodos Numéricos (AEC-1046)  
**Institución:** Tecnológico Nacional de México / Instituto Tecnológico de Hermosillo  
**Docente:** Jesús Iván Medina Gil Lamadrid  

---

## 1. Descripción General e Instrucciones para Google Classroom

El objetivo del **Proyecto Final Integrador** es resolver un **caso de ingeniería** articulando métodos numéricos de **las diferentes unidades del curso**. No es necesario explicar a profundidad toda la física o electrónica detrás del escenario planteado; lo fundamental es construir una historia técnica coherente donde las condiciones del problema obliguen a aplicar y conectar distintos métodos numéricos para obtener una solución.

### Fechas Clave
* **Entrega del reporte escrito y código fuente:** Lunes 7 de diciembre (antes de las 23:59 h).
* **Exposiciones y defensa oral en clase:** Martes 8 y jueves 10 de diciembre.

### Formación de Equipos y Selección del Tema
* **Tamaño del equipo:** Libre. Sin embargo, **el alcance y la dificultad del proyecto deben ser proporcionales al número de integrantes**. Un equipo numeroso que presente un problema trivial (por ejemplo, resolver un caso básico con un solo método y que expongan únicamente 2 de 8 integrantes) obtendrá una calificación muy baja.
* **Tema:** Libre. Se recomienda ampliamente retomar y modelar matemáticamente un proyecto que hayan desarrollado en otra materia de su retícula (Semestres 1 a 3: *Estática, Electromagnetismo, Ciencia de Materiales, Metrología, Procesos de Fabricación, Estadística, Cálculo Vectorial, Álgebra Lineal*) o proponer un caso propio de su especialidad.
* **Plantillas de referencia:** el repositorio trae **dos reportes de ejemplo** con la misma plantilla y el mismo formato. La **versión 1** (seguidor de línea con sensores ruidosos) es el estándar avanzado y la **versión 2** (el magnetómetro de un dron frente a una línea de alta tensión) es el estándar de dificultad intermedia. La sección 6 explica cómo abrir cada una y cuál conviene según el tamaño del equipo. Ninguna se entrega tal cual.
* **Respaldo tangible:** El proyecto debe contar con una **simulación física/numérica** (animación, trayectoria, respuesta temporal), **datos experimentales/mediciones** de un proyecto previo o, como mínimo, **tablas comparativas completas** acompañadas de gráficas de alta calidad.

> **Ejemplo de planteamiento multi-unidad (Referencia):**  
> *Imaginen un vehículo autónomo con una trayectoria definida por una función: primero muestrean datos simulando un sensor con ruido, luego utilizan **interpolación** para estimar la posición en instantes específicos, después resuelven una **EDO numérica** para simular su dinámica y finalmente aplican **derivación e integración numérica** a las lecturas de velocidad para alimentar un controlador PID.*  
>  
> No se exige dominar la teoría completa de control o del sensor físico; basta con establecer las condiciones del problema (*"se tienen estas muestras discretas con ruido y se requiere estimar esta variable"*) para justificar **por qué se eligió cada método numérico**.

### Entregables en Classroom
1. **Reporte técnico en PDF:** Compilado preferentemente en **LaTeX** (usando la plantilla del curso y adjuntando el **enlace de Overleaf** en modo lectura). Se permite entregar en Word respetando estrictamente la estructura y calidad editorial, aunque se recomienda LaTeX por facilidad de tipografía matemática y compatibilidad con herramientas de apoyo.
2. **Archivo comprimido (`.zip`) con el código fuente:** Scripts completos en Python/MATLAB/etc., imágenes generadas y archivo de bibliografía (`.bib` en caso de LaTeX).

---

## 2. Niveles de Complejidad vs. Tamaño del Equipo

La siguiente tabla define qué se considera un proyecto sencillo, intermedio o avanzado en relación con el número de integrantes y el contenido del curso:

| Nivel de Complejidad | Alcance Técnico y Metodológico | Tamaño de Equipo Recomendado |
| :--- | :--- | :--- |
| **Nivel Básico (Sencillo)** | Emplea **1 o 2 métodos** de una sola unidad (ej. resolver un sistema lineal o ajustar una curva aislada). No compara métodos alternativos ni integra conceptos de otras materias. | **1 a 2 integrantes** *(Si lo entrega un equipo de 4 o más integrantes, se penaliza severamente)* |
| **Nivel Intermedio (Estándar)** | Conecta **3 o 4 métodos de distintas unidades** en una secuencia lógica (ej. interpolar datos de un sensor $\rightarrow$ derivar/integrar $\rightarrow$ resolver una EDO). Aplica conocimientos de materias previas de semestres 1–3 y presenta tablas y gráficas analizadas. | **3 a 4 integrantes** |
| **Nivel Avanzado (Difícil / Integral)** | Conecta **4 o más métodos de múltiples unidades**, incorpora **comparación cuantitativa entre métodos** en una misma etapa (ej. Euler vs. Runge-Kutta, Newton vs. Lagrange, Secante vs. Newton-Raphson) evaluando error y costo computacional, simula incertidumbre o ruido en datos y presenta una simulación dinámica o datos físicos medidos. | **5 a 8 integrantes** |

---

## 3. Preguntas Obligatorias de Criterio Ingenieril

Para evitar entregas tipo "caja negra" y evaluar el criterio técnico del equipo, **todo reporte debe responder explícitamente** a estas cuatro preguntas en su desarrollo/discusión, y todos los integrantes deben estar preparados para defenderlas oralmente:

1. **¿Por qué fue indispensable usar métodos numéricos en este problema y no una solución analítica?**  
   *(Ejemplos: la ecuación no tiene solución cerrada, se requiere ejecutar cientos de simulaciones paramétricas, los datos provienen de mediciones discretas de un sensor/experimento, o el cálculo es un paso intermedio dentro de un lazo de control).*
2. **¿Por qué se eligieron exactamente estos métodos y se descartaron otras alternativas vistas en clase?**  
   *(Ejemplos: se usó Runge-Kutta de 4° orden en lugar de Euler por estabilidad y precisión; se usaron splines en lugar de un polinomio de grado alto para evitar oscilaciones; se usó Secante por no requerir derivada analítica).*
3. **¿Cómo se adaptaron las herramientas o códigos base a las condiciones específicas del proyecto?**  
   *(Explicar qué parámetros, unidades, tolerancias, condiciones iniciales o restricciones físicas se modificaron respecto a las plantillas o ejemplos genéricos proporcionados).*
4. **¿Qué significado físico o práctico tienen las tablas, gráficas y simulaciones obtenidas?**  
   *(Interpretar picos críticos, estabilidad del sistema, sensibilidad ante ruido o discrepancias entre el modelo numérico y los datos reales).*

---

## 4. Estructura Obligatoria del Reporte Técnico

El reporte debe seguir esta estructura modular (alineada con las plantillas de LaTeX y Word del curso):

### 0. Portada y Reparto de Roles
* Datos institucionales (TecNM / ITH, materia, docente, fecha, número de equipo y título del caso).
* **Retícula de integrantes:** foto, nombre y, debajo, el **rol principal** de cada quien (qué programó, qué sección redactó, qué expondrá). Sustituyan la foto y el correo del ejemplo.

### 1. Introducción y Planteamiento del Caso
* **Contexto de ingeniería:** Descripción del sistema físico o proyecto previo que se está modelando y sus condiciones operativas.
* **Diagrama de flujo del problema:** Esquema visual que muestre cómo se conectan las etapas del proyecto y qué unidad de Métodos Numéricos resuelve cada bloque.
* **Objetivo y alcance:** Métodos a implementar y comparativas a realizar.

### 2. Modelo Matemático y Justificación Metodológica
* **2.1. Ecuaciones gobernantes y parámetros:** Definición de variables, unidades, constantes y condiciones iniciales o de frontera.
* **2.2. Cadena de métodos numéricos seleccionados:** Formulación matemática de cada método empleado con sus ecuaciones numeradas.
* **2.3. Criterio ingenieril:** Respuesta fundamentada a las **preguntas obligatorias** (*¿por qué numérico y no analítico?*, *¿por qué estos métodos y no otros?*).

### 3. Implementación Computacional y Adaptación
* **3.1. Arquitectura del código y herramientas:** Lenguaje utilizado (Python/MATLAB), librerías y explicación de cómo se adaptaron los códigos base al caso de estudio.
* **3.2. Explicación paso a paso de los algoritmos:** Fragmentos clave del código bien comentados acompañados de prosa que explique la lógica (criterios de paro, tolerancias, manejo de arreglos). *No pegar scripts completos sin explicación.*
* **3.3. Diseño de simulación / experimentos:** Escenarios, perturbaciones (ruido) o variaciones de parámetros evaluados.

### 4. Resultados, Simulación y Análisis Comparativo
* **4.1. Evidencia física / Simulación y tablas:** Tablas estructuradas con los resultados numéricos obtenidos y su interpretación física.
* **4.2. Gráficas de desempeño y error:** Figuras nítidas con ejes etiquetados, unidades, leyendas y **pie de figura con fuente** (*Fuente: Elaboración propia* o cita), analizando convergencia y errores.
* **4.3. Comparación entre métodos (Obligatorio para equipos numerosos):** Contraste cuantitativo entre al menos dos métodos para una misma etapa (tasa de éxito, iteraciones, error relativo o tiempo de ejecución) y diagnóstico de por qué un método superó o falló frente a otro.

### 5. Conclusiones y Decisión de Ingeniería
* **5.1. Veredicto técnico (impersonal):** Si se implementara esta solución en un producto, controlador o proceso real, ¿qué combinación de métodos se dejaría en operación y por qué?
* **5.2. Limitaciones y trabajo futuro (impersonal):** Comportamiento esperado si aumenta el ruido, cambia el paso de tiempo o varían las condiciones iniciales.
* **5.3. Lo que aprendió cada integrante (individual, primera persona):** una subsección por persona, **con su nombre**, que diga qué entendió, qué le costó y qué le faltó. Cinco o seis líneas. No se califica la redacción: se califica que sea honesto y concreto.

### 6. Declaración de Uso de Inteligencia Artificial (obligatoria)
* **Tabla de uso:** qué tarea, qué hizo la herramienta y qué revisó el equipo.
* **Lo que no se delegó:** los números (todos salen de correr el código propio), el modelo, el diagnóstico y la interpretación.
* **Regla de oro:** si no pueden defender una línea del reporte en la exposición, esa línea no va. Declarar el uso **no resta puntos**; ocultarlo sí.

### 7. Referencias Bibliográficas
* Bibliografía formal en formato IEEE, **citada activamente dentro del texto** para respaldar libros de métodos numéricos, hojas de datos, normativas o proyectos previos.

---

## 5. Retícula de Evaluación (Base 140 puntos $\rightarrow$ Topado a 100%)
*Nota: La calificación máxima oficial en acta es de **100 puntos**. La retícula suma hasta **140 puntos** para ilustrar el estándar de perfección técnica y permitir alcanzar el 100% al destacar en rubros avanzados (comparación de métodos, simulación física e integración de materias previas).*

| Rubro / Categoría | Qué se evalúa | Excelente / Perfección | Bueno / Cumple | Suficiente / Básico | Deficiente |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Alcance, Dificultad y Proporcionalidad**<br>*(Máx. 25 pts)* | Relación entre tamaño del equipo, unidades de **Métodos Numéricos** conectadas y vínculo con materias de semestres 1–3. | **25 pts:** Conecta **4+ unidades** del curso sobre un proyecto o caso sólido de otra materia; el alcance justifica plenamente al equipo. | **18 pts:** Conecta **3 unidades** del curso con un caso de ingeniería coherente y acorde al tamaño del equipo. | **10 pts:** Usa solo 1 o 2 métodos aislados, o el problema es demasiado simple para los integrantes. | **0 – 5 pts:** Problema trivial tipo ejercicio de libro para un equipo grande. |
| **2. Evidencia Física, Simulación y Tablas**<br>*(Máx. 25 pts)* | Respaldo tangible: **simulación física/numérica**, **datos experimentales** de otro proyecto o **tablas comparativas completas**. | **25 pts:** Presenta una **simulación clara y funcional** (o datos físicos medidos de un proyecto previo) respaldada por tablas estructuradas y gráficas de alta calidad con unidades. | **18 pts:** Presenta gráficas y tablas de resultados completas y bien organizadas, aunque sin simulación dinámica ni datos experimentales previos. | **10 pts:** Solo muestra tablas básicas o gráficas genéricas sin interpretación física clara. | **0 – 5 pts:** Carece de simulación, tablas de resultados y gráficas relevantes. |
| **3. Justificación Metodológica y Comparación**<br>*(Máx. 25 pts)* | Respuesta a las **preguntas clave** (*¿por qué numérico?*, *¿por qué este método?*), análisis de error y **comparación entre métodos**. | **25 pts:** Responde con rigor por qué se requieren métodos numéricos, justifica cada elección frente a alternativas y **compara 2+ métodos** (error/costo computacional). | **18 pts:** Justifica adecuadamente el uso de métodos numéricos y analiza el error, pero sin comparar métodos alternativos. | **10 pts:** Responde las preguntas de forma superficial o presenta fórmulas sin justificar por qué se eligieron. | **0 – 5 pts:** No justifica los métodos elegidos ni responde las preguntas clave ("caja negra"). |
| **4. Algoritmo, Código y Adaptación**<br>*(Máx. 20 pts)* | Implementación o adaptación documentada de las herramientas base (Python/MATLAB), limpieza del código y explicación de la lógica. | **20 pts:** Código modular y comentado; explica cómo adaptó las herramientas base a su problema y desglosa la lógica del algoritmo en el texto. | **15 pts:** Código funcional y comentado con gráficas correctas, pero explica poco la lógica interna en el reporte. | **8 pts:** Código genérico apenas modificado o pegado sin explicar cómo funciona. | **0 – 3 pts:** Código con errores graves, incompleto o copiado sin entender. |
| **5. Formato Editorial, Citas y Fuentes**<br>*(Máx. 15 pts)* | Uso de plantilla (**LaTeX/Overleaf** o Word), ecuaciones bien tipografiadas, **citas en el texto**, **fuentes en todas las imágenes/tablas** y bibliografía formal. | **15 pts:** Compilado en **LaTeX** (o Word impecable); ecuaciones nativas; **todas las figuras y tablas incluyen pie con fuente** y bibliografía citada en el texto. | **11 pts:** Buen formato y bibliografía completa, pero faltan citas dentro del desarrollo o fuentes en algunas figuras. | **6 pts:** Formato descuidado, ecuaciones como capturas borrosas o imágenes sin pie ni fuente. | **0 – 2 pts:** Sin estructura técnica ni referencias bibliográficas. |
| **6. Exposición y Defensa Oral**<br>*(Máx. 20 pts — Individual)* | Claridad al exponer, apoyo visual, dominio técnico y capacidad para defender oralmente las **preguntas clave** y el código. | **20 pts:** Exposición fluida; responde con seguridad por qué usó cada método, cómo funciona su código y qué significan sus tablas/simulaciones. | **15 pts:** Buena presentación general, aunque con dudas menores al defender el código o las decisiones numéricas. | **8 pts:** Lectura excesiva de diapositivas o incapacidad para explicar partes del código/métodos. | **0 – 3 pts:** No expone o demuestra desconocimiento total del proyecto. |
| **7. Participación y Coevaluación**<br>*(Máx. 10 pts — Individual)* | Distribución equitativa del trabajo y exposición (que no expongan solo 2 de 8), preguntas a otros equipos, roles en la portada y **conclusión individual**. | **10 pts:** Participación equitativa demostrada en código, reporte y exposición; su rol está declarado en la portada y su conclusión individual es concreta y honesta. | **7 pts:** Cumplió con su parte del proyecto y exposición, con participación pasiva en la sesión. | **4 pts:** Participación mínima o desbalanceada respecto al equipo, o conclusión individual copiada de otro integrante. | **0 – 1 pts:** Integrante sin contribución comprobable. |

---

## 6. Dos ejemplos resueltos: cómo entrar a cada versión

## 6. Dos ejemplos resueltos: cómo entrar a cada versión

El repositorio del curso incluye **dos reportes de ejemplo completos**, hechos con la misma plantilla de LaTeX y el mismo formato. No son el tema que ustedes deben entregar: son el estándar de calidad y la plantilla estructural. Elijan el que se parezca al alcance de su equipo.

| | **Versión 1 · Seguidor de línea** | **Versión 2 · Línea de alta tensión** |
| :--- | :--- | :--- |
| Nivel de la rúbrica | Avanzado (4+ unidades) | Intermedio (3 unidades) |
| Equipo recomendado | 5 a 8 integrantes | 3 a 4 integrantes |
| Páginas del reporte | 22 | 19 |
| Unidades que toca | 2, 3, 4 y 5 | 2, 4 y 5 |
| Materia de apoyo | control, electrónica | electromagnetismo |
| Reporte en PDF | [reporte/main.pdf](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/reporte/main.pdf) | [reporte_v2/main.pdf](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/reporte_v2/main.pdf) |
| Cuaderno guía | [U5_05b_Guia_del_Reporte.ipynb](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/notebooks/U5_05b_Guia_del_Reporte.ipynb) | [U5_06_Torre_Guia.ipynb](https://github.com/ITH-MGL-MN/U5_derivadas_integrales_EDO/blob/main/notebooks/U5_06_Torre_Guia.ipynb) |
| Código | carpeta `lib/reporte/` | carpeta `lib/torre/` |
| Fuente del LaTeX | carpeta `reporte/` | carpeta `reporte_v2/` |

**Cómo usar el cuaderno guía.** Se abre en Google Colab desde el enlace, se ejecuta la primera celda (monta el Drive y descarga el material del repositorio) y luego se corre todo. Cada bloque de markdown antes de una celda es una sección del reporte; la celda produce los números y las tablas de esa sección. Para adaptarlo a su caso basta con cambiar los parámetros del modelo en `lib/torre/geometria.py` (o en `lib/reporte/modelo.py`, en la versión 1) y volver a correr: el texto y las cifras se recalculan solos.

**Cómo se elige la versión.** Si el equipo es de tres o cuatro personas y quiere un caso que se explique en una sola pregunta de ingeniería, la versión 2 es la adecuada: una línea de alta tensión perturba el magnetómetro de un dron y hay que decidir a qué distancia volar. Si el equipo es grande y quiere una cadena completa de métodos con simulación dinámica, la versión 1. **Ninguna de las dos es obligatoria** y ninguna se entrega tal cual: copiar el reporte de ejemplo sin cambiar el caso ni los parámetros es la forma más rápida de sacar cero en el rubro de alcance.
