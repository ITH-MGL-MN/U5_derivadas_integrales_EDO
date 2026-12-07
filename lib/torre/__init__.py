"""Modelo del campo magnético de una línea de alta tensión y su efecto en un dron.

Caso de estudio del reporte V2: un dron que inspecciona una línea de alta
tensión lleva un magnetómetro; el campo de los cables se suma al campo
terrestre y lo altera justo cuando el dron pasa cerca de un conductor.

Todo el paquete trabaja en el sistema ENU (x = Este, y = Norte, z = Arriba),
con distancias en metros, corrientes en amperes y campos en microteslas (µT).

Módulos:

- `geometria`: torre, cables, fases, corrientes y trayectoria del dron.
- `campo`: ley de Biot–Savart por cuadratura y la fórmula del cable infinito.
- `lineas`: líneas de campo en el plano transversal (integrando una EDO).
- `magnetometro`: muestreo a 10 Hz, derivadas y búsqueda del pico.
- `splines`: spline cúbico natural resuelto como sistema tridiagonal.
- `diseno`: despeje mínimo de vuelo como problema de raíces.
"""

__all__ = ["campo", "diseno", "geometria", "lineas", "magnetometro", "splines"]
