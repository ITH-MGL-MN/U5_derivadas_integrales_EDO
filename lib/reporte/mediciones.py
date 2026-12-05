"""Simulación de las mediciones del seguidor de línea.

Las mediciones no son la señal limpia: el encoder da cuentas enteras en
instantes irregulares y el sensor de línea entrega el byte de 8 bits (con
posibles flips). Este archivo las genera de forma determinista (semilla fija)
para que el reporte siempre muestre los mismos números, y las guarda en
`datos/seguidor_linea/mediciones.csv`.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from . import modelo, sensores

RAIZ = Path(__file__).resolve().parent.parent.parent
ARCHIVO_CSV = RAIZ / "datos" / "seguidor_linea" / "mediciones.csv"
SEMILLA = 2026
_CACHE = {}


def generar(semilla: int = SEMILLA) -> dict:
    """Genera las mediciones y las guarda en CSV.

    Args:
        semilla: fija, para que todos los equipos vean los mismos datos.

    Returns:
        dict: `t` (instantes irregulares del encoder), `cuentas_izq`,
        `cuentas_der` (enteras, con ruido y cuantización), `e` (error leído del
        byte del sensor, cuantizado) y `w_exacta` (la velocidad real, para medir
        error de la derivada). Todo empieza cuando el robot ya va sobre la pista.
    """
    if semilla in _CACHE:
        return {clave: valor.copy() for clave, valor in _CACHE[semilla].items()}
    rng = np.random.default_rng(semilla)
    sim = modelo.simular_seguidor(t_final=30.0)

    # El encoder entrega una muestra cuando acumula un incremento de ángulo; el
    # bus no es periódico, así que los instantes quedan irregulares.
    angulo_izq = np.cumsum(sim["wL"] * 1e-3)
    angulo_der = np.cumsum(sim["wR"] * 1e-3)
    n = sim["t"].size
    mascara = np.zeros(n, dtype=bool)
    mascara[0] = True
    umbral = 0.25                       # una muestra cada ~0.25 rad de giro
    acumulador = 0.0
    for k in range(1, n):
        acumulador += abs(angulo_izq[k] - angulo_izq[k - 1])
        if acumulador >= umbral:
            mascara[k] = True
            acumulador = 0.0

    ppr = 24.0                          # pulsos por vuelta del encoder
    # Solo tiene sentido registrar mientras el robot va sobre la pista: el
    # tramo de búsqueda no tiene lectura de línea que valga.
    indices = np.flatnonzero(mascara & sim["linea"])
    t = sim["t"][indices]
    cuentas_izq = np.round(angulo_izq[indices] * ppr / (2 * np.pi)).astype(int)
    cuentas_der = np.round(angulo_der[indices] * ppr / (2 * np.pi)).astype(int)
    # Ruido del encoder: algunos pulsos se cuentan de más o de menos.
    cuentas_izq = cuentas_izq + rng.integers(-1, 2, size=cuentas_izq.size)
    cuentas_der = cuentas_der + rng.integers(-1, 2, size=cuentas_der.size)

    # El sensor de línea entrega el error leído del byte, con posibles flips.
    # Si un flip apaga todos los bits, el robot se queda con la última lectura.
    e = np.empty(indices.size, dtype=float)
    anterior = 0.0
    for posicion, k in enumerate(indices):
        lectura = sensores.leer(sim["x"][k], sim["y"][k], sim["theta"][k], 0.05, rng)["e"]
        anterior = lectura if lectura is not None else anterior
        e[posicion] = anterior

    _escribir_csv(t, cuentas_izq, cuentas_der, e)
    resultado = {"t": t, "cuentas_izq": cuentas_izq, "cuentas_der": cuentas_der,
                 "e": e,
                 "w_exacta": 0.5 * (sim["wL"][indices] + sim["wR"][indices])}
    _CACHE[semilla] = resultado
    return {clave: valor.copy() for clave, valor in resultado.items()}


def _escribir_csv(t, cuentas_izq, cuentas_der, e) -> None:
    """Guarda las mediciones en el CSV del repositorio."""
    ARCHIVO_CSV.parent.mkdir(parents=True, exist_ok=True)
    with ARCHIVO_CSV.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["t", "cuentas_izq", "cuentas_der", "e_linea"])
        for fila in zip(t, cuentas_izq, cuentas_der, e):
            escritor.writerow([f"{fila[0]:.6f}", int(fila[1]), int(fila[2]), f"{fila[3]:.6f}"])


def cargar() -> dict:
    """Lee el CSV de mediciones (lo genera si no existe).

    Returns:
        dict: las mismas claves que `generar`.
    """
    if not ARCHIVO_CSV.exists():
        return generar()
    t, ci, cd, e = [], [], [], []
    with ARCHIVO_CSV.open(encoding="utf-8") as archivo:
        for fila in csv.DictReader(archivo):
            t.append(float(fila["t"]))
            ci.append(int(fila["cuentas_izq"]))
            cd.append(int(fila["cuentas_der"]))
            e.append(float(fila["e_linea"]))
    return {"t": np.array(t), "cuentas_izq": np.array(ci),
            "cuentas_der": np.array(cd), "e": np.array(e)}
