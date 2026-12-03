"""Interpolación para el reporte.

El encoder y el sensor de línea muestrean en instantes irregulares; para
compararlos o graficarlos en una malla común hay que interpolar. Aquí están las
tres formas que el reporte compara.
"""

from __future__ import annotations

import numpy as np


def lineal(t_muestras, y_muestras, t_consulta) -> np.ndarray:
    """Interpolación lineal: une las muestras con rectas."""
    return np.interp(t_consulta, t_muestras, y_muestras)


def spline(t_muestras, y_muestras, t_consulta) -> np.ndarray:
    """Spline cúbico: une las muestras con tramos suaves de grado 3."""
    from scipy.interpolate import CubicSpline

    return CubicSpline(t_muestras, y_muestras, extrapolate=True)(t_consulta)


def lagrange(t_muestras, y_muestras, t_consulta) -> np.ndarray:
    """Polinomio de Lagrange con un puñado de puntos.

    Con muchos puntos, este polinomio de grado alto oscila y se desborda: por eso
    aquí se limita a los 5 puntos más cercanos a cada consulta (Lagrange local).
    Es la forma honesta de compararlo contra el spline sin que explote.
    """
    t_muestras = np.asarray(t_muestras, dtype=float)
    y_muestras = np.asarray(y_muestras, dtype=float)
    t_consulta = np.asarray(t_consulta, dtype=float)
    salida = np.empty_like(t_consulta)
    for indice, punto in enumerate(t_consulta):
        cercanos = np.argsort(np.abs(t_muestras - punto))[:5]
        ts = t_muestras[cercanos]
        ys = y_muestras[cercanos]
        valor = 0.0
        for j in range(ts.size):
            base = 1.0
            for k in range(ts.size):
                if k != j:
                    base *= (punto - ts[k]) / (ts[j] - ts[k])
            valor += ys[j] * base
        salida[indice] = valor
    return salida


def en_instantes(t_muestras, y_muestras, t_consulta, metodo: str = "spline") -> np.ndarray:
    """Valor de la señal en instantes arbitrarios, con el método pedido.

    Args:
        t_muestras: instantes (pueden ser irregulares).
        y_muestras: valores medidos.
        t_consulta: instantes donde se quiere la señal.
        metodo: `"lineal"`, `"spline"` o `"lagrange"`.

    Returns:
        ndarray: los valores interpolados.
    """
    funciones = {"lineal": lineal, "spline": spline, "lagrange": lagrange}
    return funciones[metodo](t_muestras, y_muestras, t_consulta)


def error_de_interpolacion(t_muestras, y_muestras, t_consulta, y_verdadera) -> dict:
    """Error RMS de cada interpolador contra la señal verdadera.

    Returns:
        dict: `{"lineal", "spline", "lagrange"}` con el error RMS de cada uno.
    """
    salida = {}
    for metodo in ("lineal", "spline", "lagrange"):
        estimada = en_instantes(t_muestras, y_muestras, t_consulta, metodo)
        salida[metodo] = float(np.sqrt(np.mean((estimada - y_verdadera) ** 2)))
    return salida
