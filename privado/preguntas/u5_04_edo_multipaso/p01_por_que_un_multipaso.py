"""Pregunta 1 del cuaderno 04 · de dónde sale el ahorro de un multipaso.

Mitad "código" de `p01_por_que_un_multipaso.md`. Se contesta al terminar la
introducción (2.1), antes de ver ninguna fórmula.
"""

import random

TITULO = "El ahorro de un multipaso"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: el multipaso no evalúa la pendiente en el interior del paso; usa "
    "las que ya tenía guardadas de los nodos anteriores. Por eso, con el mismo "
    "paso, cuesta una evaluación por paso donde RK4 cuesta cuatro."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valor para el hueco ``{{N}}`` del .md.
    """
    rng = random.Random(semilla + 904)
    return {"N": rng.choice([8, 16, 40, 80, 200])}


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
        "Fíjate en qué evalúa cada método dentro del paso y qué puede reutilizar "
        "de los pasos que ya hizo."
    )
