"""Convierte lo que hizo el alumno en puntos.

Dos fuentes de puntos: las preguntas teóricas (cada una vale su `PESO`) y el
caso de ingeniería (`casos.py`). Las actividades a mano no puntúan: solo son
evidencia.

Aquí no se imprime nada: los mensajes son de `api.py`. Este archivo decide.
"""

from __future__ import annotations

import math
import random

from . import ajustes, casos
from .casos import PUNTOS_METODO, PUNTOS_RESULTADO
from .identidad import alumno_activo, rng_de
from .referencia import ESPECIFICACIONES

# Estado de la sesión. Se reinicia al volver a ejecutar la celda 1.2.
RESPUESTAS: dict[str, bool] = {}
CASO = {"metodo": "", "resultados": {}, "puntos": 0.0, "detalle": {}}


def reiniciar() -> None:
    """Borra las respuestas y el caso de la sesión actual."""
    RESPUESTAS.clear()
    CASO.update({"metodo": "", "resultados": {}, "puntos": 0.0, "detalle": {}})


def comparar_funcion(funcion) -> dict:
    """Corre la función del alumno contra la referencia, caso por caso.

    Args:
        funcion: la función que escribió el alumno. Su `__name__` debe ser la
            clave del método en `ESPECIFICACIONES`.

    Returns:
        dict: `{"acierto": bool, "metodo": str, "filas": [dict], "ayuda": str}`.
        Cada fila trae `nota`, `esperado`, `obtenido`, `error` y `acierto`.

    Raises:
        KeyError: si el nombre de la función no está en el registro.
    """
    nombre = getattr(funcion, "__name__", "")
    if nombre not in ESPECIFICACIONES:
        raise KeyError(
            f"{nombre!r} no es una función de esta unidad. "
            f"Las válidas son: {', '.join(sorted(ESPECIFICACIONES))}."
        )
    spec = ESPECIFICACIONES[nombre]
    rng = rng_de(alumno_activo()["email"], sal=3)
    lista = list(spec["casos"]) + [{"args": spec["caso_semilla"](rng), "nota": "tu caso"}]

    filas, acierto_total = [], True
    for caso in lista:
        esperado = float(spec["referencia"](*caso["args"]))
        try:
            obtenido = float(funcion(*caso["args"]))
            error = abs(obtenido - esperado)
        except Exception as exc:  # noqa: BLE001 - el mensaje se muestra al alumno
            obtenido, error = float("nan"), float("nan")
            acierto_total = False
            filas.append({"nota": caso["nota"], "esperado": esperado, "obtenido": obtenido,
                          "error": error, "acierto": False, "excepcion": f"{type(exc).__name__}: {exc}"})
            continue
        acierto = math.isclose(obtenido, esperado, rel_tol=1e-9, abs_tol=float(spec["tol"]))
        acierto_total = acierto_total and acierto
        filas.append({"nota": caso["nota"], "esperado": esperado, "obtenido": obtenido,
                      "error": error, "acierto": acierto})

    return {"acierto": acierto_total, "metodo": nombre, "filas": filas, "ayuda": spec["ayuda"]}


def revisar_pregunta(cuaderno: str, numero: int, respuesta) -> dict:
    """Revisa una respuesta de opción múltiple y la guarda.

    Args:
        cuaderno: identificador del cuaderno.
        numero: posición de la pregunta (1-based).
        respuesta: número de opción que eligió el alumno.

    Returns:
        dict: `{"acierto": bool, "explicacion": str, "titulo": str}`.
    """
    from . import banco  # import local: banco importa módulos del banco de preguntas

    pregunta = banco.entrada(numero, cuaderno)
    acierto, explicacion = pregunta["revisar"](respuesta)
    RESPUESTAS[pregunta["nombre"]] = bool(acierto)
    return {"acierto": bool(acierto), "explicacion": explicacion, "titulo": pregunta["titulo"]}


def registrar_caso(metodo: str, resultados: dict) -> dict:
    """Califica el caso de ingeniería del cuaderno activo.

    Args:
        metodo: método que eligió el alumno, tal como lo lista `caso()`.
        resultados: diccionario con las claves que pidió el enunciado.

    Returns:
        dict: `{"puntos", "maximo", "detalle"}`.
    """
    alumno = alumno_activo()
    rng = rng_de(alumno["email"], sal=5)
    veredicto = casos.verificar(ajustes.CUADERNO, metodo, resultados, rng)
    CASO.update({"metodo": metodo, "resultados": dict(resultados),
                 "puntos": veredicto["puntos"], "detalle": veredicto})
    return veredicto


def puntos_por_item(cuaderno: str) -> tuple[list[float], list[float]]:
    """Puntos obtenidos y peso máximo, ítem por ítem.

    Es lo que viaja al backend: un número por pregunta y uno por el caso, para
    que el servidor pueda guardar la calificación parcial del caso.

    Args:
        cuaderno: identificador del cuaderno.

    Returns:
        tuple[list[float], list[float]]: `(puntos, pesos)`, de la misma
        longitud. El último par es el caso, si ese cuaderno ya lo tiene.
    """
    from . import banco  # import local: banco importa módulos del banco de preguntas

    preguntas = banco.cargar_todas(cuaderno)
    puntos = [p["peso"] if RESPUESTAS.get(p["nombre"]) else 0.0 for p in preguntas]
    pesos = [p["peso"] for p in preguntas]
    if casos.existe(cuaderno):
        puntos.append(CASO["puntos"])
        pesos.append(PUNTOS_METODO + PUNTOS_RESULTADO)
    return puntos, pesos


def puntaje(cuaderno: str) -> tuple[float, float]:
    """Suma los puntos disponibles y el máximo posible.

    El máximo se calcula con lo que existe: mientras un cuaderno no tenga su
    caso implementado, su techo es solo el de las preguntas.

    Args:
        cuaderno: identificador del cuaderno.

    Returns:
        tuple[float, float]: `(puntos, maximo)`, sin normalizar.
    """
    puntos, pesos = puntos_por_item(cuaderno)
    return float(sum(puntos)), float(sum(pesos))


def calificacion(cuaderno: str) -> tuple[int, int]:
    """Puntaje normalizado a 100.

    Args:
        cuaderno: identificador del cuaderno.

    Returns:
        tuple[int, int]: `(puntos, 100)`, redondeados.
    """
    puntos, maximo = puntaje(cuaderno)
    if maximo <= 0:
        return 0, 100
    return int(round(100 * puntos / maximo)), 100
