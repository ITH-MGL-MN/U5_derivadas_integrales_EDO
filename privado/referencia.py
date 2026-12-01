"""Implementaciones de referencia de las seis funciones que programa el alumno.

Este archivo calcula, no revisa: aquí no hay respuestas de alumno, ni pesos, ni
preguntas. Quien compara es `califica.py`.

Regla de nombres: toda función de este archivo empieza con `_ref_`. Es
obligatorio, porque en modo blob (Colab) el paquete comparte un solo espacio de
nombres con el cuaderno: si aquí se llamara `derivada_atras`, la celda donde el
alumno define la suya borraría la referencia y `practica()` compararía la
función del alumno contra sí misma.

Los números de ecuación y los valores de prueba son los del libro *Métodos
numéricos para ingenieros*, 7ª ed. (capítulos 6 y 7 del texto, temas 21–26).
"""

from __future__ import annotations

import random

# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------


def _ref_deltas(t) -> list:
    """Diferencias entre muestras consecutivas.

    Args:
        t: secuencia de tiempos o de abscisas, estrictamente creciente.

    Returns:
        list[float]: `[t[1]-t[0], t[2]-t[1], ...]`.

    Raises:
        ValueError: si hay menos de dos muestras o dos tiempos se repiten.
    """
    if len(t) < 2:
        raise ValueError("Necesito al menos dos muestras en t.")
    deltas = [t[k + 1] - t[k] for k in range(len(t) - 1)]
    if any(d == 0 for d in deltas):
        raise ValueError("Dos muestras de t están en el mismo instante.")
    return deltas


# ---------------------------------------------------------------------------
# Cuaderno 01 · Derivación numérica
# ---------------------------------------------------------------------------


def _ref_derivada_atras(t, y, i):
    """Derivada en la muestra `i` por diferencia hacia atrás.

    Libro: figura 23.2 (diferencia hacia atrás, primer orden). No tiene número
    de ecuación propio: el libro la presenta dentro de la figura.

    Args:
        t: tiempos de las muestras, crecientes.
        y: valores muestreados, misma longitud que `t`.
        i: índice de la muestra donde se estima la derivada (1 o mayor).

    Returns:
        float: la derivada estimada, con error de truncamiento O(h).

    Raises:
        ValueError: si `i` es menor que 1 o mayor que el último índice.

    Ejemplo:
        >>> _ref_derivada_atras([0.0, 0.25, 0.5], [1.2, 1.103515625, 0.925], 2)
        -0.7140625
    """
    if i < 1:
        raise ValueError("La diferencia hacia atrás necesita una muestra anterior: i >= 1.")
    if i > len(y) - 1:
        raise ValueError(f"i={i} no existe en una tabla de {len(y)} muestras.")
    return (y[i] - y[i - 1]) / (t[i] - t[i - 1])


def _ref_derivada_centrada(t, y, i):
    """Derivada en la muestra `i` por diferencia centrada.

    Libro: figura 23.3 (diferencia centrada, segundo orden con espaciado
    uniforme). Con espaciado irregular sigue siendo válida, pero baja a primer
    orden.

    Args:
        t: tiempos de las muestras, crecientes.
        y: valores muestreados, misma longitud que `t`.
        i: índice de la muestra donde se estima la derivada.

    Returns:
        float: la derivada estimada.

    Raises:
        ValueError: si `i` no tiene una muestra a cada lado.

    Ejemplo:
        >>> t = [0.25, 0.5, 0.75]
        >>> y = [1.103515625, 0.925, 0.636328125]
        >>> _ref_derivada_centrada(t, y, 1)
        -0.934375
    """
    if i < 1 or i > len(y) - 2:
        raise ValueError("La diferencia centrada necesita muestra anterior y siguiente: 1 <= i <= len-2.")
    return (y[i + 1] - y[i - 1]) / (t[i + 1] - t[i - 1])


def _caso_derivada_atras(rng: random.Random) -> tuple:
    """Caso con los datos del alumno para `derivada_atras`.

    Args:
        rng: generador ya sembrado con su número de control.

    Returns:
        tuple: `(t, y, i)` listo para llamar a la función.
    """
    h = rng.choice([0.05, 0.1, 0.2])
    x0 = round(rng.uniform(0.2, 1.0), 2)
    t = [round(x0 + k * h, 6) for k in range(3)]
    y = [round(1.2 - 0.25 * x + 0.5 * x**2 - 0.1 * x**3, 9) for x in t]
    return (t, y, 2)


