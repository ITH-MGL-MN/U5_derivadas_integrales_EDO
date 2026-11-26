"""Pregunta 2 del cuaderno 02 · la integración como filtro natural.

Mitad "código" de `p02_integrar_atenua_el_ruido.md`. Se contesta después del
laboratorio de las tres reglas del rectángulo.
"""

import random

TITULO = "¿Por qué integrar no amplifica el ruido?"
CORRECTA = 2
PESO = 20.0

EXPLICACION = (
    "Correcto: integrar es sumar, y las fluctuaciones de media cero se compensan "
    "parcialmente al acumular. Derivar es restar dos muestras vecinas: el ruido "
    "aparece completo y, además, dividido entre un paso pequeño. Por eso la "
    "integración suaviza y la derivación amplifica."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valor para el hueco ``{{sigma}}`` del .md.
    """
    rng = random.Random(semilla + 505)
    return {"sigma": f"{rng.choice([0.005, 0.01, 0.02, 0.05]):.3f}"}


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
        "Piensa en la operación: derivar resta dos muestras vecinas; integrar, "
        "suma muchas. ¿Qué le pasa al ruido en cada caso?"
    )
