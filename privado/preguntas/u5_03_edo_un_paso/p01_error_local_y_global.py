"""Pregunta 1 del cuaderno 03 · error local contra error global.

Mitad "código" de `p01_error_local_y_global.md`. Se contesta al terminar la
introducción (2.1), antes de programar nada.
"""

import random

TITULO = "Error de un paso contra error acumulado"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: cada paso deja un error de orden h al cuadrado, pero hay del orden "
    "de 1/h pasos. Al multiplicar, queda un error de orden h. Por eso Euler es de "
    "primer orden en el resultado final, aunque su error por paso sea de segundo."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valor para el hueco ``{{N}}`` del .md.
    """
    rng = random.Random(semilla + 808)
    return {"N": rng.choice([10, 20, 50, 100, 200])}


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
        "El error de un paso no es el error del resultado: piensa cuántos pasos "
        "hay que dar para llegar al final."
    )