def _caso_derivada_centrada(rng: random.Random) -> tuple:
    """Caso con los datos del alumno para `derivada_centrada`.

    Args:
        rng: generador ya sembrado con su número de control.

    Returns:
        tuple: `(t, y, i)` listo para llamar a la función.
    """
    h = rng.choice([0.02, 0.05, 0.1])
    x0 = round(rng.uniform(0.2, 1.0), 2)
    t = [round(x0 + k * h, 6) for k in range(3)]
    y = [round(0.8 + 0.3 * x - 0.2 * x**2 + 0.05 * x**3, 9) for x in t]
    return (t, y, 1)


# ---------------------------------------------------------------------------
# Cuaderno 02 · Integración numérica
# ---------------------------------------------------------------------------


def _ref_integral_izquierda(t, y):
    """Integral por la regla del rectángulo con el valor de la izquierda.

    Extensión del curso para datos muestreados: el libro trae el trapecio
    (ec. 21.3 y 21.9) y la fórmula abierta de un segmento (tabla 21.4), no la
    regla del rectángulo. En un microcontrolador esta es la que se escribe
    cuando se acumula `I += y[k] * dt`.

    Args:
        t: tiempos de las muestras, crecientes.
        y: valores muestreados, misma longitud que `t`.

    Returns:
        float: la integral aproximada.

    Raises:
        ValueError: si hay menos de dos muestras o un intervalo nulo.

    Ejemplo:
        >>> _ref_integral_izquierda([0.0, 0.8], [0.2, 0.232])
        0.16000000000000003
    """
    deltas = _ref_deltas(t)
    return sum(y[k] * deltas[k] for k in range(len(deltas)))


def _ref_integral_derecha(t, y):
    """Integral por la regla del rectángulo con el valor de la derecha.

    Es la forma causal: en el instante `k+1` solo se conoce `y[k+1]`, así que es
    la que se usa en un lazo de tiempo real. Extensión del curso (ver
    `_ref_integral_izquierda`).

    Args:
        t: tiempos de las muestras, crecientes.
        y: valores muestreados, misma longitud que `t`.

    Returns:
        float: la integral aproximada.

    Raises:
        ValueError: si hay menos de dos muestras o un intervalo nulo.

    Ejemplo:
        >>> _ref_integral_derecha([0.0, 0.8], [0.2, 0.232])
        0.18560000000000004
    """
    deltas = _ref_deltas(t)
    return sum(y[k + 1] * deltas[k] for k in range(len(deltas)))


def _ref_integral_punto_medio(t, y):
    """Integral por la regla del punto medio sobre datos muestreados.

    Con muestras no se conoce `f` en el punto medio del intervalo, así que se
    promedia el valor de los extremos. Ojo: con datos tabulados esta regla
    coincide numéricamente con el trapecio (ec. 21.3) — el cuaderno lo usa como
    evidencia de que, sin la función, no se gana orden.

    Args:
        t: tiempos de las muestras, crecientes.
        y: valores muestreados, misma longitud que `t`.

    Returns:
        float: la integral aproximada.

    Raises:
        ValueError: si hay menos de dos muestras o un intervalo nulo.

    Ejemplo:
        >>> _ref_integral_punto_medio([0.0, 0.4, 0.8], [0.2, 2.456, 0.232])
        1.0688
    """
    deltas = _ref_deltas(t)
    return sum(0.5 * (y[k] + y[k + 1]) * deltas[k] for k in range(len(deltas)))


def _caso_integrales(rng: random.Random, n: int) -> tuple:
    """Tabla de muestras del alumno, común a las tres reglas del rectángulo.

    Args:
        rng: generador ya sembrado con su número de control.
        n: número de muestras deseadas.

    Returns:
        tuple: `(t, y)` con tiempos irregulares y una señal suave más un
        pequeño ruido, como la que entrega un sensor.
    """
    t = [0.0]
    for _ in range(n - 1):
        t.append(round(t[-1] + rng.choice([0.04, 0.05, 0.1, 0.2]), 4))
    y = [round(2.0 + 1.5 * ti - 0.4 * ti**2 + rng.uniform(-0.05, 0.05), 6) for ti in t]
    return (t, y)


