"""Pregunta 1 del cuaderno 02 · qué distingue a una regla de integración.

Mitad "código" de `p01_que_cambia_entre_reglas.md`. Se contesta al terminar la
introducción (2.1), antes de ver las fórmulas: solo pide la idea geométrica.
"""

import random

TITULO = "Qué cambia entre una regla y otra"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: las muestras son las mismas para todas las reglas; lo que cambia "
    "es cómo se rellena el hueco entre dos muestras. Un rectángulo, un trapecio "
    "o una parábola dan áreas distintas, y cada relleno más elaborado compra un "
    "orden de error."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valor para el hueco ``{{n}}`` del .md.
    """
    rng = random.Random(semilla + 707)
    return {"n": rng.choice([20, 40, 100, 200])}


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
        "Si las muestras son las mismas para todas las reglas, el resultado solo "
        "puede cambiar en lo que se supone entre una muestra y la siguiente."
    )
