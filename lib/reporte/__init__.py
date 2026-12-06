"""Caja de herramientas del reporte del proyecto final.

Cada archivo de este paquete es una familia de funciones, para que se encuentren
por el nombre del archivo y no haya que leer un solo archivo gigante:

- :mod:`lib.reporte.modelo` — el seguidor de línea: motores, cinemática, control.
- :mod:`lib.reporte.mediciones` — simula el sensor (encoder y sensor de línea).
- :mod:`lib.reporte.derivacion` — velocidad desde conteos con ruido, filtrada.
- :mod:`lib.reporte.integracion` — integrales de los primeros segundos, ISE.
- :mod:`lib.reporte.interpolacion` — leer la señal en instantes asíncronos.
- :mod:`lib.reporte.ajuste` — identificar el modelo de 1.er y 2.º orden.
- :mod:`lib.reporte.graficas` — figuras de Plotly con estilo del reporte.
- :mod:`lib.reporte.tablas` — tablas en markdown, listas para pegar.
- :mod:`lib.reporte.informe` — pinta markdown (títulos, tablas, ecuaciones).
- :mod:`lib.reporte.animacion` — trayectoria animada (Plotly y GIF).

Todas son funciones cortas y documentadas: el alumno las llama desde el cuaderno
con una línea y no programa el método, pero el nombre de la función y su docstring
dicen qué método numérico hay debajo.
"""

from . import ajuste, animacion, derivacion, graficas, informe, integracion  # noqa: F401
from . import interpolacion, mediciones, modelo, montecarlo, sensores, tablas  # noqa: F401
