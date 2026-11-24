"""Pregunta 3 del cuaderno 01 · filtrar antes de derivar dos veces.

Mitad "código" de `p03_filtrar_antes_de_derivar.md`. Es la pregunta de cierre
del caso del brazo robótico: el alumno ya vio que sin filtrar la aceleración
sale inservible.
"""

import random

TITULO = "Derivar dos veces: ¿antes o después de filtrar?"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: el ruido se amplifica como 1/h en la primera derivada y como "
    "1/h² en la segunda. Filtrar después no sirve: el ruido ya se convirtió en "
    "oscilaciones de gran amplitud. Y reducir h empeora, porque el coeficiente "
    "del ruido crece."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valores para los huecos ``{{sigma}}`` y ``{{h}}``.
    """
    rng = random.Random(semilla + 303)
    return {
        "sigma": f"{rng.choice([0.002, 0.005, 0.01]):.3f}",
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
        "Separa los dos términos del error: el de truncamiento y el del ruido. "
        "Uno baja con h y el otro sube."
    )