def _caso_integral_izquierda(rng: random.Random) -> tuple:
    """Caso con los datos del alumno para `integral_izquierda`."""
    return _caso_integrales(rng, 5)


def _caso_integral_derecha(rng: random.Random) -> tuple:
    """Caso con los datos del alumno para `integral_derecha`."""
    return _caso_integrales(rng, 5)


def _caso_integral_punto_medio(rng: random.Random) -> tuple:
    """Caso con los datos del alumno para `integral_punto_medio`."""
    return _caso_integrales(rng, 5)


# ---------------------------------------------------------------------------
# Cuaderno 03 · EDO de un paso
# ---------------------------------------------------------------------------


def _ref_euler_paso(f, t, y, h):
    """Un paso del método de Euler.

    Libro: ecuación (25.2), `y[i+1] = y[i] + f(x[i], y[i]) * h`.

    Args:
        f: función `f(t, y)` que devuelve la pendiente.
        t: instante actual.
        y: valor actual de la solución.
        h: tamaño del paso, positivo.

    Returns:
        float: el valor estimado en `t + h`.

    Raises:
        ValueError: si `h` no es positivo.

    Ejemplo:
        >>> _ref_euler_paso(lambda t, y: -2 * t**3 + 12 * t**2 - 20 * t + 8.5, 0.0, 1.0, 0.5)
        5.25
    """
    if h <= 0:
        raise ValueError("El paso h debe ser positivo.")
    return y + f(t, y) * h


def _pendiente_del_caso(t, y):
    """Pendiente del caso del alumno: f(t, y) = 4t - 0.5y.

    Es una función con nombre y no una lambda, para que el enunciado pueda
    mostrarla como fórmula en vez de imprimir el objeto función.

    Args:
        t: instante.
        y: valor actual.

    Returns:
        float: la pendiente.
    """
    return 4.0 * t - 0.5 * y


_pendiente_del_caso.texto = "f(t, y) = 4t - 0.5y"


def _caso_euler_paso(rng: random.Random) -> tuple:
    """Caso con los datos del alumno para `euler_paso`.

    La pendiente es una función con nombre: el alumno no tiene que escribirla.

    Args:
        rng: generador ya sembrado con su número de control.

    Returns:
        tuple: `(f, t0, y0, h)` listo para llamar a la función.
    """
    h = rng.choice([0.1, 0.25, 0.5])
    y0 = round(rng.uniform(0.5, 2.0), 3)
    t0 = round(rng.uniform(0.0, 1.0), 2)
    return (_pendiente_del_caso, t0, y0, h)


# ---------------------------------------------------------------------------
# El registro: la fuente única de firma, referencia, tolerancia y casos
# ---------------------------------------------------------------------------

