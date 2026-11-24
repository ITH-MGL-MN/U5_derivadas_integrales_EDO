"""Pregunta 2 del cuaderno 01 · qué pasa en los extremos de la señal.

Mitad "código" de `p02_extremos_de_la_senal.md`.
"""

import random

TITULO = "Los extremos de la señal y la diferencia centrada"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: la centrada necesita un vecino a cada lado. En el primer y el "
    "último punto se usa una diferencia de un solo lado (adelante o atrás), que "
    "baja a O(h). Por eso el laboratorio deja esos dos valores sin calcular."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valores para los huecos ``{{N}}`` y ``{{h}}`` del .md.
    """
    rng = random.Random(semilla + 202)
    return {
        "N": rng.choice([500, 1000, 2000, 4000]),
        "h": rng.choice(["0.5", "1", "2"]),
    }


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
        "Mira el arreglo que devolvió el laboratorio: hay dos posiciones que "
        "quedaron vacías. Pregúntate por qué."
    )
