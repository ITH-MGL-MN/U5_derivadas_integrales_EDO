"""Derivación numérica para el reporte.

Los conteos del encoder se convierten a velocidad con una diferencia finita y se
filtran para quitar el ruido. Aquí están las dos versiones que el reporte
compara: derivar sin filtrar y derivar después de filtrar.
"""

from __future__ import annotations

import numpy as np


def velocidad_desde_cuentas(t, cuentas, ppr: float = 24.0) -> np.ndarray:
    """Convierte conteos acumulados del encoder en velocidad angular.

    Args:
        t: instantes de muestreo (pueden ser irregulares).
        cuentas: conteos acumulados, enteros.
        ppr: pulsos por vuelta del encoder.

    Returns:
        ndarray: velocidad angular en rad/s, con un elemento menos que `t`
        (diferencia hacia adelante entre muestras).
    """
    angulo = cuentas * 2.0 * np.pi / ppr
    return np.diff(angulo) / np.diff(t)


def diferencia_centrada(t, y) -> np.ndarray:
    """Derivada centrada en los puntos interiores.

    Args:
        t: instantes.
        y: señal.

    Returns:
        ndarray: `(y[i+1] - y[i-1]) / (t[i+1] - t[i-1])`, en los índices 1..n-2.
    """
    return (y[2:] - y[:-2]) / (t[2:] - t[:-2])


def media_movil(y, ventana: int) -> np.ndarray:
    """Filtro de media móvil, del mismo tamaño que la entrada.

    Args:
        y: señal.
        ventana: número de muestras del promedio.

    Returns:
        ndarray: señal suavizada.
    """
    return np.convolve(y, np.ones(ventana) / ventana, mode="same")


def savitzky_golay(y, ventana: int = 15, orden: int = 3) -> np.ndarray:
    """Filtro de Savitzky-Golay (suaviza sin aplanar tanto la señal).

    Args:
        y: señal.
        ventana: número de muestras (impar).
        orden: grado del polinomio local.

    Returns:
        ndarray: señal suavizada.
    """
    from scipy.signal import savgol_filter

    return savgol_filter(y, ventana, orden)


def error_rms(referencia, estimada) -> float:
    """Raíz del error cuadrático medio entre dos señales.

    Args:
        referencia: la señal verdadera.
        estimada: la señal que se compara.

    Returns:
        float: error RMS, en las unidades de las señales.
    """
    return float(np.sqrt(np.mean((np.asarray(referencia) - np.asarray(estimada)) ** 2)))


def comparar_derivadas(t, cuentas, w_exacta, ppr: float = 24.0) -> dict:
    """Deriva con y sin filtro y mide el error de cada camino.

    Args:
        t: instantes irregulares.
        cuentas: conteos enteros del encoder.
        w_exacta: velocidad verdadera en esos instantes (para medir error).
        ppr: pulsos por vuelta.

    Returns:
        dict: `{"sin_filtro", "media_movil", "savitzky_golay", "errores",
        "t_interior"}` con las tres estimaciones y su error RMS.
    """
    cruda = velocidad_desde_cuentas(t, cuentas, ppr)
    t_cruda = 0.5 * (t[:-1] + t[1:])

    suave_mm = media_movil(cruda, 9)
    suave_sg = savitzky_golay(cruda, 9, 2)

    # La referencia en los mismos instantes (interpolación lineal para comparar).
    referencia = np.interp(t_cruda, t, w_exacta)
    errores = {
        "sin_filtro": error_rms(referencia, cruda),
        "media_movil": error_rms(referencia, suave_mm),
        "savitzky_golay": error_rms(referencia, suave_sg),
    }
    return {"sin_filtro": cruda, "media_movil": suave_mm,
            "savitzky_golay": suave_sg, "errores": errores, "t": t_cruda}
