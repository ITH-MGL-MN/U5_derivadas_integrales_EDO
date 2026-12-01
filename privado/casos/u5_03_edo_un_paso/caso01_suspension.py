"""Caso del cuaderno 03 · suspensión de un robot (masa, resorte y amortiguador).

El enunciado está en `caso01_suspension.md`; aquí vive la rúbrica y la
referencia, que resuelve el sistema de espacio de estados con el método que el
alumno declare.
"""

from __future__ import annotations

import random

import numpy as np

TITULO = "Suspensión de un robot: masa, resorte y amortiguador"
CLAVES = ["x_max"]
UNIDADES = {"x_max": "m"}


def datos(rng: random.Random) -> dict:
    """Parámetros del sistema masa-resorte-amortiguador del alumno.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `m` (kg), `c` (N·s/m), `k` (N/m), `F` (N), `t_final` (s),
        `frecuencia` (rad/s, la natural) y `dt_recomendado` (s).
    """
    masa = round(rng.uniform(0.8, 2.5), 2)
    rigidez = round(rng.uniform(45.0, 130.0), 1)
    amortiguamiento = round(rng.uniform(2.0, 9.0), 2)
    fuerza = round(rng.uniform(6.0, 20.0), 2)
    frecuencia = float(np.sqrt(rigidez / masa))
    # Paso fijo de 10 ms: es el que se usa en un lazo de control real y el que
    # se le pide al alumno si elige Euler.
    dt = 0.01
    return {"m": masa, "c": amortiguamiento, "k": rigidez, "F": fuerza,
            "t_final": 3.0, "frecuencia": round(frecuencia, 3), "dt_recomendado": dt}


def estado(t, variables, datos: dict) -> list:
    """Derivadas del sistema en forma de dos ecuaciones de primer orden.

    Args:
        t: instante (no se usa, el sistema es autónomo).
        variables: `[x, v]`.
        datos: parámetros del sistema.

    Returns:
        list: `[v, (F - c v - k x) / m]`.
    """
    posicion, velocidad = variables
    aceleracion = (datos["F"] - datos["c"] * velocidad - datos["k"] * posicion) / datos["m"]
    return [velocidad, aceleracion]


def referencia(datos: dict, metodo: str) -> dict:
    """Desplazamiento máximo del sistema con el método declarado.

    Args:
        datos: lo que devuelve `datos()`.
        metodo: uno de los admitidos en `METODOS`.

    Returns:
        dict: `{"x_max": float}` en metros.
    """
    from scipy.integrate import solve_ivp

    if metodo == "Euler":
        paso = datos["dt_recomendado"]
        malla = np.arange(0.0, datos["t_final"] + 1e-12, paso)
        variables = np.array([0.0, 0.0])
        posiciones = [0.0]
        for indice in range(malla.size - 1):
            derivadas = estado(malla[indice], variables, datos)
            variables = variables + np.array(derivadas) * paso
            posiciones.append(float(variables[0]))
        return {"x_max": float(np.max(np.abs(posiciones)))}

    solucion = solve_ivp(estado, [0.0, datos["t_final"]], [0.0, 0.0],
                         args=(datos,), method=metodo, rtol=1e-8, atol=1e-10,
                         dense_output=True)
    malla = np.linspace(0.0, datos["t_final"], 6000)
    return {"x_max": float(np.max(np.abs(solucion.sol(malla)[0])))}


METODOS = {
    "RK45": {"puntos": 20.0, "tol": 0.01,
             "nota": "Correcto: el integrador por defecto para un sistema no rígido."},
    "RK23": {"puntos": 18.0, "tol": 0.01,
             "nota": "Aceptable: menos orden y más evaluaciones que RK45."},
    "BDF": {"puntos": 14.0, "tol": 0.01,
            "nota": "Funciona, pero es implícito: aquí no hay rigidez que lo justifique."},
    "Euler": {"puntos": 10.0, "tol": 0.02,
              "nota": "Suficiente con el paso recomendado, pero caro en pasos y frágil si "
                      "el sistema fuera más rápido."},
}
