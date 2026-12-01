"""Pregunta 3 del cuaderno 04 · el paso lo impone la estabilidad.

Mitad "código" de `p03_paso_por_estabilidad.md`. Se contesta en el cierre del
caso, cuando el alumno ya vio el costo de cada integrador.
"""

import random

TITULO = "Quién impone el paso: precisión o estabilidad"
CORRECTA = 3          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: en un sistema rígido el método explícito tiene que usar un paso "
    "tan chico como la escala más rápida para no amplificar el error, aunque la "
    "solución que se dibuja vaya lenta. Un método implícito (BDF, Radau, LSODA) "
    "no tiene esa restricción y avanza con pasos grandes."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valores para los huecos del .md.
    """
    rng = random.Random(semilla + 906)
    return {"TAU_E": rng.choice(["0.0001", "0.00015", "0.0002"]),
            "TAU_M": rng.choice(["0.5", "1", "2"]),
            "VECES": rng.choice(["50", "100", "110"])}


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
        "Dos escalas de tiempo muy distintas en el mismo sistema: pregúntate "
        "cuál de las dos obliga al método explícito a dar pasos chicos."
    )
