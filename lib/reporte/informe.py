"""Armar el reporte en markdown desde el cuaderno.

El cuaderno no debe llenarse de `print`: la salida tiene que verse como el
reporte, con encabezados, tablas y ecuaciones de verdad. Estas cinco funciones
hacen eso y nada más. Se apoyan en `pantalla.mostrar`, así que en Colab o en VS
Code se pinta markdown, y en una consola o en las pruebas se imprime el texto
tal cual.

- `mostrar(texto)` — pinta markdown que ya viene armado.
- `seccion(titulo)` — un encabezado de sección.
- `datos(diccionario)` — tabla de dos columnas (concepto y valor).
- `tabla(encabezados, filas)` — tabla de varias columnas.
- `ecuacion(latex)` — una ecuación centrada.
- `nota(texto)` — una nota al margen, como cita.

Todas devuelven el texto que pintaron, para poder revisarlo o guardarlo.
"""

from __future__ import annotations

from . import tablas

__all__ = ["mostrar", "seccion", "datos", "tabla", "ecuacion", "nota"]


def mostrar(texto: str) -> str:
    """Pinta un texto en markdown (admite LaTeX con `$...$` y `$$...$$`).

    Args:
        texto: el markdown ya armado.

    Returns:
        str: el mismo texto, por si se quiere guardar o revisar.
    """
    try:
        import pantalla

        pantalla.mostrar(texto)
    except ImportError:      # fuera del cuaderno: se imprime tal cual
        print(texto)
    return texto


def seccion(titulo: str, nivel: int = 4) -> str:
    """Pinta un encabezado de sección.

    Args:
        titulo: el texto del encabezado, sin almohadillas.
        nivel: cuántas almohadillas poner (4 por omisión, que es un `####`).

    Returns:
        str: el markdown del encabezado.
    """
    return mostrar("#" * nivel + " " + titulo)


def datos(diccionario: dict, encabezados: tuple[str, str] = ("Concepto", "Valor")) -> str:
    """Pinta una tabla de dos columnas a partir de un diccionario.

    Args:
        diccionario: pares concepto → valor, en el orden en que se quieren ver.
        encabezados: los títulos de las dos columnas.

    Returns:
        str: el markdown de la tabla.
    """
    return tabla(encabezados, [[clave, valor] for clave, valor in diccionario.items()])


def tabla(encabezados: list[str], filas: list[list]) -> str:
    """Pinta una tabla de varias columnas.

    Args:
        encabezados: nombres de las columnas.
        filas: lista de listas con los valores.

    Returns:
        str: el markdown de la tabla.
    """
    return mostrar(tablas.tabla(encabezados, filas))


def ecuacion(latex: str) -> str:
    """Pinta una ecuación centrada, en modo display.

    Args:
        latex: la expresión sin los signos de pesos.

    Returns:
        str: el markdown de la ecuación.
    """
    return mostrar("$$" + latex + "$$")


def nota(texto: str) -> str:
    """Pinta una nota al margen, como cita.

    Args:
        texto: el contenido de la nota.

    Returns:
        str: el markdown de la nota.
    """
    return mostrar("> " + texto)
