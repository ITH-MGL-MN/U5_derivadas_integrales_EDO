"""Pregunta 2 del cuaderno 03 · por qué RK4 no necesita derivadas analíticas.

Mitad "código" de `p02_rk4_sin_derivadas.md`. Se contesta al terminar el
laboratorio de un paso, cuando ya se vieron las pendientes de los tres métodos.
"""

import random

TITULO = "Cómo logra RK4 el cuarto orden sin derivar"
CORRECTA = 2
PESO = 20.0

EXPLICACION = (
    "Correcto: RK4 no deriva la función, la evalúa cuatro veces dentro del paso "
    "(inicio, dos veces en el medio y final) y combina esas pendientes con pesos "
    "1-2-2-1. Esos pesos están elegidos para que los términos de error se "
    "cancelen hasta el cuarto orden: es la idea de la figura 25.15."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valor para el hueco ``{{h}}`` del .md.
    """
    rng = random.Random(semilla + 909)
    return {"h": rng.choice(["0.5", "1", "0.25"])}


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
        "Mira el panel 2 del laboratorio: los tres métodos usan solo la pendiente, "
        "y RK4 la usa cuatro veces por paso. ¿Para qué servirán esas cuatro?"
    )
