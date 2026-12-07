"""Armar el reporte en markdown desde el cuaderno (versión del caso de la torre).

El cuaderno no debe llenarse de `print`: la salida tiene que verse como el
reporte, con encabezados, tablas y ecuaciones de verdad. Estas cinco funciones
hacen eso y nada más.

Es una copia deliberada del ayudante que usa el reporte de la versión 1
(`lib/reporte/informe.py`). Se duplica para que este caso se pueda leer solo,
sin arrastrar el paquete del robot: si algo de la versión 1 cambia, este archivo
no se rompe.

- `mostrar(texto)` — pinta markdown que ya viene armado.
- `seccion(titulo)` — un encabezado de sección.
- `datos(diccionario)` — tabla de dos columnas (concepto y valor).
- `tabla(encabezados, filas)` — tabla de varias columnas.
- `ecuacion(latex)` — una ecuación centrada.
- `nota(texto)` — una nota al margen, como cita.

Todas devuelven el texto que pintaron, para poder revisarlo o guardarlo.
"""

from __future__ import annotations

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


def tabla(encabezados: list, filas: list) -> str:
    """Pinta una tabla de varias columnas.

    Args:
        encabezados: nombres de las columnas.
        filas: lista de listas con los valores.

    Returns:
        str: el markdown de la tabla.
    """
    lineas = ["| " + " | ".join(encabezados) + " |",
              "|" + "|".join(["---"] * len(encabezados)) + "|"]
    for fila in filas:
        lineas.append("| " + " | ".join(str(valor) for valor in fila) + " |")
    return mostrar("\n".join(lineas))


def datos(diccionario: dict,
          encabezados: tuple = ("Concepto", "Valor")) -> str:
    """Pinta una tabla de dos columnas a partir de un diccionario.

    Args:
        diccionario: pares concepto → valor, en el orden en que se quieren ver.
        encabezados: los títulos de las dos columnas.

    Returns:
        str: el markdown de la tabla.
    """
    return tabla(list(encabezados),
                 [[clave, valor] for clave, valor in diccionario.items()])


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
