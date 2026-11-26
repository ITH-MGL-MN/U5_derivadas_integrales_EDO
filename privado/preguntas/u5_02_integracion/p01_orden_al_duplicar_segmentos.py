"""Pregunta 1 del cuaderno 02 · el orden del trapecio al refinar.

Mitad "código" de `p01_orden_al_duplicar_segmentos.md`.
"""

import random

TITULO = "Duplicar los segmentos del trapecio"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: el error del trapecio es proporcional al cuadrado del paso, así "
    "que al dividir el paso entre dos el error cae a la cuarta parte. Es la "
    "pendiente 2 de la gráfica del laboratorio. Simpson, en cambio, cae a la "
    "dieciseisava parte porque es de cuarto orden."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valor para el hueco ``{{n}}`` del .md.
    """
    rng = random.Random(semilla + 404)
    return {"n": rng.choice([4, 6, 8, 10, 12])}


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
        "Vuelve al panel 3 del laboratorio: en escala logarítmica, ¿qué "
        "pendiente tiene la recta del trapecio?"
    )
