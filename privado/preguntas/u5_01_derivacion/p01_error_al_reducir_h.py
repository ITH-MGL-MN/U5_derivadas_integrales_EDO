"""Pregunta 1 del cuaderno 01 · el compromiso del paso `h`.

Mitad "código" de `p01_error_al_reducir_h.md`: guarda cuál opción es la
correcta, cuánto vale y qué decirle al alumno. El enunciado y las opciones
viven en el `.md`, con el mismo nombre.
"""

import random

TITULO = "El compromiso del paso h frente al ruido"
CORRECTA = 2          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: el error de truncamiento cae como h al cuadrado, pero el ruido se "
    "amplifica como 1/h. Al refinar se gana hasta que el segundo término manda; "
    "a partir de ahí, reducir h empeora la estimación."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valores para los huecos ``{{N}}`` y ``{{T}}`` del .md.
    """
    rng = random.Random(semilla + 101)
    return {
        "N": rng.choice([256, 512, 1024, 2048]),
        "T": rng.choice([1, 2, 5]),
    }


def revisar(respuesta, datos=None) -> tuple[bool, str]:
    """Dice si la respuesta es correcta y por qué.

    Args:
        respuesta: número de opción que eligió el alumno (1..4).
        datos: reservado para preguntas que siembran valores; aquí no se usa.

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
        "Vuelve a la figura 23.3: separa el error de truncamiento del ruido del "
        "sensor antes de decidir qué pasa al refinar."
    )
