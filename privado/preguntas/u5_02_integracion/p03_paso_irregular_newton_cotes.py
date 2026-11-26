"""Pregunta 3 del cuaderno 02 · Newton–Cotes con paso irregular.

Mitad "código" de `p03_paso_irregular_newton_cotes.md`. Es la pregunta de cierre
del caso de la batería.
"""

import random

TITULO = "Newton–Cotes con paso irregular"
CORRECTA = 3
PESO = 20.0

EXPLICACION = (
    "Correcto: el trapecio se escribe con el ancho de cada intervalo y sigue "
    "siendo válido con paso irregular (ecuación 21.22). Simpson necesita "
    "intervalos iguales: su ganancia de orden sale de que los tres nodos están "
    "equiespaciados. Interpolar a una malla uniforme inventa datos y arrastra "
    "su propio error."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valores para los huecos ``{{dt_min}}`` y ``{{dt_max}}``.
    """
    rng = random.Random(semilla + 606)
    return {"dt_min": f"{rng.choice([0.1, 0.5, 1.0]):g}",
            "dt_max": f"{rng.choice([2.0, 3.0, 5.0]):g}"}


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
        "Mira qué supone cada regla sobre la separación entre nodos. Solo una "
        "de las tres no supone nada."
    )
