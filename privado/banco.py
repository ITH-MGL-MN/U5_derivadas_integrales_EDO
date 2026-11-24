"""Las preguntas del cuaderno: enunciado, opciones, respuesta y peso.

Cada pregunta son dos archivos con el mismo nombre dentro de
`privado/preguntas/<cuaderno>/`: el `.md` con el enunciado y el `.py` con
`TITULO`, `CORRECTA`, `PESO`, `revisar()` y, si tiene datos propios del alumno,
`variables()`.

Este archivo solo los carga y sustituye los huecos `{{variable}}`. No sabe de
ninguna pregunta concreta.
"""

from __future__ import annotations

import re
from importlib import import_module
from pathlib import Path

_HUECO = re.compile(r"\{\{(\w+)\}\}")
_OPCION = re.compile(r"^\s*-\s*\[( |x|X)\]\s*(.+?)\s*$", re.MULTILINE)


def _modulo(cuaderno: str, nombre: str):
    """Importa el `.py` de una pregunta.

    Args:
        cuaderno: identificador del cuaderno (`u5_01_derivacion`).
        nombre: nombre del archivo, sin extensión.

    Returns:
        module: el módulo de la pregunta.

    Raises:
        ModuleNotFoundError: si el cuaderno o la pregunta no existen.
    """
    return import_module(f"privado.preguntas.{cuaderno}.{nombre}")


def nombres(cuaderno: str) -> list[str]:
    """Lista las preguntas del cuaderno, en el orden en que se contestan.

    Args:
        cuaderno: identificador del cuaderno.

    Returns:
        list[str]: nombres de archivo, sin extensión.

    Raises:
        ModuleNotFoundError: si el cuaderno no tiene carpeta de preguntas.
    """
    paquete = import_module(f"privado.preguntas.{cuaderno}")
    return list(getattr(paquete, "PREGUNTAS", []))


def cargar(cuaderno: str, nombre: str) -> dict:
    """Carga una pregunta completa: texto, respuesta, peso y funciones.

    Args:
        cuaderno: identificador del cuaderno.
        nombre: nombre del archivo, sin extensión.

    Returns:
        dict: con las claves `nombre`, `titulo`, `texto`, `opciones`,
        `correcta`, `peso`, `revisar` y `variables`.
    """
    modulo = _modulo(cuaderno, nombre)
    ruta_md = Path(modulo.__file__).with_suffix(".md")
    texto = ruta_md.read_text(encoding="utf-8")
    return {
        "nombre": nombre,
        "titulo": getattr(modulo, "TITULO", nombre),
        "texto": texto,
        "opciones": opciones(texto),
        "correcta": int(modulo.CORRECTA),
        "peso": float(getattr(modulo, "PESO", 20.0)),
        "revisar": modulo.revisar,
        "variables": getattr(modulo, "variables", lambda semilla: {}),
    }


def opciones(texto: str) -> list[str]:
    """Extrae las opciones marcadas con `- [ ]` / `- [x]` del enunciado.

    Args:
        texto: el markdown de la pregunta.

    Returns:
        list[str]: los textos de las opciones, en orden, sin las casillas.
    """
    return [coincidencia.group(2).strip() for coincidencia in _OPCION.finditer(texto)]


def con_variables(entrada: dict, semilla: int) -> str:
    """Sustituye los huecos `{{variable}}` de una pregunta.

    Args:
        entrada: lo que devuelve `cargar()`.
        semilla: semilla del alumno.

    Returns:
        str: el enunciado listo para mostrar.

    Raises:
        ValueError: si el `.md` tiene un hueco que el `.py` no define.
    """
    valores = entrada["variables"](semilla)
    texto = entrada["texto"]
    for clave, valor in valores.items():
        texto = texto.replace("{{" + clave + "}}", str(valor))
    faltan = sorted(set(_HUECO.findall(texto)))
    if faltan:
        raise ValueError(
            f"La pregunta {entrada['nombre']!r} pide {faltan} en su .md pero "
            "su variables() no las define."
        )
    return texto


def entrada(numero: int, cuaderno: str) -> dict:
    """Devuelve la n-ésima pregunta de un cuaderno (numeración 1-based).

    Args:
        numero: posición en la lista `PREGUNTAS` del cuaderno.
        cuaderno: identificador del cuaderno.

    Returns:
        dict: lo que devuelve `cargar()`.

    Raises:
        IndexError: si la pregunta no existe.
    """
    lista = nombres(cuaderno)
    if not 1 <= numero <= len(lista):
        raise IndexError(
            f"El cuaderno {cuaderno} tiene {len(lista)} preguntas; pediste la {numero}."
        )
    return cargar(cuaderno, lista[numero - 1])


def cargar_todas(cuaderno: str) -> list[dict]:
    """Carga todas las preguntas de un cuaderno.

    Args:
        cuaderno: identificador del cuaderno.

    Returns:
        list[dict]: una entrada de `cargar()` por pregunta.
    """
    return [cargar(cuaderno, nombre) for nombre in nombres(cuaderno)]
