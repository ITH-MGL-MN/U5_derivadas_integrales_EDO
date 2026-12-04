"""Genera las figuras PNG del reporte en LaTeX.

Las figuras del cuaderno son de Plotly (interactivas); el PDF necesita PNG. Este
script produce las mismas figuras con matplotlib, más el GIF de la trayectoria y
los dos esquemas de componentes, en `reporte/img/`.

Uso:

    python tools/figuras_reporte.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt         # noqa: E402
import numpy as np                      # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "reporte" / "img"
sys.path.insert(0, str(RAIZ / "lib"))

from reporte import (ajuste, animacion, derivacion, interpolacion,  # noqa: E402
                     mediciones, modelo, montecarlo)

AZUL, ROJO, VERDE, MORADO = "#1f77b4", "#d62728", "#2ca02c", "#9467bd"


def _guardar(figura, nombre: str) -> None:
    """Guarda la figura con el estilo del reporte."""
    figura.tight_layout()
    figura.savefig(DESTINO / nombre, dpi=170, bbox_inches="tight")
    plt.close(figura)
    print(f"  ✔ {nombre}")


def flujo() -> None:
    """Diagrama de flujo de las etapas del proyecto."""
    etapas = ["Sensor\n(encoder + línea)", "Suavizado\ny derivada",
              "Interpolación\nasíncrona", "EDO\ndel motor", "Control\nZOH"]
    unidades = ["Unidad 5", "Unidad 5", "Unidad 4", "Unidad 5", "Modelo"]
    figura, eje = plt.subplots(figsize=(9.5, 2.6))
    for k, (texto, unidad) in enumerate(zip(etapas, unidades)):
        x = k * 2.0
        eje.add_patch(plt.Rectangle((x - 0.8, 0.3), 1.6, 0.7, fill=True,
                                    facecolor="#e8f0f8", edgecolor=AZUL, lw=1.6))
        eje.text(x, 0.65, texto, ha="center", va="center", fontsize=9)
        eje.text(x, 0.12, unidad, ha="center", va="center", fontsize=7.5, color="#555555")
        if k < len(etapas) - 1:
            eje.annotate("", xy=(x + 1.15, 0.65), xytext=(x + 0.85, 0.65),
                         arrowprops=dict(arrowstyle="->", color="#777777", lw=1.4))
    eje.set_xlim(-1.0, 9.0)
    eje.set_ylim(0.0, 1.05)
    eje.axis("off")
    _guardar(figura, "flujo.png")


def sensores() -> None:
    """Señal medida con ruido contra el error real."""
    med = mediciones.generar()
    sim = modelo.simular_seguidor(8.0)
    figura, eje = plt.subplots(figsize=(8, 3.4))
    eje.plot(sim["t"], sim["e_sensor"], color=ROJO, lw=1.2, label="lo que ve el robot (byte)")
    eje.plot(sim["t"], sim["e"], color=AZUL, lw=2.0, label="error real")
    eje.set_xlabel("t (s)")
    eje.set_ylabel("error lateral (m)")
    eje.legend(frameon=False)
    eje.grid(alpha=0.25)
    _guardar(figura, "sensores.png")


def derivadas() -> None:
    """Velocidad estimada sin filtro y con dos filtros."""
    med = mediciones.generar()
    comp = derivacion.comparar_derivadas(med["t"], med["cuentas_izq"], med["w_exacta"])
    figura, ejes = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True,
                                gridspec_kw={"height_ratios": [2, 1]})
    ejes[0].plot(comp["t"], comp["sin_filtro"], color=ROJO, lw=1.0, label="sin filtro")
    ejes[0].plot(comp["t"], comp["media_movil"], color=AZUL, lw=2.0, label="media móvil")
    ejes[0].plot(comp["t"], comp["savitzky_golay"], color=VERDE, lw=1.6, label="Savitzky-Golay")
    ejes[0].set_ylabel("ω (rad/s)")
    ejes[0].legend(frameon=False, ncol=3)
    ejes[0].grid(alpha=0.25)
    nombres = list(comp["errores"])
    valores = [comp["errores"][n] for n in nombres]
    ejes[1].bar(nombres, valores, color=[ROJO, AZUL, VERDE])
    ejes[1].set_ylabel("error RMS")
    ejes[1].grid(alpha=0.25, axis="y")
    _guardar(figura, "derivada.png")


def interpolacion_figura() -> None:
    """Muestras irregulares y las interpolaciones."""
    med = mediciones.generar()
    sim = modelo.simular_seguidor(8.0)
    t_consulta = np.linspace(med["t"][0], med["t"][-1], 400)
    figura, eje = plt.subplots(figsize=(8, 3.6))
    eje.plot(med["t"], med["e"], "o", ms=3, color="black", label="muestras")
    eje.plot(t_consulta, np.interp(t_consulta, med["t"], med["e"]), color=AZUL, label="lineal")
    eje.plot(t_consulta, interpolacion.spline(med["t"], med["e"], t_consulta),
             color=VERDE, lw=2, alpha=0.8, label="spline cúbico")
    eje.set_xlabel("t (s)")
    eje.set_ylabel("error lateral (m)")
    eje.legend(frameon=False, ncol=3)
    eje.grid(alpha=0.25)
    _guardar(figura, "interpolacion.png")


def rigidez() -> None:
    """Evaluaciones por escenario e integrador."""
    costos = modelo.tabla_de_rigidez()
    escenarios = list(costos)
    metodos = ["RK45", "BDF", "Radau", "LSODA"]
    ancho = 0.2
    figura, eje = plt.subplots(figsize=(9, 3.8))
    posiciones = np.arange(len(escenarios))
    for k, metodo in enumerate(metodos):
        valores = [costos[e][metodo] for e in escenarios]
        eje.bar(posiciones + k * ancho, valores, ancho, label=metodo,
                color=[ROJO, AZUL, VERDE, MORADO][k])
    eje.set_yscale("log")
    eje.set_xticks(posiciones + 1.5 * ancho)
    eje.set_xticklabels([e.split(" · ")[0] + "\n" + e.split(" · ")[1][:34] for e in escenarios],
                        fontsize=7.5)
    eje.set_ylabel("evaluaciones de la pendiente (nfev)")
    eje.legend(frameon=False, ncol=4)
    eje.grid(alpha=0.25, axis="y")
    _guardar(figura, "rigidez.png")


def identificacion() -> None:
    """Respuesta al escalón, modelo ajustado y residuo."""
    respuesta = ajuste.respuesta_al_escalon()
    ident = ajuste.identificar(respuesta["t"], respuesta["omega"])
    modelo1 = ident["primer_orden"]
    figura, ejes = plt.subplots(2, 1, figsize=(8, 5.0), sharex=True,
                                gridspec_kw={"height_ratios": [2, 1]})
    ejes[0].plot(respuesta["t"], respuesta["omega"], color="black", lw=2, label="medida")
    ejes[0].plot(respuesta["t"], modelo1["funcion"](respuesta["t"]), color=AZUL,
                 ls="--", lw=2, label="modelo de 1.er orden")
    ejes[0].set_ylabel("ω (rad/s)")
    ejes[0].legend(frameon=False)
    ejes[0].grid(alpha=0.25)
    ejes[1].plot(respuesta["t"], respuesta["omega"] - modelo1["funcion"](respuesta["t"]),
                 color=ROJO, lw=1)
    ejes[1].set_xlabel("t (s)")
    ejes[1].set_ylabel("residuo")
    ejes[1].grid(alpha=0.25)
    _guardar(figura, "ajuste.png")


def componentes_img() -> None:
    """Esquema del robot: planta, perfil y leyenda de componentes."""
    from reporte import componentes
    _guardar(componentes.mapa_del_robot(), "componentes.png")


def sensor_detalle_img() -> None:
    """Esquema del sensor: principio físico y tira de 8 con su byte."""
    from reporte import componentes
    _guardar(componentes.detalle_del_sensor(), "sensor_detalle.png")


def trayectoria() -> None:
    """La línea y la trayectoria del robot."""
    sim = modelo.simular_seguidor(8.0)
    figura, eje = plt.subplots(figsize=(5.2, 5.2))
    angulo = np.linspace(0, 2 * np.pi, 400)
    eje.plot(np.cos(angulo), np.sin(angulo), color="#bbbbbb", lw=2, label="línea")
    eje.plot(sim["x"], sim["y"], color=ROJO, lw=2, label="trayectoria")
    eje.plot(sim["x"][0], sim["y"][0], "o", color=AZUL, ms=8, label="inicio")
    eje.plot(sim["x"][-1], sim["y"][-1], "s", color=VERDE, ms=8, label="final")
    eje.set_aspect("equal")
    eje.set_xlabel("x (m)")
    eje.set_ylabel("y (m)")
    eje.legend(frameon=False, loc="lower left")
    eje.grid(alpha=0.25)
    _guardar(figura, "trayectoria.png")


def cajas() -> None:
    """Cajas del Monte Carlo con y sin filtro."""
    rapido = {"Kp": 80.0, "Kd": 16.0, "Ld": 0.4}
    resultado = montecarlo.comparar_filtros(n=20, p_flip=0.05, ganancias=rapido)
    figura, eje = plt.subplots(figsize=(6.5, 4))
    eje.boxplot([resultado["sin_filtro"], resultado["filtrado"]],
                tick_labels=["sin filtro", "con filtro"])
    eje.set_ylabel("ISE")
    eje.grid(alpha=0.25, axis="y")
    _guardar(figura, "montecarlo.png")


def animacion_gif() -> None:
    """Copia el GIF de la trayectoria para el anexo."""
    origen = RAIZ / "datos" / "seguidor_linea" / "trayectoria.gif"
    sim = modelo.simular_seguidor(8.0)
    animacion.guardar_gif(sim, origen, cada=40)
    shutil.copy(origen, DESTINO / "trayectoria.gif")
    print("  ✔ trayectoria.gif")


def main() -> int:
    """Genera todas las figuras del reporte."""
    DESTINO.mkdir(parents=True, exist_ok=True)
    print("Generando figuras del reporte:")
    flujo()
    componentes_img()
    sensor_detalle_img()
    sensores()
    derivadas()
    interpolacion_figura()
    rigidez()
    identificacion()
    trayectoria()
    cajas()
    animacion_gif()
    print(f"Listo en {DESTINO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
