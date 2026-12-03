"""Tablas en markdown, listas para pegar en el reporte.

El cuaderno muestra la tabla en pantalla y la misma cadena se copia al `.md`
que acompaña al LaTeX. Nada de inventar formatos: una función por tabla.
"""

from __future__ import annotations


def tabla(encabezados: list[str], filas: list[list]) -> str:
    """Tabla genérica en markdown.

    Args:
        encabezados: nombres de las columnas.
        filas: lista de listas con los valores (se convierten a texto).

    Returns:
        str: la tabla en markdown.
    """
    lineas = ["| " + " | ".join(encabezados) + " |",
              "|" + "|".join(["---"] * len(encabezados)) + "|"]
    for fila in filas:
        lineas.append("| " + " | ".join(str(v) for v in fila) + " |")
    return "\n".join(lineas)


def tabla_rigidez(resultado: dict) -> str:
    """Tabla de `nfev` por escenario y por integrador.

    Args:
        resultado: lo que devuelve `modelo.tabla_de_rigidez`.

    Returns:
        str: tabla markdown con escenarios en filas y métodos en columnas.
    """
    metodos = ["RK45", "BDF", "Radau", "LSODA"]
    encabezados = ["Escenario"] + metodos
    filas = []
    for escenario, costos in resultado.items():
        filas.append([escenario] + [costos[m] for m in metodos])
    return tabla(encabezados, filas)


def tabla_derivadas(errores: dict) -> str:
    """Error RMS de cada camino de derivación."""
    return tabla(["Camino", "Error RMS (rad/s)"],
                 [[nombre, f"{valor:.4f}"] for nombre, valor in errores.items()])


def tabla_integrales(integrales: dict) -> str:
    """Las cuatro reglas y su valor en la misma ventana."""
    return tabla(["Regla", "Integral en [0, 5] s"],
                 [[nombre, f"{valor:.5f}"] for nombre, valor in integrales.items()])


def tabla_interpolacion(errores: dict) -> str:
    """Error RMS de cada interpolador."""
    return tabla(["Interpolador", "Error RMS"],
                 [[nombre, f"{valor:.5f}"] for nombre, valor in errores.items()])


def tabla_ajuste(identificacion: dict) -> str:
    """Compara la regresión de primer orden con los polos de segundo orden."""
    primero = identificacion["primer_orden"]
    segundo = identificacion["segundo_orden"]
    filas = [
        ["Modelo de 1.er orden (regresión)",
         f"k = {primero['k']:.4g}, τ = {primero['tau']:.4g}",
         f"{primero['residuo_rms']:.5f}"],
        ["Polos de 2.º orden (modelo)",
         f"τ lento = {segundo['tau_lento']:.4g}, τ rápido = {segundo['tau_rapido']:.3g}",
         f"razón {segundo['razon']:.0f}"],
    ]
    return tabla(["Modelo", "Parámetros", "Residuo / razón"], filas)


def tabla_comparacion_montecarlo(metrica: dict) -> str:
    """Media, desviación e intervalo de confianza por camino."""
    import numpy as np

    filas = []
    for nombre, valores in metrica.items():
        valores = np.asarray(valores)
        media = valores.mean()
        desv = valores.std(ddof=1)
        ic = 1.96 * desv / np.sqrt(valores.size)
        filas.append([nombre, f"{media:.4f}", f"{desv:.4f}",
                      f"[{media - ic:.4f}, {media + ic:.4f}]"])
    return tabla(["Camino", "Media", "Desv. est.", "IC 95 %"], filas)
