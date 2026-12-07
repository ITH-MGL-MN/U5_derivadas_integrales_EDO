"""Lo que mide el magnetómetro: muestreo, derivadas y búsqueda del pico.

El dron vuela en línea recta y el magnetómetro entrega la magnitud del campo
cada 0.1 s. De esa serie discreta hay que sacar dos cosas: qué tan rápido
cambia el campo (derivada) y en qué instante ocurrió el pico (interpolación).

**Sobre el rizo de 60 Hz.** La línea es de corriente alterna, así que el campo
de los cables oscila 60 veces por segundo. Un magnetómetro que muestrea a
10 Hz no puede verlo: 60/10 = 6 ciclos enteros por muestra, de modo que todas
las muestras caen en la misma fase. El resultado es que el rizo se confunde con
una componente de corriente directa; a esto se le llama aliasing y es la razón
por la que los magnetómetros llevan filtro antialias. Aquí se modela evaluando
el campo en el instante en que la fase A está en su cresta.
"""

from __future__ import annotations

import numpy as np

from . import campo as campo_mod
from . import geometria, splines


def _magnitud_de_cresta(puntos, fases: int = 12,
                        corriente_pico: float = None) -> np.ndarray:
    """Mayor magnitud de campo a lo largo de un ciclo de 60 Hz, por punto.

    El magnetómetro no entrega la forma de onda completa: su filtro antialias
    deja pasar la cresta. Por eso cada muestra se modela como el máximo de
    $\\lVert\\mathbf{B}\\rVert$ sobre un ciclo completo.

    Args:
        puntos: posiciones, (3,) o (3, N), en metros.
        fases: cuántos instantes del ciclo se evalúan.
        corriente_pico: amperes de pico de las fases.

    Returns:
        np.ndarray: magnitud de cresta en µT, escalar o de forma (N,).
    """
    periodo = 1.0 / geometria.CABLES["frecuencia"]
    escalar = np.asarray(puntos).ndim == 1
    valores = [campo_mod.magnitud(campo_mod.campo_total(
        puntos, t=periodo * k / fases, corriente_pico=corriente_pico))
        for k in range(fases)]
    crestas = np.max(np.vstack(valores), axis=0)
    return float(crestas[0]) if escalar else crestas


def muestrear(muestreo: float = None, duracion: float = None, z: float = None,
              corriente_pico: float = None) -> dict:
    """Serie de mediciones del magnetómetro a lo largo del cruce.

    Args:
        muestreo: frecuencia de muestreo en Hz; por omisión, la del modelo
            (10 Hz).
        duracion: duración del vuelo en segundos; por omisión, 12 s.
        z: altura de vuelo en metros.
        corriente_pico: amperes de pico de las fases.

    Returns:
        dict: con `t` (s), `puntos` (3, N) en metros, `campo` (3, N) en µT y
        `magnitud` (N,) en µT.
    """
    fs = geometria.DRON["muestreo"] if muestreo is None else muestreo
    total = geometria.DRON["duracion"] if duracion is None else duracion
    t = np.arange(0.0, total + 0.5 / fs, 1.0 / fs)
    puntos = geometria.trayectoria(t, z)
    campo = campo_mod.campo_total(puntos, t=0.0, corriente_pico=corriente_pico)
    return {"t": t, "puntos": puntos, "campo": campo,
            "magnitud": _magnitud_de_cresta(puntos, corriente_pico=corriente_pico)}


def serie_fina(puntos: int = 2001, z: float = None,
               corriente_pico: float = None) -> dict:
    """Serie de referencia, muestreada con mucha más resolución espacial.

    Sirve para saber cuál era el verdadero pico y comparar contra él lo que
    devuelven las interpolaciones.

    Args:
        puntos: número de estaciones del barrido fino.
        z: altura del cruce en metros.
        corriente_pico: amperes de pico de las fases.

    Returns:
        dict: con `t`, `x` (m) y `magnitud` (µT) del barrido fino.
    """
    t = np.linspace(0.0, geometria.DRON["duracion"], puntos)
    posiciones = geometria.trayectoria(t, z)
    return {"t": t, "x": posiciones[0],
            "magnitud": _magnitud_de_cresta(posiciones,
                                            corriente_pico=corriente_pico)}



def derivada(t, y, metodo: str = "central"):
    """Derivada numérica de una serie muestreada con paso constante.

    Args:
        t: tiempos, (N,).
        y: valores, (N,).
        metodo: `"adelante"` (orden 1), `"central"` (orden 2) o `"richardson"`
            (orden 4, extrapolación de Richardson sobre la diferencia central).

    Returns:
        tuple: `(t_util, derivada)`, recortados a los puntos donde el método
        puede evaluarse.

    Raises:
        ValueError: si el método no existe o la serie es muy corta.
    """
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    h = np.diff(t)
    if not np.allclose(h, h[0], rtol=1e-9):
        raise ValueError("La serie debe tener paso constante")
    paso = h[0]
    metodo = metodo.lower()

    if metodo == "adelante":
        return t[:-1], (y[1:] - y[:-1]) / paso
    if metodo == "central":
        return t[1:-1], (y[2:] - y[:-2]) / (2.0 * paso)
    if metodo == "richardson":
        if y.size < 5:
            raise ValueError("Richardson necesita al menos cinco muestras")
        return (t[2:-2],
                (-y[4:] + 8.0 * y[3:-1] - 8.0 * y[1:-3] + y[:-4])
                / (12.0 * paso))
    raise ValueError(f"Método desconocido: {metodo}")


def pico_interpolado(t, y, metodo: str = "spline") -> tuple[float, float]:
    """Instante y valor del pico, refinando entre muestras.

    Args:
        t: tiempos, (N,).
        y: valores, (N,).
        metodo: `"lineal"` (sin refinar: el máximo de las muestras),
            `"lagrange"` (parábola por los tres puntos vecinos) o `"spline"`
            (spline cúbico natural de toda la serie).

    Returns:
        tuple: `(t_pico, y_pico)`.

    Raises:
        ValueError: si el método no existe.
    """
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    k = int(np.argmax(y))
    metodo = metodo.lower()

    if metodo == "lineal":
        return float(t[k]), float(y[k])
    if metodo == "lagrange":
        if k == 0 or k == y.size - 1:
            return float(t[k]), float(y[k])
        red = slice(k - 1, k + 2)
        coeficientes = np.polyfit(t[red] - t[k], y[red], 2)
        finos = np.linspace(-(t[k] - t[k - 1]), t[k + 1] - t[k], 401)
        valores = np.polyval(coeficientes, finos)
        j = int(np.argmax(valores))
        return float(t[k] + finos[j]), float(valores[j])
    if metodo == "spline":
        finos = np.linspace(t[k - 1], t[k + 1], 401)
        valores = splines.interpolar(t, y, finos)
        j = int(np.argmax(valores))
        return float(finos[j]), float(valores[j])
    raise ValueError(f"Método desconocido: {metodo}")


def pico_de_referencia(z: float = None, corriente_pico: float = None) -> float:
    """Pico verdadero del campo a lo largo del cruce, en µT.

    Args:
        z: altura del cruce en metros.
        corriente_pico: amperes de pico de las fases.

    Returns:
        float: la mayor magnitud del campo que se alcanza en el cruce.
    """
    return float(serie_fina(z=z, corriente_pico=corriente_pico)["magnitud"].max())
