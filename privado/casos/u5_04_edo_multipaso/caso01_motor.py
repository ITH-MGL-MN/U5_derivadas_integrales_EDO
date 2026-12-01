"""Caso del cuaderno 04 · motor de corriente directa con transitorio rápido.

El enunciado está en `caso01_motor.md`; aquí vive la rúbrica y la referencia.
El sistema es rígido a propósito: la parte eléctrica tiene una constante de
tiempo del orden de 0.1 ms y la mecánica del orden de 1 s, así que un método
explícito paga pasos diminutos por estabilidad, no por precisión.
"""

from __future__ import annotations

import random

import numpy as np

TITULO = "Motor de corriente directa: el paso lo impone la parte eléctrica"
CLAVES = ["omega_final", "i_max"]
UNIDADES = {"omega_final": "rad/s", "i_max": "A"}


def datos(rng: random.Random) -> dict:
    """Parámetros del motor del alumno.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `R` (Ω), `L` (H), `Ke` y `Kt`, `J` (kg·m²), `b` (N·m·s), `V` (V),
        `TL` (N·m), `t_final` (s), `tau_electrica` (s) y su versión en `ms`,
        `tau_mecanica` (s), `L_mH` (mH, para el enunciado) y `razon` (cuántas
        veces es más lenta la mecánica).
    """
    resistencia = round(rng.uniform(1.5, 2.5), 2)
    inductancia = round(rng.uniform(1.5e-4, 3.0e-4), 6)
    constante = round(rng.uniform(0.04, 0.06), 3)
    inercia = round(rng.uniform(0.8e-3, 1.2e-3), 5)
    friccion = round(rng.uniform(0.8e-3, 1.2e-3), 5)
    tension = round(rng.uniform(10.0, 14.0), 2)
    carga = round(rng.uniform(0.005, 0.02), 3)
    tau_electrica = inductancia / resistencia
    tau_mecanica = inercia / friccion
    return {"R": resistencia, "L": inductancia, "Ke": constante, "Kt": constante,
            "J": inercia, "b": friccion, "V": tension, "TL": carga,
            "t_final": 0.5, "tau_electrica": round(tau_electrica, 7),
            "tau_electrica_ms": round(tau_electrica * 1000.0, 4),
            "tau_mecanica": round(tau_mecanica, 3),
            "L_mH": round(inductancia * 1000.0, 4),
            "razon": int(round(tau_mecanica / tau_electrica))}


def motor(t, estado, datos: dict) -> list:
    """Derivadas del motor en espacio de estados.

    Args:
        t: instante (el sistema es autónomo, no se usa).
        estado: `[i, omega]`.
        datos: parámetros del motor.

    Returns:
        list: `[di/dt, domega/dt]`.
    """
    corriente, velocidad = estado
    di_dt = (datos["V"] - datos["R"] * corriente - datos["Ke"] * velocidad) / datos["L"]
    domega_dt = (datos["Kt"] * corriente - datos["b"] * velocidad - datos["TL"]) / datos["J"]
    return [di_dt, domega_dt]


def referencia(datos: dict, metodo: str) -> dict:
    """Velocidad final y corriente máxima con el método declarado.

    Args:
        datos: lo que devuelve `datos()`.
        metodo: uno de los admitidos en `METODOS`.

    Returns:
        dict: `{"omega_final": float, "i_max": float}`.
    """
    from scipy.integrate import solve_ivp

    malla = np.linspace(0.0, datos["t_final"], 20000)
    solucion = solve_ivp(motor, [0.0, datos["t_final"]], [0.0, 0.0], args=(datos,),
                         method=metodo, rtol=1e-9, atol=1e-12, t_eval=malla)
    return {"omega_final": float(solucion.y[1][-1]),
            "i_max": float(np.max(solucion.y[0]))}


METODOS = {
    "LSODA": {"puntos": 20.0, "tol": 0.005,
              "nota": "Correcto: alterna explícito e implícito, que es lo que el sistema pide."},
    "BDF": {"puntos": 18.0, "tol": 0.005,
            "nota": "Correcto: implícito multipaso, el estándar para sistemas rígidos."},
    "Radau": {"puntos": 18.0, "tol": 0.005,
              "nota": "Correcto: implícito de orden alto; aquí sobra precisión y cuesta "
                      "más evaluaciones que BDF."},
    "RK45": {"puntos": 8.0, "tol": 0.005,
             "nota": "Llega al número, pero el paso lo fija la parte eléctrica: paga "
                     "del orden de cien veces más evaluaciones."},
}
