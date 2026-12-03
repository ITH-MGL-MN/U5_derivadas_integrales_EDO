"""Simulación de los sensores del seguidor de línea.

Los sensores no entregan la señal limpia: el encoder da cuentas enteras en
instantes irregulares y el sensor de línea agrega ruido. Este archivo genera esas
mediciones de forma determinista (semilla fija) para que el reporte siempre
muestre los mismos números, y las guarda en `datos/seguidor_linea/mediciones.csv`.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from . import modelo

RAIZ = Path(__file__).resolve().parent.parent.parent
ARCHIVO_CSV = RAIZ / "datos" / "seguidor_linea" / "mediciones.csv"
SEMILLA = 2026


def generar(semilla: int = SEMILLA) -> dict:
    """Genera las mediciones y las guarda en CSV.

    Args:
        semilla: fija, para que todos los equipos vean los mismos datos.

    Returns:
        dict: `t` (instantes irregulares del encoder), `cuentas_izq`,
        `cuentas_der` (enteras, con ruido y cuantización), `e` (lectura ruidosa
        del sensor de línea) y `w_exacta` (la velocidad real, para medir error).
    """
    rng = np.random.default_rng(semilla)
    sim = modelo.simular_seguidor(t_final=8.0, dt=1e-3)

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
    t = sim["t"][mascara]
    cuentas_izq = np.round(angulo_izq[mascara] * ppr / (2 * np.pi)).astype(int)
    cuentas_der = np.round(angulo_der[mascara] * ppr / (2 * np.pi)).astype(int)
    # Ruido: algunos pulsos se cuentan de más o de menos.
    cuentas_izq = cuentas_izq + rng.integers(-1, 2, size=cuentas_izq.size)
    cuentas_der = cuentas_der + rng.integers(-1, 2, size=cuentas_der.size)

    # El sensor de línea lee el error lateral con ruido gaussiano.
    e = sim["e"][mascara] + rng.normal(0.0, 0.004, size=t.size)

    _escribir_csv(t, cuentas_izq, cuentas_der, e)
    return {"t": t, "cuentas_izq": cuentas_izq, "cuentas_der": cuentas_der,
            "e": e, "w_exacta": 0.5 * (sim["wL"][mascara] + sim["wR"][mascara])}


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
