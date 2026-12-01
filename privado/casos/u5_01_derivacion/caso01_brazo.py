"""Caso del cuaderno 01 · brazo robótico con encoder ruidoso.

El enunciado está en `caso01_brazo.md`; aquí vive la rúbrica y la referencia.
"""

from __future__ import annotations

import random

import numpy as np

from ...referencia import _ref_derivada_centrada

TITULO = "Aceleración de un brazo robótico con encoder ruidoso"
CLAVES = ["velocidad_max"]
UNIDADES = {"velocidad_max": "rad/s"}

_VENTANA = 7          # muestras de la media móvil que el enunciado recomienda


def datos(rng: random.Random) -> dict:
    """Genera la telemetría del brazo.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `t` (s), `theta` (rad, con ruido), `amplitud` (rad),
        `frecuencia` (Hz), `ruido` (rad, desviación estándar) y `dt_ms`.
    """
    dt = 0.001
    muestras = 2000
    amplitud = round(rng.uniform(0.4, 1.2), 3)
    frecuencia = round(rng.uniform(0.5, 2.0), 3)
    ruido = round(rng.uniform(0.001, 0.004), 5)
    t = np.arange(muestras) * dt
    limpio = amplitud * np.sin(2 * np.pi * frecuencia * t)
    medido = limpio + np.random.default_rng(rng.getrandbits(32)).normal(0.0, ruido, muestras)
    return {"t": t, "theta": medido, "amplitud": amplitud,
            "frecuencia": frecuencia, "ruido": ruido, "dt_ms": 1.0}


def _velocidad_maxima(t: np.ndarray, theta: np.ndarray, filtrar: bool) -> float:
    """Máxima velocidad angular estimada, opcionalmente tras filtrar.

    Args:
        t: tiempos.
        theta: ángulo medido.
        filtrar: si aplica la media móvil del enunciado.

    Returns:
        float: velocidad angular máxima en rad/s.
    """
    señal = theta
    if filtrar:
        señal = np.convolve(theta, np.ones(_VENTANA) / _VENTANA, mode="same")
    derivadas = [_ref_derivada_centrada(t, señal, i) for i in range(1, len(señal) - 1)]
    return float(max(abs(valor) for valor in derivadas))


def referencia(datos: dict, metodo: str) -> dict:
    """Resultado correcto del caso del brazo con el método declarado.

    Args:
        datos: lo que devuelve `datos()`.
        metodo: uno de los admitidos en `METODOS`.

    Returns:
        dict: `{"velocidad_max": float}` en rad/s.
    """
    filtra = metodo != "np.diff"
    return {"velocidad_max": _velocidad_maxima(datos["t"], datos["theta"], filtra)}


METODOS = {
    "derivada_centrada": {"puntos": 20.0, "tol": 0.03,
                          "nota": "Correcto: centrada sobre la señal filtrada."},
    "np.gradient": {"puntos": 18.0, "tol": 0.03,
                    "nota": "Aceptable: hace lo mismo que la centrada, con menos control."},
    "np.diff": {"puntos": 6.0, "tol": 0.10,
                "nota": "Insuficiente: deriva sin filtrar y el ruido domina."},
}
