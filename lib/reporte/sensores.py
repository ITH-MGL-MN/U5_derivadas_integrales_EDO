"""Sensor de línea: 8 fototransistores que forman un byte.

Un seguidor de línea no conoce su error lateral: conoce qué fototransistores
tienen la línea debajo. Este módulo modela eso de la forma más simple posible:

- 8 sensores en una tira, a `sensor_front` delante del centro del robot y
  separados `sep_sensor` entre sí.
- Cada sensor entrega 1 si la línea pasa debajo de él, 0 si no.
- Los 8 bits forman un byte (0 a 255).
- Del byte se lee el error: el centroide de los sensores encendidos, en metros.

Todo lo demás (el error real, el rumbo) es cosa de la simulación, no del sensor.
"""

from __future__ import annotations

import numpy as np

from . import modelo


def posiciones(x: float, y: float, theta: float,
               robot: dict = None) -> tuple[np.ndarray, np.ndarray]:
    """Posición en el mundo de cada uno de los 8 sensores.

    La tira va perpendicular al rumbo del robot, a `sensor_front` de su centro.
    El sensor `i` está a `(i - (n-1)/2) * sep` del centro de la tira.

    Args:
        x, y: posición del robot, en metros.
        theta: rumbo del robot, en radianes.
        robot: diccionario con `n_sensores`, `sep_sensor` y `sensor_front`.

    Returns:
        tuple: `(sx, sy)`, dos arreglos con la posición de cada sensor.
    """
    robot = modelo.ROBOT if robot is None else robot
    n = robot["n_sensores"]
    sep = robot["sep_sensor"]
    front = robot["sensor_front"]
    offsets = (np.arange(n) - (n - 1) / 2.0) * sep
    sx = x + front * np.cos(theta) - offsets * np.sin(theta)
    sy = y + front * np.sin(theta) + offsets * np.cos(theta)
    return sx, sy


def leer_bits(x: float, y: float, theta: float, p_flip: float = 0.0,
              rng: np.random.Generator = None, robot: dict = None) -> np.ndarray:
    """Los 8 bits que entrega la tira de fototransistores.

    Un sensor marca 1 si la línea (el estadio de `largo_recto` por
    `2*radio_pista`) pasa debajo de él, con un margen de medio `ancho_linea`.
    Con `p_flip > 0` se simula ruido eléctrico: cada bit puede leerse al revés.

    Args:
        x, y, theta: estado del robot.
        p_flip: probabilidad de que un bit salga mal.
        rng: generador de números aleatorios (para los flips).
        robot: parámetros del robot.

    Returns:
        ndarray: 8 enteros, cada uno 0 o 1.
    """
    robot = modelo.ROBOT if robot is None else robot
    sx, sy = posiciones(x, y, theta, robot)
    dentro = np.abs(modelo.error_de_linea(sx, sy, robot)) <= robot["ancho_linea"] / 2.0
    bits = dentro.astype(int)
    if p_flip > 0.0 and rng is not None:
        bits = bits ^ (rng.random(bits.size) < p_flip).astype(int)
    return bits


def byte(bits) -> int:
    """El byte que forman los 8 bits: bit `i` pesa `2**i`."""
    return int(sum(int(b) << i for i, b in enumerate(np.asarray(bits))))


def error_desde_bits(bits, robot: dict = None):
    """Error lateral (en metros) leído del byte.

    Es el centroide de los sensores encendidos, referido al centro de la tira.
    Si ningún sensor ve la línea, devuelve `None` (línea perdida). El signo
    coincide con el error real: positivo si el robot va por fuera.

    Args:
        bits: los 8 bits.
        robot: parámetros del robot.

    Returns:
        float | None: el error en metros, o `None` si no hay línea.
    """
    robot = modelo.ROBOT if robot is None else robot
    bits = np.asarray(bits)
    encendidos = np.flatnonzero(bits)
    if encendidos.size == 0:
        return None
    centroide = float(encendidos.mean())
    return (centroide - (robot["n_sensores"] - 1) / 2.0) * robot["sep_sensor"]


def leer(x: float, y: float, theta: float, p_flip: float = 0.0,
         rng: np.random.Generator = None, robot: dict = None) -> dict:
    """Una lectura completa: bits, byte y error.

    Returns:
        dict: `{"bits", "byte", "e"}`; `e` es `None` si la línea se perdió.
    """
    bits = leer_bits(x, y, theta, p_flip, rng, robot)
    return {"bits": bits, "byte": byte(bits), "e": error_desde_bits(bits, robot)}
