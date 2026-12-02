"""Pregunta 3 del cuaderno 05 · qué método entregar y cómo justificarlo."""

import random

TITULO = "Qué método entregar en el proyecto"
CORRECTA = 3          # 1-based: la opción marcada [x] en el .md
PESO = 20.0

EXPLICACION = (
    "Correcto: para entregar un número se usa el integrador adaptativo y se "
    "declara la tolerancia y el costo (nfev); el lazo causal se reporta aparte "
    "como lo que es, la versión que cabría en un microcontrolador. Un implícito "
    "no es mejor por ser implícito: si no hay rigidez, paga más por paso."
)


def variables(semilla: int) -> dict:
    """Datos del enunciado para este alumno.

    Args:
        semilla: entero derivado de su número de control.

    Returns:
        dict[str, str]: valores para los huecos del .md.
    """
    rng = random.Random(semilla + 1003)
    return {"DESV": rng.choice(["0.05", "0.07", "0.12"]),
            "NFEV": rng.choice(["60", "80", "120", "200"]),
            "PASOS": rng.choice(["5", "10", "20"]),
            "TAU": rng.choice(["2.2", "3.0", "3.6"]),
            "TAUM": rng.choice(["0.8", "1.0", "1.2"])}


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
        "Pregúntate qué evidencia puedes mostrar de que el método era el "
        "adecuado, y recuerda que tu motor no es rígido."
    )
