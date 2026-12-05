"""Monte Carlo del seguidor con sensor de 8 bits ruidoso.

El controlador no ve la posición: ve el byte del sensor, y cada bit puede
leerse mal (ruido eléctrico). Aquí se corre el mismo lazo muchas veces con
ruido distinto y se comparan dos formas de tratar la lectura: usarla tal cual o
filtrarla con una media exponencial. Es la evidencia estadística del reporte
(cajas, intervalo de confianza y prueba pareada).
"""

from __future__ import annotations

import numpy as np

from . import modelo, sensores


def _correr(p_flip: float, alfa: float, semilla: int, t_final: float,
            Ts: float, ganancias: dict = None) -> float:
    """Corre un lazo cerrado con sensor ruidoso y devuelve su ISE.

    El robot arranca **sobre** la pista: aquí se compara el seguimiento, no el
    tramo de búsqueda (con ruido, un bit mal leído puede hacerle creer que ya
    encontró la línea).

    Args:
        p_flip: probabilidad de que un bit del sensor se lea al revés.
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
    dt = modelo.CONTROL["dt"]

    x, y, theta = (0.0, -robot["radio_pista"], 0.0)   # arranca ya en la pista
    lectura = sensores.leer(x, y, theta)
    e_sensor = lectura["e"] if lectura["e"] is not None else 0.0
    filtrada = e_sensor
    filtrada_anterior = e_sensor
    u = 0.0
    siguiente = 0.0
    buscando = True
    lado = 1.0
    pasos = int(round(t_final / dt))
    error_cuadratico = 0.0

    for k in range(pasos):
        t_actual = k * dt
        if t_actual >= siguiente - 1e-12:
            lectura = sensores.leer(x, y, theta, p_flip, rng)
            if lectura["e"] is None:
                if buscando:
                    u = 0.0          # todavía no encuentra la línea: derecho
                else:
                    u = lado * robot["omega_busqueda"]
                e_sensor = 0.0
            else:
                buscando = False
                e_sensor = lectura["e"]
                if e_sensor != 0.0:
                    lado = float(np.sign(e_sensor))
                filtrada_anterior = filtrada
                filtrada = alfa * e_sensor + (1.0 - alfa) * filtrada
                edot = (filtrada - filtrada_anterior) / Ts
                u = modelo.controlador(filtrada, edot, ganancias,
                                       modelo.curvatura_de_la_linea(x, y, robot))
            siguiente += Ts

        estado = np.array([x, y, theta])
        f = lambda est: np.array([robot["v0"] * np.cos(est[2]),   # noqa: E731
                                  robot["v0"] * np.sin(est[2]), u])
        k1 = f(estado)
        k2 = f(estado + 0.5 * dt * k1)
        k3 = f(estado + 0.5 * dt * k2)
        k4 = f(estado + dt * k3)
        x, y, theta = estado + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        if not buscando:
            # El ISE mide el seguimiento, no el tramo de búsqueda: si no, la
            # excursión inicial de 20 cm taparía el efecto del filtro.
            error_cuadratico += float(modelo.error_de_linea(x, y, robot)) ** 2 * dt

    return error_cuadratico


def comparar_filtros(n: int = 20, p_flip: float = 0.05, t_final: float = 4.0,
                     Ts: float = 0.02, ganancias: dict = None) -> dict:
    """Corre `n` veces cada configuración y las compara con una prueba pareada.

    Args:
        n: número de corridas (mismo ruido para las dos configuraciones, para
            que la comparación sea pareada).
        p_flip: probabilidad de que un bit del sensor se lea mal.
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
        sin_filtro.append(_correr(p_flip, 1.0, semilla, t_final, Ts, ganancias))
        filtrado.append(_correr(p_flip, 0.25, semilla, t_final, Ts, ganancias))

    estadistico, p_valor = ttest_rel(filtrado, sin_filtro)
    media_sin = float(np.mean(sin_filtro))
    media_con = float(np.mean(filtrado))
    return {"sin_filtro": sin_filtro, "filtrado": filtrado,
            "t": float(estadistico), "p": float(p_valor),
            "ganancia_pct": (media_sin - media_con) / media_sin * 100.0}
