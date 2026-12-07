"""Spline cúbico natural resuelto como sistema lineal tridiagonal.

El spline cúbico natural no es una fórmula cerrada: sus segundas derivadas en
los nodos salen de un sistema lineal tridiagonal que se resuelve una sola vez.
Aquí se resuelve de dos maneras para poder compararlas:

- `thomas`: eliminación de Gauss adaptada a tres diagonales, en $O(n)$.
- `gauss_seidel`: método iterativo; como la matriz es dominante en diagonal,
  converge, y el historial de iteraciones sirve para discutir el criterio de
  paro.

Todas las series se manejan con nodos ordenados y crecientes.
"""

from __future__ import annotations

import numpy as np


def sistema(t, y):
    """Arma el sistema tridiagonal de las segundas derivadas.

    Con $M_i = S''(t_i)$ y $h_i = t_{i+1} - t_i$, las incógnitas interiores
    cumplen

    $$h_{i-1}M_{i-1} + 2(h_{i-1}+h_i)M_i + h_iM_{i+1}
      = 6\\left[\\frac{y_{i+1}-y_i}{h_i} - \\frac{y_i-y_{i-1}}{h_{i-1}}\\right],$$

    y en el spline natural $M_0 = M_n = 0$.

    Args:
        t: nodos, (n+1,) en segundos.
        y: valores en los nodos, (n+1,).

    Returns:
        tuple: `(a, b, c, d)`, las tres diagonales y el término independiente
        del sistema (n-1, n-1). Las diagonales `a` y `c` van alineadas con
        `b`, igual que en `spdiags` de MATLAB: `a[0]` y `c[-1]` no se usan.

    Raises:
        ValueError: si hay menos de tres nodos.
    """
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    if t.size < 3:
        raise ValueError("El spline necesita al menos tres nodos")
    h = np.diff(t)
    if np.any(h <= 0):
        raise ValueError("Los nodos deben ser estrictamente crecientes")

    n = t.size - 1
    a = np.zeros(n - 1)     # diagonal inferior
    b = np.zeros(n - 1)     # diagonal principal
    c = np.zeros(n - 1)     # diagonal superior
    d = np.zeros(n - 1)     # término independiente
    for i in range(1, n):
        a[i - 1] = h[i - 1]
        b[i - 1] = 2.0 * (h[i - 1] + h[i])
        if i < n - 1:
            c[i - 1] = h[i]
        pendiente_derecha = (y[i + 1] - y[i]) / h[i]
        pendiente_izquierda = (y[i] - y[i - 1]) / h[i - 1]
        d[i - 1] = 6.0 * (pendiente_derecha - pendiente_izquierda)
    return a, b, c, d


def thomas(a, b, c, d) -> np.ndarray:
    """Resuelve un sistema tridiagonal por eliminación de Thomas.

    Args:
        a: diagonal inferior, (m-1,); `a[0]` no se usa.
        b: diagonal principal, (m,).
        c: diagonal superior, (m-1,); `c[-1]` no se usa.
        d: término independiente, (m,).

    Returns:
        np.ndarray: solución del sistema, (m,).
    """
    b = np.asarray(b, dtype=float).copy()
    c = np.asarray(c, dtype=float).copy()
    d = np.asarray(d, dtype=float).copy()
    a = np.asarray(a, dtype=float)
    m = b.size
    for i in range(1, m):
        factor = a[i - 1] / b[i - 1]
        b[i] = b[i] - factor * c[i - 1]
        d[i] = d[i] - factor * d[i - 1]
    x = np.zeros(m)
    x[-1] = d[-1] / b[-1]
    for i in range(m - 2, -1, -1):
        x[i] = (d[i] - c[i] * x[i + 1]) / b[i]
    return x


def gauss_seidel(a, b, c, d, tolerancia: float = 1e-12,
                 maximo: int = 2000):
    """Resuelve el mismo sistema tridiagonal por Gauss–Seidel.

    Args:
        a, b, c, d: las diagonales y el término independiente, como en
            `thomas`.
        tolerancia: cambio máximo aceptado entre dos iteraciones.
        maximo: número máximo de iteraciones.

    Returns:
        tuple: `(solucion, historial)`, donde `historial` guarda el error
        relativo entre iteraciones sucesivas (para graficar la convergencia).

    Raises:
        RuntimeError: si no converge en `maximo` iteraciones.
    """
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    c = np.asarray(c, dtype=float)
    d = np.asarray(d, dtype=float)
    m = b.size
    x = np.zeros(m)
    historial = []
    for _ in range(maximo):
        anterior = x.copy()
        for i in range(m):
            suma = d[i]
            if i > 0:
                suma -= a[i - 1] * x[i - 1]
            if i < m - 1:
                suma -= c[i] * x[i + 1]
            x[i] = suma / b[i]
        cambio = np.max(np.abs(x - anterior)) / max(np.max(np.abs(x)), 1e-30)
        historial.append(cambio)
        if cambio < tolerancia:
            return x, np.array(historial)
    raise RuntimeError(f"Gauss-Seidel no convergió en {maximo} iteraciones")


def interpolar(t, y, xq):
    """Evalúa el spline cúbico natural de la serie `(t, y)` en `xq`.

    Args:
        t: nodos, (n+1,).
        y: valores en los nodos, (n+1,).
        xq: puntos de consulta, escalar o arreglo; se recortan al rango de `t`.

    Returns:
        np.ndarray: valores interpolados, con la forma de `xq`.
    """
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    a, b, c, d = sistema(t, y)
    interior = thomas(a, b, c, d)
    M = np.concatenate([[0.0], interior, [0.0]])

    xq = np.atleast_1d(np.asarray(xq, dtype=float))
    xq = np.clip(xq, t[0], t[-1])
    indice = np.clip(np.searchsorted(t, xq, side="right") - 1, 0, t.size - 2)
    h = t[indice + 1] - t[indice]
    izquierda = t[indice + 1] - xq
    derecha = xq - t[indice]
    return (M[indice] * izquierda ** 3 / (6.0 * h)
            + M[indice + 1] * derecha ** 3 / (6.0 * h)
            + (y[indice] - M[indice] * h ** 2 / 6.0) * izquierda / h
            + (y[indice + 1] - M[indice + 1] * h ** 2 / 6.0) * derecha / h)
