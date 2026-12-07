"""Campo magnético de los cables de la línea de alta tensión.

Dos modelos, y la diferencia entre ellos es justamente el tema del reporte:

1. **Cuadratura de Biot–Savart** para un conductor recto y finito: el campo se
   escribe como una integral en la posición a lo largo del cable y se evalúa
   con las reglas de punto medio, trapecio y Simpson.
2. **Fórmula del conductor infinito** $B = \\mu_0 I / (2\\pi r)$, que es la que
   usan los manuales y que sirve como referencia exacta para medir el error de
   la cuadratura.

Todos los campos se devuelven en microteslas (µT).
"""

from __future__ import annotations

import numpy as np

from . import geometria

MU0 = 4e-7 * np.pi          # H/m, permeabilidad del vacío


def _integrando(P, P1, P2, t) -> np.ndarray:
    """Integrando de Biot–Savart a lo largo de un conductor recto.

    El campo vale $\\mathbf{B} = \\frac{\\mu_0 I}{4\\pi}\\int_0^1 \\mathbf{f}(t)\\,dt$
    con $\\mathbf{f}(t) = \\frac{(\\mathrm{d}\\boldsymbol{\\ell}/\\mathrm{d}t)
    \\times \\mathbf{R}}{\\lVert\\mathbf{R}\\rVert^3}$, donde $\\mathbf{R}$ va del
    punto del cable al punto de evaluación.

    Args:
        P: punto de evaluación, (3,) en metros.
        P1: extremo inicial del conductor, (3,) en metros.
        P2: extremo final del conductor, (3,) en metros.
        t: parámetro(s) en [0, 1] donde se evalúa el integrando.

    Returns:
        np.ndarray: integrando de forma (3, M) para M valores de `t`.
    """
    P = np.asarray(P, dtype=float).reshape(3, 1)
    P1 = np.asarray(P1, dtype=float).reshape(3, 1)
    P2 = np.asarray(P2, dtype=float).reshape(3, 1)
    t = np.atleast_1d(np.asarray(t, dtype=float))[None, :]

    eje = P2 - P1                       # (3, 1)
    R = P - (P1 + eje * t)              # (3, M)
    r = np.maximum(np.linalg.norm(R, axis=0), 1e-6)
    dL = np.broadcast_to(eje, R.shape)  # (3, M)
    return np.cross(dL.T, R.T).T / r ** 3


def campo_de_un_cable(P, P1, P2, corriente: float, n: int = 100,
                      regla: str = "trapecio") -> np.ndarray:
    """Campo de un conductor recto y finito, por cuadratura numérica.

    Args:
        P: punto de evaluación, (3,) en metros.
        P1: extremo inicial del conductor, (3,) en metros.
        P2: extremo final del conductor, (3,) en metros.
        corriente: corriente del conductor en amperes; el signo da el sentido.
        n: número de subintervalos. Simpson exige un número par.
        regla: `"punto_medio"`, `"trapecio"` o `"simpson"`.

    Returns:
        np.ndarray: campo en µT, de forma (3,).

    Raises:
        ValueError: si la regla no existe o si Simpson recibe `n` impar.
    """
    if n < 1:
        raise ValueError("n debe ser al menos 1")
    regla = regla.lower()

    if regla == "punto_medio":
        t = (np.arange(n) + 0.5) / n
        integral = _integrando(P, P1, P2, t).sum(axis=1) / n
    elif regla == "trapecio":
        t = np.linspace(0.0, 1.0, n + 1)
        valores = _integrando(P, P1, P2, t)
        integral = 0.5 * (valores[:, 0] + valores[:, -1])
        integral = integral + valores[:, 1:-1].sum(axis=1)
        integral = integral / n
    elif regla == "simpson":
        if n % 2 != 0:
            raise ValueError("Simpson necesita un número par de subintervalos")
        t = np.linspace(0.0, 1.0, n + 1)
        valores = _integrando(P, P1, P2, t)
        impares = valores[:, 1:-1:2].sum(axis=1)
        pares = valores[:, 2:-2:2].sum(axis=1)
        integral = (valores[:, 0] + 4.0 * impares + 2.0 * pares
                    + valores[:, -1]) / (3.0 * n)
    else:
        raise ValueError(f"Regla desconocida: {regla}")

    return MU0 * corriente / (4.0 * np.pi) * integral * 1e6


