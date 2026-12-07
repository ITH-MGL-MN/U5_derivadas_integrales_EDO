"""Geometría de la torre, los cables y la trayectoria del dron.

Los datos vienen del modelo de la tesis del profesor (Medina Gil Lamadrid,
en preparación): torre de celosía de 60 m con base de 6 m por 6 m, doble
circuito trifásico en configuración delta, 500 A de pico por fase a 60 Hz.

Sistema de coordenadas ENU: x = Este, y = Norte, z = Arriba; unidades del SI.
El campo magnético se maneja en microteslas (µT), que es la unidad de los
magnetómetros comerciales.
"""

from __future__ import annotations

import numpy as np

# --- Torre (solo se usa para dibujarla: el acero queda fuera del alcance) ---
TORRE = {
    "base": 3.0,        # m, media base (la torre va de -3 a +3 en x y en y)
    "altura": 60.0,     # m, de la base a la punta
    "panel": 5.0,       # m, altura de cada panel de la celosía
}

# --- Cables: doble circuito trifásico en delta ---
# Cada fase es un conductor recto que corre en la dirección +y.
CABLES = {
    "x": np.array([-5.0, -6.0, -5.0, 5.0, 6.0, 5.0]),
    "z": np.array([56.0, 48.0, 40.0, 56.0, 48.0, 40.0]),
    "y_inicio": -20.0,
    "y_fin": 20.0,
    "corriente_pico": 500.0,                     # A por fase
    "frecuencia": 60.0,                          # Hz
    "desfase": np.deg2rad([0.0, 120.0, 240.0,    # circuito 1: A, B, C
                           180.0, 300.0, 60.0]),  # circuito 2: A', B', C'
    "nombres": ("A", "B", "C", "A'", "B'", "C'"),
}

# --- Campo magnético terrestre en Hermosillo (componentes ENU) ---
TIERRA = np.array([0.0, 35.0, -13.6])   # µT

# --- Trayectoria del dron: cruce perpendicular a la línea ---
DRON = {
    "x_inicio": 20.0,     # m, arranca al este de la línea
    "x_fin": -20.0,       # m, termina al oeste
    "y": 0.0,             # m, justo en el plano de la torre
    "z": 44.0,            # m, entre el conductor de 40 m y el de 48 m
    "duracion": 12.0,     # s
    "muestreo": 10.0,     # Hz, frecuencia del magnetómetro
}

UMBRAL = 1.0              # µT, resolución típica de un magnetómetro de dron


def cables_segmentos() -> tuple[np.ndarray, np.ndarray]:
    """Extremos de los seis cables.

    Returns:
        tuple: `P1` y `P2`, cada uno de forma (3, 6), con el inicio y el fin de
        cada conductor. El orden de las columnas es el de `CABLES["nombres"]`.
    """
    x = CABLES["x"]
    z = CABLES["z"]
    y0 = np.full_like(x, CABLES["y_inicio"])
    y1 = np.full_like(x, CABLES["y_fin"])
    P1 = np.vstack([x, y0, z])
    P2 = np.vstack([x, y1, z])
    return P1, P2


def corriente(t, corriente_pico: float = None) -> np.ndarray:
    """Corriente instantánea de cada fase.

    Args:
        t: instante(s) en segundos. Puede ser un escalar o un arreglo.
        corriente_pico: amperes de pico; por omisión, el valor nominal del
            modelo (500 A). Sirve para plantear el escenario de peor caso.

    Returns:
        np.ndarray: corrientes en amperes; forma (6,) si `t` es escalar y
        (6, N) si `t` tiene N elementos.
    """
    pico = CABLES["corriente_pico"] if corriente_pico is None else corriente_pico
    t = np.atleast_1d(np.asarray(t, dtype=float))
    omega = 2.0 * np.pi * CABLES["frecuencia"]
    fases = pico * np.cos(omega * t[None, :] + CABLES["desfase"][:, None])
    return fases[:, 0] if fases.shape[1] == 1 else fases


def trayectoria(t, z: float = None) -> np.ndarray:
    """Posición del dron a lo largo del cruce.

    El dron vuela en línea recta de este a oeste, a la altura `z`, cruzando la
    línea de transmisión en el plano de la torre (y = 0).

    Args:
        t: instante o arreglo de instantes en segundos.
        z: altura de vuelo en metros; por omisión, la del modelo (44 m).

    Returns:
        np.ndarray: posiciones ENU en metros, de forma (3, N).
    """
    t = np.atleast_1d(np.asarray(t, dtype=float))
    alto = DRON["z"] if z is None else z
    fraccion = t / DRON["duracion"]
    x = DRON["x_inicio"] + (DRON["x_fin"] - DRON["x_inicio"]) * fraccion
    y = np.full_like(x, DRON["y"])
    zz = np.full_like(x, alto)
    return np.vstack([x, y, zz])


def velocidad() -> float:
    """Rapidez del dron en el cruce, en m/s."""
    return abs(DRON["x_fin"] - DRON["x_inicio"]) / DRON["duracion"]


def miembros_de_la_torre() -> tuple[np.ndarray, np.ndarray]:
    """Aristas de la celosía de la torre, para dibujarla.

    Genera las cuatro columnas de las esquinas, los miembros horizontales de
    cada nivel y las diagonales en X de cada panel.

    Returns:
        tuple: `P1` y `P2` de forma (3, M) con el inicio y el fin de cada
        miembro.
    """
    b = TORRE["base"]
    alto = TORRE["altura"]
    panel = TORRE["panel"]
    esquinas = np.array([[-b, b, b, -b], [-b, -b, b, b]], dtype=float)
    lados = ((0, 1), (1, 2), (2, 3), (3, 0))

    inicios, fines = [], []
    for k in range(4):
        inicios.append([esquinas[0, k], esquinas[1, k], 0.0])
        fines.append([esquinas[0, k], esquinas[1, k], alto])
    for z in np.arange(0.0, alto + panel / 2, panel):
        for a, c in lados:
            inicios.append([esquinas[0, a], esquinas[1, a], z])
            fines.append([esquinas[0, c], esquinas[1, c], z])
    for z in np.arange(0.0, alto - panel / 2, panel):
        for a, c in lados:
            inicios.append([esquinas[0, a], esquinas[1, a], z])
            fines.append([esquinas[0, c], esquinas[1, c], z + panel])
            inicios.append([esquinas[0, c], esquinas[1, c], z])
            fines.append([esquinas[0, a], esquinas[1, a], z + panel])
    return np.array(inicios).T, np.array(fines).T
