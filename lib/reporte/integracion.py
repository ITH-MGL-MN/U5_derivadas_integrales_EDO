"""Integración numérica para el reporte.

Distancia recorrida, energía y el ISE del controlador en los primeros segundos.
Cada regla es una función con nombre, para que en el reporte se cite cuál se usó
y por qué.
"""

from __future__ import annotations

import numpy as np


def izquierda(t, y) -> float:
    """Regla de la izquierda: toma el valor del inicio de cada intervalo."""
    return float(np.sum(y[:-1] * np.diff(t)))


def derecha(t, y) -> float:
    """Regla de la derecha: toma el valor del final de cada intervalo."""
    return float(np.sum(y[1:] * np.diff(t)))


def trapecio(t, y) -> float:
    """Trapecio: promedio de extremos por el ancho. Sirve con paso irregular."""
    return float(np.sum(0.5 * (y[:-1] + y[1:]) * np.diff(t)))


def simpson(t, y) -> float:
    """Simpson 1/3: exige paso uniforme, pero sube a orden 4."""
    from scipy.integrate import simpson as _simpson

    return float(_simpson(y, x=t))


def en_ventana(t, y, a: float, b: float, metodo: str = "trapecio") -> float:
    """Integra solo la parte de la señal que cae entre `a` y `b`.

    Args:
        t: instantes.
        y: señal.
        a, b: extremos de la ventana.
        metodo: `"izquierda"`, `"derecha"`, `"trapecio"` o `"simpson"`.

    Returns:
        float: la integral en la ventana.
    """
    dentro = (t >= a) & (t <= b)
    funciones = {"izquierda": izquierda, "derecha": derecha,
                 "trapecio": trapecio, "simpson": simpson}
    return funciones[metodo](t[dentro], y[dentro])


def distancia_recorrida(t, velocidad) -> float:
    """Distancia total = integral de la velocidad en todo el intervalo."""
    return trapecio(t, np.abs(velocidad))


def energia_consumida(t, voltaje, corriente) -> float:
    """Energía = integral de V·i, en joules."""
    return trapecio(t, np.asarray(voltaje) * np.asarray(corriente))


def ise(t, error) -> float:
    """Integral del error al cuadrado: qué tan bien sigue el controlador."""
    return trapecio(t, np.asarray(error) ** 2)


def comparar_integrales(t, y, a: float, b: float) -> dict:
    """Las cuatro reglas sobre la misma ventana, para el análisis comparativo.

    Args:
        t: instantes.
        y: señal.
        a, b: ventana de integración.

    Returns:
        dict: `{"izquierda", "derecha", "trapecio", "simpson", "referencia"}`.
    """
    return {metodo: en_ventana(t, y, a, b, metodo)
            for metodo in ("izquierda", "derecha", "trapecio", "simpson")}
