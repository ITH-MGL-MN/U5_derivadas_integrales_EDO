"""Casos de ingeniería: un enunciado en Markdown y una rúbrica en Python.

Cada cuaderno tiene su carpeta con dos archivos del mismo nombre:

    privado/casos/<cuaderno>/caso01_<nombre>.md   el enunciado, con huecos {{dato}}
    privado/casos/<cuaderno>/caso01_<nombre>.py   TITULO, CLAVES, METODOS,
                                                  datos(rng) y referencia(...)

y un `__init__.py` con el nombre del caso en la constante `CASO`. Así el
enunciado se lee y se corrige como texto, y la rúbrica se programa como código,
sin que uno estorbe al otro.

Este archivo es el cargador: lee el `.md`, sustituye los huecos con los datos del
alumno y califica comparando contra la referencia **del método que el alumno
declaró**.
"""

from __future__ import annotations

import random
import re
from importlib import import_module
from pathlib import Path

# Puntos del caso: mitad por elegir bien el método, mitad por los números.
PUNTOS_METODO = 20.0
PUNTOS_RESULTADO = 20.0

_HUECO = re.compile(r"\{\{(\w+)\}\}")


def modulo(cuaderno: str):
    """Importa el `.py` del caso de un cuaderno.

    Args:
        cuaderno: identificador del cuaderno (`u5_03_edo_un_paso`).

    Returns:
        module: el módulo del caso.

    Raises:
        ModuleNotFoundError: si el cuaderno no tiene caso.
    """
    paquete = import_module(f"privado.casos.{cuaderno}")
    return import_module(f"privado.casos.{cuaderno}.{paquete.CASO}")


def existe(cuaderno: str) -> bool:
    """Dice si ese cuaderno ya tiene su caso implementado.

    Args:
        cuaderno: identificador del cuaderno.

    Returns:
        bool: `True` si hay caso.
    """
    try:
        modulo(cuaderno)
    except (ModuleNotFoundError, AttributeError):
        return False
    return True


def cargar(cuaderno: str) -> dict:
    """Carga el caso completo: título, enunciado, rúbrica y funciones.

    Args:
        cuaderno: identificador del cuaderno.

    Returns:
        dict: `{"titulo", "texto", "claves", "unidades", "metodos", "datos",
        "referencia"}`.

    Raises:
        ModuleNotFoundError: si el cuaderno no tiene caso.
    """
    caso = modulo(cuaderno)
    ruta = Path(caso.__file__).with_suffix(".md")
    return {
        "titulo": caso.TITULO,
        "texto": ruta.read_text(encoding="utf-8"),
        "claves": list(caso.CLAVES),
        "unidades": dict(getattr(caso, "UNIDADES", {})),
        "metodos": caso.METODOS,
        "datos": caso.datos,
        "referencia": caso.referencia,
    }


def texto(entrada: dict, valores: dict) -> str:
    """Sustituye los huecos `{{dato}}` del enunciado.

    Args:
        entrada: lo que devuelve `cargar()`.
        valores: datos del alumno, más `muestras` si el enunciado lo pide.

    Returns:
        str: el enunciado listo para mostrar.

    Raises:
        ValueError: si el `.md` pide un dato que `datos()` no devuelve.
    """
    resultado = entrada["texto"]
    for clave, valor in valores.items():
        resultado = resultado.replace("{{" + clave + "}}", f"{valor}")
    faltan = sorted(set(_HUECO.findall(resultado)))
    if faltan:
        raise ValueError(
            f"El caso {entrada['titulo']!r} pide {faltan} en su .md pero datos() "
            "no los devuelve."
        )
    return resultado


def datos(cuaderno: str, rng: random.Random) -> dict:
    """Parámetros del caso para este alumno.

    Args:
        cuaderno: identificador del cuaderno.
        rng: generador sembrado.

    Returns:
        dict: los datos del caso.

    Raises:
        ModuleNotFoundError: si el cuaderno no tiene caso.
    """
    return cargar(cuaderno)["datos"](rng)


def verificar(cuaderno: str, metodo: str, resultados: dict, rng: random.Random) -> dict:
    """Califica el caso: método elegido y números entregados.

    Args:
        cuaderno: identificador del cuaderno.
        metodo: método declarado por el alumno.
        resultados: diccionario con las claves del caso.
        rng: generador sembrado con la semilla del alumno.

    Returns:
        dict: `{"puntos", "maximo", "nota_metodo", "detalle"}`; `detalle` trae,
        por clave, el valor esperado, el obtenido, el error y si acierta. La
        tolerancia de cada método puede ser un número o un diccionario
        `{clave: tolerancia}`.

    Raises:
        ModuleNotFoundError: si el cuaderno no tiene caso.
        KeyError: si el método no está admitido.
    """
    entrada = cargar(cuaderno)
    if metodo not in entrada["metodos"]:
        raise KeyError(
            f"{metodo!r} no es un método admitido aquí. "
            f"Elige entre: {', '.join(entrada['metodos'])}."
        )

    regla = entrada["metodos"][metodo]
    esperado = entrada["referencia"](entrada["datos"](rng), metodo)
    # La tolerancia puede ser un número (igual para todas las claves) o un
    # diccionario por clave, para casos con números de naturaleza muy distinta
    # (una velocidad y una aceleración no se comparan con el mismo margen).
    tolerancias = regla["tol"]
    detalle, aciertos = {}, 0
    for clave in entrada["claves"]:
        valor_esperado = float(esperado[clave])
        if isinstance(tolerancias, dict):
            tolerancia = float(tolerancias.get(clave, tolerancias.get("_", 0.0)))
        else:
            tolerancia = float(tolerancias)
        try:
            valor_obtenido = float(resultados[clave])
        except (KeyError, TypeError, ValueError):
            detalle[clave] = {"esperado": valor_esperado, "obtenido": None,
                              "error": None, "acierto": False,
                              "nota": f"Falta la clave {clave!r} en tu diccionario."}
            continue
        error = abs(valor_obtenido - valor_esperado)
        acierto = error <= tolerancia * max(abs(valor_esperado), 1e-12)
        aciertos += int(acierto)
        detalle[clave] = {"esperado": valor_esperado, "obtenido": valor_obtenido,
                          "error": error, "acierto": acierto, "nota": ""}

    puntos = regla["puntos"]
    if entrada["claves"]:
        puntos += PUNTOS_RESULTADO * aciertos / len(entrada["claves"])
    return {
        "puntos": puntos,
        "maximo": PUNTOS_METODO + PUNTOS_RESULTADO,
        "nota_metodo": regla["nota"],
        "detalle": detalle,
    }
