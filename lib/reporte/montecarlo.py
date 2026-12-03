"""Monte Carlo del seguidor con sensor ruidoso.

El controlador no ve la posición: ve una medición con ruido. Aquí se corre el
mismo lazo muchas veces con ruidos distintos y se compara el error de dos
formas de tratar la medición: usarla tal cual o filtrarla con una media
exponencial. Es la evidencia estadística del reporte (cajas, intervalo de
confianza y prueba pareada).
"""

from __future__ import annotations

import numpy as np

from . import modelo


def _correr(ruido: float, alfa: float, semilla: int, t_final: float,
            Ts: float, ganancias: dict = None) -> float:
    """Corre un lazo cerrado con medición ruidosa y devuelve su ISE.

    Args:
        ruido: desviación estándar del ruido de medición, en metros.
        alfa: factor del filtro exponencial (`1.0` = sin filtrar, valores
            pequeños = más suavizado).
        semilla: semilla del generador de ruido.
        t_final: duración en segundos.
        Ts: periodo de muestreo del controlador.
        ganancias: si se omiten, las que salen del modelo.

    Returns:
        float: integral del error al cuadrado (ISE), calculada sobre el error
        **real** (no el medido).
    """
    rng = np.random.default_rng(semilla)
    robot = modelo.ROBOT
    ganancias = modelo.ganancias_del_modelo() if ganancias is None else ganancias
    curvatura = modelo.curvatura_de_la_linea(robot)
    dt = modelo.CONTROL["dt"]

    x, y, theta = robot["x0"], robot["y0"], robot["theta0"]
    medida_filtrada = float(modelo.error_de_linea(x, y, robot))
    u = 0.0
    siguiente = 0.0
    pasos = int(round(t_final / dt))
    error_cuadratico = 0.0

    for k in range(pasos):
        t_actual = k * dt
        if t_actual >= siguiente - 1e-12:
            real = float(modelo.error_de_linea(x, y, robot))
            medida = real + rng.normal(0.0, ruido)
            medida_filtrada = alfa * medida + (1.0 - alfa) * medida_filtrada
            delta = modelo.error_de_rumbo(theta, x, y)
            u = modelo.controlador(medida_filtrada, delta, ganancias, curvatura)
            siguiente += Ts

        estado = np.array([x, y, theta])
        f = lambda est: np.array([robot["v0"] * np.cos(est[2]),   # noqa: E731
                                  robot["v0"] * np.sin(est[2]), u])
        k1 = f(estado)
        k2 = f(estado + 0.5 * dt * k1)
        k3 = f(estado + 0.5 * dt * k2)
        k4 = f(estado + dt * k3)
        x, y, theta = estado + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        error_cuadratico += float(modelo.error_de_linea(x, y, robot)) ** 2 * dt

    return error_cuadratico


def comparar_filtros(n: int = 20, ruido: float = 0.02, t_final: float = 4.0,
                     Ts: float = 0.02, ganancias: dict = None) -> dict:
    """Corre `n` veces cada configuración y compara las dos con una prueba pareada.

    Args:
        n: número de corridas (mismo ruido para las dos configuraciones, para
            que la comparación sea pareada).
        ruido: desviación estándar del sensor, en metros.
        t_final: duración de cada corrida.
        Ts: periodo de muestreo del controlador.
        ganancias: si se omiten, las del modelo. Con ganancias más agresivas el
            ruido entra más al lazo y el filtro se nota más.

    Returns:
        dict: `{"sin_filtro": [...], "filtrado": [...], "t": stat, "p": p,
        "ganancia_pct": ...}` con los ISE de cada corrida y el resultado de la
        prueba t pareada.
    """
    from scipy.stats import ttest_rel

    sin_filtro, filtrado = [], []
    for semilla in range(n):
        sin_filtro.append(_correr(ruido, 1.0, semilla, t_final, Ts, ganancias))
        filtrado.append(_correr(ruido, 0.25, semilla, t_final, Ts, ganancias))

    estadistico, p_valor = ttest_rel(filtrado, sin_filtro)
    media_sin = float(np.mean(sin_filtro))
    media_con = float(np.mean(filtrado))
    return {"sin_filtro": sin_filtro, "filtrado": filtrado,
            "t": float(estadistico), "p": float(p_valor),
            "ganancia_pct": (media_sin - media_con) / media_sin * 100.0}
