"""Pregunta 2 del cuaderno 04 · por qué el multipaso no desplazó a RK4.

Mitad "código" de `p02_no_es_autoarrancable.md`. Se contesta al terminar el
laboratorio de multipaso (4.4).
"""

import random

TITULO = "Por qué RK4 sigue ganando"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: el multipaso necesita historia, y al principio no hay. Hay que "
    "sembrarlo con un método de un paso, y si el paso cambia (que es lo que hace "
    "cualquier integrador adaptativo) hay que volver a sembrarlo. `ode113` lo "
    "hace: es Adams-Bashforth-Moulton de orden y paso variables. El costo de "
    "administrar esa historia es lo que se paga por ahorrar evaluaciones."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valor para el hueco ``{{H}}`` del .md.
    """
    rng = random.Random(semilla + 905)
    return {"H": rng.choice(["0.25", "0.5", "1.0"])}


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
        "Piensa qué pasa en el primer paso del intervalo, cuando todavía no hay "
        "valores anteriores que reutilizar."
    )
