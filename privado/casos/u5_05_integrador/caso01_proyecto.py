"""Caso del cuaderno 05 · proyecto integrador con un motor de CD.

El proyecto encadena las tres herramientas de la unidad sobre un mismo sistema:

- parte A: el lazo causal con un paso de Euler de 1 ms (cuaderno 03);
- parte B: la aceleración por diferencia centrada (cuaderno 01) y la carga por
  la regla de la derecha (cuaderno 02);
- parte C: el mismo sistema con `solve_ivp` y el método que declare el alumno
  (cuaderno 04).

El enunciado está en `caso01_proyecto.md`; aquí vive la referencia de cada
camino y la rúbrica. El motor se elige **no rígido** a propósito: así el lazo de
1 ms es estable y el proyecto se trata de exactitud y costo, no de estabilidad.
"""

from __future__ import annotations

import random

import numpy as np

TITULO = "Proyecto integrador: un motor de CD de principio a fin"
CLAVES = ["omega_causal", "aceleracion_max", "carga_mah", "omega_solver"]
UNIDADES = {"omega_causal": "rad/s", "aceleracion_max": "rad/s²",
            "carga_mah": "mAh", "omega_solver": "rad/s"}

# Tolerancias por clave: no se compara una velocidad con una aceleración usando
# el mismo margen. Los valores salen de la calibración: el camino correcto queda
# al menos tres veces más cerca que el equivocado.
_TOLERANCIAS = {"omega_causal": 0.002, "aceleracion_max": 0.05,
                "carga_mah": 0.005, "omega_solver": 0.002}


def datos(rng: random.Random) -> dict:
    """Parámetros del motor del alumno.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `R` (Ω), `L` (H), `Ke` y `Kt`, `J` (kg·m²), `b` (N·m·s), `V` (V),
        `TL` (N·m), `t_final` (s), `dt` (s, paso del lazo), `L_mH` (mH),
        `tau_electrica_ms` (ms) y `tau_mecanica` (s).
    """
    resistencia = round(rng.uniform(1.5, 2.5), 2)
    inductancia = round(rng.uniform(4.0e-3, 6.0e-3), 5)
    constante = round(rng.uniform(0.04, 0.06), 3)
    inercia = round(rng.uniform(0.8e-3, 1.2e-3), 5)
    friccion = round(rng.uniform(0.8e-3, 1.2e-3), 5)
    tension = round(rng.uniform(10.0, 14.0), 2)
    carga = round(rng.uniform(0.005, 0.02), 3)
    return {"R": resistencia, "L": inductancia, "Ke": constante, "Kt": constante,
            "J": inercia, "b": friccion, "V": tension, "TL": carga,
            "t_final": 0.5, "dt": 0.001,
            "L_mH": round(inductancia * 1000.0, 2),
            "tau_electrica_ms": round(inductancia / resistencia * 1000.0, 3),
            "tau_mecanica": round(inercia / friccion, 3)}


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


def lazo_causal(datos: dict) -> dict:
    """Corre el motor con un bucle de Euler de paso fijo y saca los indicadores.

    Es la referencia de las partes A y B: un lazo de 1 ms, la aceleración por
    diferencia centrada sobre esa malla y la carga por la regla de la derecha.

    Args:
        datos: lo que devuelve `datos()`.

    Returns:
        dict: `{"omega_causal", "aceleracion_max", "carga_mah", "t",
        "corriente", "omega"}`.
    """
    dt = datos["dt"]
    pasos = int(round(datos["t_final"] / dt))
    t = np.arange(pasos + 1) * dt
    corriente = np.zeros(pasos + 1)
    omega = np.zeros(pasos + 1)
    for i in range(pasos):
        di_dt, domega_dt = motor(t[i], [corriente[i], omega[i]], datos)
        corriente[i + 1] = corriente[i] + di_dt * dt
        omega[i + 1] = omega[i] + domega_dt * dt
    aceleraciones = [(omega[k + 1] - omega[k - 1]) / (t[k + 1] - t[k - 1])
                     for k in range(1, pasos)]
    carga_mah = float(np.sum(corriente[1:] * np.diff(t))) / 3.6
    return {"omega_causal": float(omega[-1]),
            "aceleracion_max": float(max(abs(valor) for valor in aceleraciones)),
            "carga_mah": carga_mah, "t": t, "corriente": corriente, "omega": omega}


def referencia(datos: dict, metodo: str) -> dict:
    """Resultado correcto del proyecto con el método declarado en la parte C.

    Args:
        datos: lo que devuelve `datos()`.
        metodo: el método de `solve_ivp` que declaró el alumno.

    Returns:
        dict: las cuatro claves del proyecto.
    """
    from scipy.integrate import solve_ivp

    causal = lazo_causal(datos)
    solucion = solve_ivp(motor, [0.0, datos["t_final"]], [0.0, 0.0], args=(datos,),
                         method=metodo, rtol=1e-8, atol=1e-10, t_eval=causal["t"])
    return {"omega_causal": causal["omega_causal"],
            "aceleracion_max": causal["aceleracion_max"],
            "carga_mah": causal["carga_mah"],
            "omega_solver": float(solucion.y[1][-1])}


METODOS = {
    "RK45": {"puntos": 20.0, "tol": _TOLERANCIAS,
             "nota": "Correcto: es un sistema no rígido y el adaptativo por defecto "
                     "resuelve con pocas evaluaciones."},
    "DOP853": {"puntos": 18.0, "tol": _TOLERANCIAS,
               "nota": "Correcto: más orden del necesario; cuesta un poco más por paso."},
    "LSODA": {"puntos": 18.0, "tol": _TOLERANCIAS,
              "nota": "Correcto: elige solo entre explícito e implícito; aquí no había "
                      "rigidez que lo justificara."},
    "BDF": {"puntos": 14.0, "tol": _TOLERANCIAS,
            "nota": "Funciona, pero es implícito: sin rigidez, paga más por paso."},
    "Radau": {"puntos": 14.0, "tol": _TOLERANCIAS,
              "nota": "Funciona, pero es el más caro por paso y aquí no hacía falta."},
}