ESPECIFICACIONES = {
    "derivada_atras": {
        "firma": "derivada_atras(t, y, i)",
        "referencia": _ref_derivada_atras,
        "tol": 1e-9,
        "unidades": "las de y entre las de t",
        "libro": "figura 23.2",
        "cuaderno": "u5_01_derivacion",
        "casos": [
            {"args": ([0.0, 0.25, 0.5], [1.2, 1.103515625, 0.925], 2),
             "nota": "ejemplo 23.1 del libro: -0.714"},
            {"args": ([0.0, 0.1, 0.35], [0.0, 1.0, 3.0], 2),
             "nota": "espaciado desigual: 8.0"},
        ],
        "caso_semilla": _caso_derivada_atras,
        "ayuda": "Revisa que uses la muestra anterior (i-1) y el intervalo entre i e i-1.",
    },
    "derivada_centrada": {
        "firma": "derivada_centrada(t, y, i)",
        "referencia": _ref_derivada_centrada,
        "tol": 1e-9,
        "unidades": "las de y entre las de t",
        "libro": "figura 23.3",
        "cuaderno": "u5_01_derivacion",
        "casos": [
            {"args": ([0.25, 0.5, 0.75], [1.103515625, 0.925, 0.636328125], 1),
             "nota": "ejemplo 23.1 del libro: -0.934"},
            {"args": ([0.0, 0.1, 0.2], [0.0, 0.1996668333, 0.3894183423], 1),
             "nota": "seno con h = 0.1: 1.947 (el valor exacto es cos 0.1 = 0.995)"},
            {"args": ([0.0, 0.1, 0.35], [0.0, 1.0, 3.0], 1),
             "nota": "espaciado desigual: 8.571"},
        ],
        "caso_semilla": _caso_derivada_centrada,
        "ayuda": "La centrada usa las dos muestras que rodean el punto y el intervalo total entre ellas.",
    },
    "integral_izquierda": {
        "firma": "integral_izquierda(t, y)",
        "referencia": _ref_integral_izquierda,
        "tol": 1e-9,
        "unidades": "las de y multiplicadas por las de t",
        "libro": "extensión del curso (trapecio: ec. 21.3 y 21.9)",
        "cuaderno": "u5_02_integracion",
        "casos": [
            {"args": ([0.0, 0.8], [0.2, 0.232]),
             "nota": "ejemplo 21.1 del libro, un solo intervalo: 0.16"},
            {"args": ([0.0, 0.4, 0.8], [0.2, 2.456, 0.232]),
             "nota": "ejemplo 21.1 con dos intervalos: 1.0624"},
        ],
        "caso_semilla": _caso_integral_izquierda,
        "ayuda": "Multiplica el valor de la muestra izquierda por el ancho del intervalo.",
    },
    "integral_derecha": {
        "firma": "integral_derecha(t, y)",
        "referencia": _ref_integral_derecha,
        "tol": 1e-9,
        "unidades": "las de y multiplicadas por las de t",
        "libro": "extensión del curso (trapecio: ec. 21.3 y 21.9)",
        "cuaderno": "u5_02_integracion",
        "casos": [
            {"args": ([0.0, 0.8], [0.2, 0.232]),
             "nota": "ejemplo 21.1 del libro, un solo intervalo: 0.1856"},
            {"args": ([0.0, 0.4, 0.8], [0.2, 2.456, 0.232]),
             "nota": "ejemplo 21.1 con dos intervalos: 1.0752"},
        ],
        "caso_semilla": _caso_integral_derecha,
        "ayuda": "Es la forma causal: usa el valor de la muestra derecha, que es el que acabas de leer.",
    },
    "integral_punto_medio": {
        "firma": "integral_punto_medio(t, y)",
        "referencia": _ref_integral_punto_medio,
        "tol": 1e-9,
        "unidades": "las de y multiplicadas por las de t",
        "libro": "tabla 21.4 (forma abierta de un segmento)",
        "cuaderno": "u5_02_integracion",
        "casos": [
            {"args": ([0.0, 0.8], [0.2, 0.232]),
             "nota": "ejemplo 21.1 del libro: 0.1728, el mismo valor del trapecio"},
            {"args": ([0.0, 0.4, 0.8], [0.2, 2.456, 0.232]),
             "nota": "ejemplo 21.1 con dos intervalos: 1.0688"},
        ],
        "caso_semilla": _caso_integral_punto_medio,
        "ayuda": "Con muestras no conoces el centro: promedia los dos extremos del intervalo.",
    },
    "euler_paso": {
        "firma": "euler_paso(f, t, y, h)",
        "referencia": _ref_euler_paso,
        "tol": 1e-9,
        "unidades": "las de y",
        "libro": "ecuación (25.2)",
        "cuaderno": "u5_03_edo_un_paso",
        "casos": [
            {"args": (lambda t, y: -2 * t**3 + 12 * t**2 - 20 * t + 8.5, 0.0, 1.0, 0.5),
             "nota": "ejemplo 25.1 del libro: 5.25"},
            {"args": (lambda t, y: 4 * 2.718281828459045 ** (0.8 * t) - 0.5 * y, 0.0, 2.0, 1.0),
             "nota": "ejemplo 25.5 del libro, primer paso de Euler: 5.0"},
        ],
        "caso_semilla": _caso_euler_paso,
        "ayuda": "Es un solo paso: y + pendiente * h. No hay bucle.",
    },
}
