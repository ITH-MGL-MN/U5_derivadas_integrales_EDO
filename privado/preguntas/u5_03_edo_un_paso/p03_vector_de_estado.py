"""Pregunta 3 del cuaderno 03 · reducir un sistema de segundo orden.

Mitad "código" de `p03_vector_de_estado.md`. Es la pregunta de cierre del caso
de la suspensión.
"""

import random

TITULO = "El vector de estado de una ecuación de segundo orden"
CORRECTA = 2
PESO = 20.0

EXPLICACION = (
    "Correcto: se introduce la velocidad como incógnita y queda un sistema de dos "
    "ecuaciones de primer orden, [x, v]. La aceleración no hace falta como "
    "incógnita porque se despeja de la ecuación. Con ese vector, solve_ivp "
    "devuelve dos filas: la posición y la velocidad."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valor para el hueco ``{{F}}`` del .md.
    """
    rng = random.Random(semilla + 1010)
    return {"F": f"{rng.uniform(6.0, 20.0):.2f}"}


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
        "Un integrador necesita una pendiente por incógnita. Si la ecuación tiene "
        "segunda derivada, ¿cuántas incógnitas de primer orden hacen falta?"
    )
