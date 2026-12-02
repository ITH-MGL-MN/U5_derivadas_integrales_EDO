"""Pregunta 1 del cuaderno 05 · qué decide el paso del lazo causal."""

import random

TITULO = "El lazo, su paso y su precio"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: con un paso cuatro veces mayor el lazo da cuatro veces menos pasos "
    "por segundo, así que trabaja menos y llega igual al final, pero el error de "
    "Euler crece con el paso (su error global es de orden h). Se gana tiempo de "
    "cómputo y se pierde exactitud. Ojo con la estabilidad: no explota siempre, "
    "sólo cuando el paso rebasa el límite 2/|lambda_max| de la parte rápida."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valores para los huecos ``{{H}}`` y ``{{TAU}}``.
    """
    rng = random.Random(semilla + 1001)
    return {"H": rng.choice(["1", "2"]),
            "TAU": rng.choice(["2.2", "3.0", "3.6", "4.5"])}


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
        "Piensa cuántos pasos da el lazo en un segundo con cada paso, y qué "
        "orden de error tiene Euler."
    )
