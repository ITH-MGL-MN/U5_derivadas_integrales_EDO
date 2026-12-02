"""Pregunta 2 del cuaderno 05 · dónde buscar el pico de la aceleración."""

import random

TITULO = "Dónde está el pico de la aceleración"
CORRECTA = 3          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: la derivada se estima en cada punto interior de la malla con la "
    "diferencia centrada, y el máximo se busca sobre esos valores. Evaluar en "
    "t = 0 da la aceleración inicial (que es negativa y chica, porque la "
    "corriente todavía es cero) y quedarse con el máximo de omega confunde la "
    "variable con su derivada."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valores para los huecos ``{{N}}``, ``{{A}}`` y ``{{B}}``.
    """
    rng = random.Random(semilla + 1002)
    return {"N": rng.choice(["500", "500", "1000"]),
            "A": rng.choice(["5", "7", "9"]),
            "B": rng.choice(["15", "19", "22"])}


def revisar(respuesta, datos=None) -> tuple[bool, str]:
    """Dice si la respuesta es correcta y por qué.

    Args:
        respuesta: número de opción que eligió el alumno (1..4).
        datos: reservado; aquí no se usa.

    Returns:
        tuple[bool, str]: acierto y explicación.
    """
    try:
        elegida = int(respuesta)
    except (TypeError, ValueError):
        return False, "Escribe el número de la opción (1, 2, 3 o 4)."
    if elegida == CORRECTA:
        return True, EXPLICACION
    return False, (
        "El pico no está al principio ni al final: está donde la corriente es "
        "mayor. Y lo que se pide es una derivada, no un valor de la velocidad."
    )
