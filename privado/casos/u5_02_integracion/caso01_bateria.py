"""Caso del cuaderno 02 · estado de carga de una batería por conteo de coulombs.

El enunciado está en `caso01_bateria.md`; aquí vive la rúbrica y la referencia.
"""

from __future__ import annotations

import random

import numpy as np

TITULO = "Estado de carga de una batería por conteo de coulombs"
CLAVES = ["soc_final"]
UNIDADES = {"soc_final": "%"}


def datos(rng: random.Random) -> dict:
    """Genera la telemetría de corriente de un paquete de baterías.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `t` (s, con separación irregular como en un bus CAN),
        `corriente` (A, positiva al descargar), `capacidad` (Ah),
        `soc_inicial` (%), `dt_min` y `dt_max` (s), `i_max` (A) y `periodo` (s).
    """
    capacidad = round(rng.uniform(2.0, 8.0), 2)
    soc_inicial = round(rng.uniform(60.0, 95.0), 1)
    muestras = 400
    base = round(rng.uniform(1.5, 2.5), 3)
    amplitud = round(rng.uniform(2.0, 3.5), 2)
    periodo = round(rng.uniform(10.0, 16.0), 1)

    pasos = [float(rng.choice([0.5, 1.0, 2.0, 3.0, 5.0])) for _ in range(muestras - 1)]
    t = np.concatenate(([0.0], np.cumsum(pasos)))
    # Descarga con una ondulación rápida y dos picos, como el arranque de un motor.
    corriente = base + amplitud * np.sin(2 * np.pi * t / periodo)
    for centro in (t[muestras // 4], t[3 * muestras // 4]):
        corriente = corriente + 3.0 * np.exp(-((t - centro) ** 2) / (2 * 4.0**2))
    corriente = np.round(corriente, 4)

    return {"t": t, "corriente": corriente, "capacidad": capacidad,
            "soc_inicial": soc_inicial, "dt_min": float(min(pasos)),
            "dt_max": float(max(pasos)), "i_max": float(corriente.max()),
            "periodo": periodo}


def referencia(datos: dict, metodo: str) -> dict:
    """Estado de carga final con el método declarado.

    Args:
        datos: lo que devuelve `datos()`.
        metodo: uno de los admitidos en `METODOS`.

    Returns:
        dict: `{"soc_final": float}` en porcentaje.
    """
    t, corriente = datos["t"], datos["corriente"]
    anchos = np.diff(t)
    if metodo == "integral_derecha":
        carga = float(np.sum(corriente[1:] * anchos))
    elif metodo == "simpson":
        # Simpson sobre tiempos desiguales: se aplica sobre una malla uniforme
        # ficticia, que es justo el error que este método castiga.
        uniforme = np.linspace(t[0], t[-1], len(t))
        carga = float(np.trapezoid(np.interp(uniforme, t, corriente), uniforme))
    else:                      # trapecio irregular y punto medio con datos
        carga = float(np.sum(0.5 * (corriente[:-1] + corriente[1:]) * anchos))
    soc = datos["soc_inicial"] - carga / 3600.0 / datos["capacidad"] * 100.0
    return {"soc_final": soc}


METODOS = {
    "trapecio_irregular": {"puntos": 20.0, "tol": 0.002,
                           "nota": "Correcto: trapecio con el ancho de cada intervalo."},
    "integral_punto_medio": {"puntos": 18.0, "tol": 0.002,
                             "nota": "Da el mismo número con muestras, pero no se justifica: "
                                     "el punto medio necesita el valor del centro."},
    "simpson": {"puntos": 10.0, "tol": 0.005,
                "nota": "Inadecuado: Simpson exige separación uniforme."},
    "integral_derecha": {"puntos": 6.0, "tol": 0.01,
                         "nota": "Insuficiente: usa solo la muestra nueva y acumula sesgo."},
}