def campo_de_un_cable_infinito(x, z, x_cable: float, z_cable: float,
                               corriente: float):
    """Campo de un conductor infinito en la dirección $y$, en el plano $xz$.

    Es la solución cerrada $\\mathbf{B} = \\frac{\\mu_0 I}{2\\pi r}\\hat{\\varphi}$.
    Ignora la altura del punto en $y$: solo importa la distancia transversal.

    Args:
        x, z: coordenadas del punto (o arreglos de puntos) en metros.
        x_cable: posición del conductor en $x$, en metros.
        z_cable: posición del conductor en $z$, en metros.
        corriente: corriente del conductor en amperes.

    Returns:
        tuple: `(bx, bz)` en µT, con la misma forma que `x` y `z`.
    """
    dx = np.asarray(x, dtype=float) - x_cable
    dz = np.asarray(z, dtype=float) - z_cable
    r2 = np.maximum(dx ** 2 + dz ** 2, 1e-12)
    k = MU0 * corriente / (2.0 * np.pi) * 1e6
    return k * dz / r2, -k * dx / r2


def campo_de_la_linea(P, t: float = 0.0, corriente_pico: float = None,
                      cables: np.ndarray = None) -> np.ndarray:
    """Campo de los seis cables de la línea (modelo de conductor infinito).

    Args:
        P: punto o puntos de evaluación, (3,) o (3, N), en metros.
        t: instante en segundos; fija las corrientes instantáneas de cada fase.
        corriente_pico: amperes de pico de las fases; por omisión, el nominal.
        cables: índices de los cables que se suman; por omisión, los seis.

    Returns:
        np.ndarray: campo en µT, con la misma forma que `P`.
    """
    puntos = np.asarray(P, dtype=float)
    un_punto = puntos.ndim == 1
    if un_punto:
        puntos = puntos.reshape(3, 1)

    indice = np.arange(6) if cables is None else np.atleast_1d(cables)
    corrientes = np.atleast_1d(geometria.corriente(t, corriente_pico))[indice]

    bx = np.zeros(puntos.shape[1])
    bz = np.zeros(puntos.shape[1])
    for c, i_c in zip(indice, corrientes):
        bx_c, bz_c = campo_de_un_cable_infinito(
            puntos[0], puntos[2], geometria.CABLES["x"][c],
            geometria.CABLES["z"][c], i_c)
        bx = bx + bx_c
        bz = bz + bz_c

    campo = np.vstack([bx, np.zeros_like(bx), bz])
    return campo[:, 0] if un_punto else campo


def campo_total(P, t: float = 0.0, corriente_pico: float = None) -> np.ndarray:
    """Campo que mide el magnetómetro: el terrestre más el de los cables.

    Args:
        P: punto o puntos de evaluación, (3,) o (3, N), en metros.
        t: instante en segundos.
        corriente_pico: amperes de pico de las fases.

    Returns:
        np.ndarray: campo total en µT, con la misma forma que `P`.
    """
    puntos = np.asarray(P, dtype=float)
    campo = campo_de_la_linea(puntos, t, corriente_pico)
    if puntos.ndim == 1:
        return campo + geometria.TIERRA
    return campo + geometria.TIERRA[:, None]


def magnitud(campo) -> np.ndarray:
    """Magnitud de un campo (o de un arreglo de campos) en µT.

    Args:
        campo: arreglo de forma (3,) o (3, N) en µT.

    Returns:
        np.ndarray: norma en µT, escalar o de forma (N,).
    """
    return np.linalg.norm(np.asarray(campo, dtype=float), axis=0)
