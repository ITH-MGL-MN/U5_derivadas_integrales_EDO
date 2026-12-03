"""Identificación del sistema dinámico para el reporte.

Con la respuesta al escalón del motor se ajustan dos modelos (primer y segundo
orden) y se comparan sus residuos. Esto es la regresión de la que habla el
enunciado: un sistema de ecuaciones sobredeterminado resuelto por mínimos
cuadrados.
"""

from __future__ import annotations

import numpy as np


def _respuesta_primer_orden(t, k, tau) -> np.ndarray:
    """Modelo de primer orden: se acerca a `k` con constante `tau`."""
    return k * (1.0 - np.exp(-t / tau))


def ajustar_primer_orden(t, y) -> dict:
    """Ajusta el modelo de primer orden por mínimos cuadrados no lineales.

    Returns:
        dict: `{"k", "tau", "residuo_rms", "funcion"}`.
    """
    from scipy.optimize import curve_fit

    (k, tau), _ = curve_fit(_respuesta_primer_orden, t, y, p0=[y[-1], 0.1])
    residuo = float(np.sqrt(np.mean((y - _respuesta_primer_orden(t, k, tau)) ** 2)))
    return {"k": float(k), "tau": float(tau), "residuo_rms": residuo,
            "funcion": lambda tt: _respuesta_primer_orden(tt, k, tau)}


def polos_de_segundo_orden(motor: dict) -> dict:
    """Constantes de tiempo del motor de segundo orden, desde su matriz.

    El motor es de segundo orden (dos estados). Sus dos constantes de tiempo son
    los inversos de los autovalores de la matriz del sistema. Para el motor real
    salen dos valores separados por ~1000: el lento es el que ve la regresión, el
    rápido es el que provoca la rigidez.

    Args:
        motor: diccionario con las claves de `MOTOR`.

    Returns:
        dict: `{"tau_lento", "tau_rapido", "razon", "autovalores"}`.
    """
    import numpy as np

    a = np.array([[-motor["R"] / motor["L"], -motor["Ke"] / motor["L"]],
                  [motor["Kt"] / motor["J"], -motor["b"] / motor["J"]]])
    autovalores = np.sort(np.linalg.eigvals(a).real)
    tau_lento = float(-1.0 / autovalores[-1])      # el polo que manda
    tau_rapido = float(-1.0 / autovalores[0])      # el polo que se esconde
    return {"tau_lento": tau_lento, "tau_rapido": tau_rapido,
            "razon": tau_lento / tau_rapido, "autovalores": autovalores.tolist()}


def respuesta_al_escalon(t_final: float = 1.0, dt: float = 1e-3) -> dict:
    """Genera la respuesta al escalón del motor real para identificarlo.

    Returns:
        dict: `t` y `omega` (respuesta de velocidad), más la referencia exacta.
    """
    from scipy.integrate import solve_ivp
    from . import modelo

    t = np.arange(0.0, t_final, dt)
    sol = solve_ivp(modelo.motor, [0.0, t_final], [0.0, 0.0], args=(modelo.MOTOR,),
                    method="BDF", t_eval=t, rtol=1e-8, atol=1e-10)
    return {"t": t, "omega": sol.y[1]}


def identificar(t, omega, motor: dict = None) -> dict:
    """Identifica el sistema: regresión de primer orden y polos de segundo.

    La regresión ajusta un modelo de primer orden (mínimos cuadrados). El modelo
    de segundo orden no se ajusta a ciegas: se saca de la matriz del sistema, y
    la comparación con la regresión es lo que muestra que el polo rápido es
    invisible pero existe.

    Args:
        t: instantes.
        omega: respuesta de velocidad.
        motor: parámetros; si no se pasan, usa los de `modelo.MOTOR`.

    Returns:
        dict: `{"primer_orden", "segundo_orden"}`.
    """
    from . import modelo as m

    return {"primer_orden": ajustar_primer_orden(t, omega),
            "segundo_orden": polos_de_segundo_orden(motor or m.MOTOR)}
