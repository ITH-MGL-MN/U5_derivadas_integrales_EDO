"""Genera las figuras vectoriales (PDF) del reporte en LaTeX.

Las figuras del cuaderno son de Plotly (interactivas); el PDF necesita archivos
estáticos. Este script produce las mismas figuras con matplotlib, en formato PDF
vectorial, más el GIF de la trayectoria (que por ser animación no puede ser
vector), en `reporte/img/`.

Uso:

    python tools/figuras_reporte.py
"""

from __future__ import annotations

import shutil
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt         # noqa: E402
import numpy as np                      # noqa: E402

# Figuras vectoriales con fuentes TrueType incrustadas (no Type 3, que da
# problemas al imprimir y al copiar texto del PDF).
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["svg.fonttype"] = "none"

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "reporte" / "img"
sys.path.insert(0, str(RAIZ / "lib"))

from reporte import (ajuste, animacion, derivacion, interpolacion,  # noqa: E402
                     mediciones, modelo, montecarlo)

AZUL, ROJO, VERDE, MORADO = "#1f77b4", "#d62728", "#2ca02c", "#9467bd"

# Rótulos cortos de los escenarios de rigidez: la clave completa de
# `modelo.tabla_de_rigidez()` no cabe en el eje, pero se corta a mano y no con
# un límite de caracteres, que partía palabras a media sílaba.
ETIQUETAS_RIGIDEZ = {
    "A": "A · inductancia grande",
    "B": "B · motor real",
    "C": "C · motor con control",
}


def _guardar(figura, nombre: str) -> None:
    """Guarda la figura como PDF vectorial, con el estilo del reporte."""
    with warnings.catch_warnings():
        # Las figuras con rejilla manual (componentes) no admiten tight_layout:
        # ya traen sus propios espacios y es mejor no tocarlos.
        warnings.simplefilter("ignore", UserWarning)
        figura.tight_layout()
    figura.savefig(DESTINO / nombre, bbox_inches="tight")
    plt.close(figura)
    print(f"  ✔ {nombre}")


def actuador() -> None:
    """Lo que cuesta suponer que las ruedas obedecen al instante."""
    tau = modelo.MOTOR["J"] / modelo.MOTOR["b"]
    arranque = (0.0, -modelo.ROBOT["radio_pista"], 0.0)
    ideal = modelo.simular_seguidor(8.0, estado_inicial=arranque)
    real = modelo.simular_seguidor(8.0, estado_inicial=arranque, tau_rueda=tau)
    figura, ejes = plt.subplots(2, 1, figsize=(6.3, 4.4), sharex=True,
                                gridspec_kw={"height_ratios": [1.5, 1]})

    # Arriba, un segundo ampliado: la escalera del actuador ideal contra la
    # respuesta suave de un motor con su constante de tiempo.
    ventana = (ideal["t"] >= 2.0) & (ideal["t"] <= 3.0)
    ejes[0].plot(ideal["t"][ventana], ideal["wL"][ventana], color="#999999",
                 lw=0.9, ls="--", drawstyle="steps-post",
                 label="ideal: rueda izquierda")
    ejes[0].plot(real["t"][ventana], real["wL"][ventana], color=ROJO, lw=1.8,
                 label="real: rueda izquierda")
    ejes[0].plot(real["t"][ventana], real["wR"][ventana], color=AZUL, lw=1.8,
                 label="real: rueda derecha")
    ejes[0].set_ylabel("ω de la rueda (rad/s)")
    ejes[0].set_ylim(-0.5, 21.0)
    ejes[0].legend(frameon=False, ncol=3, fontsize=7.5,
                   loc="lower left", bbox_to_anchor=(0.0, 1.0))
    ejes[0].grid(alpha=0.25)

    # Abajo, todo el tramo: el error lateral que resulta de cada caso.
    ejes[1].plot(ideal["t"], np.abs(ideal["e"]) * 100, color=ROJO, lw=1.0,
                 ls="--", label="ideal")
    ejes[1].plot(real["t"], np.abs(real["e"]) * 100, color=AZUL, lw=1.5,
                 label="con retardo del motor")
    ejes[1].set_xlabel("t (s)")
    ejes[1].set_ylabel("|error| (cm)")
    ejes[1].legend(frameon=False, fontsize=7.5, loc="upper left")
    ejes[1].grid(alpha=0.25)
    _guardar(figura, "actuador.pdf")


def sensores() -> None:
    """Señal medida con ruido contra el error real."""
    med = mediciones.generar()
    sim = modelo.simular_seguidor(30.0)
    figura, eje = plt.subplots(figsize=(8, 3.4))
    eje.plot(sim["t"], sim["e_sensor"], color=ROJO, lw=1.2, label="lo que ve el robot (byte)")
    eje.plot(sim["t"], sim["e"], color=AZUL, lw=2.0, label="error real")
    eje.set_xlabel("t (s)")
    eje.set_ylabel("error lateral (m)")
    eje.legend(frameon=False)
    eje.grid(alpha=0.25)
    _guardar(figura, "sensores.pdf")


def derivadas() -> None:
    """Velocidad estimada sin filtro y con dos filtros."""
    med = mediciones.generar()
    comp = derivacion.comparar_derivadas(med["t"], med["cuentas_izq"], med["w_exacta"])
    figura, ejes = plt.subplots(2, 1, figsize=(8, 5.2),
                                gridspec_kw={"height_ratios": [2, 1]})
    ejes[0].plot(comp["t"], comp["sin_filtro"], color=ROJO, lw=1.0, label="sin filtro")
    ejes[0].plot(comp["t"], comp["media_movil"], color=AZUL, lw=2.0, label="media móvil")
    ejes[0].plot(comp["t"], comp["savitzky_golay"], color=VERDE, lw=1.6, label="Savitzky-Golay")
    ejes[0].set_ylabel("ω (rad/s)")
    ejes[0].set_xlabel("t (s)")
    ejes[0].legend(frameon=False, ncol=3)
    ejes[0].grid(alpha=0.25)
    nombres = ["sin\nfiltro", "media\nmóvil", "Savitzky\nGolay"]
    valores = [comp["errores"][n] for n in comp["errores"]]
    ejes[1].bar(range(3), valores, color=[ROJO, AZUL, VERDE])
    ejes[1].set_xticks(range(3), nombres, fontsize=7)
    ejes[1].set_ylabel("error RMS")
    ejes[1].grid(alpha=0.25, axis="y")
    _guardar(figura, "derivada.pdf")


def interpolacion_figura() -> None:
    """Muestras irregulares y las interpolaciones."""
    med = mediciones.generar()
    sim = modelo.simular_seguidor(30.0)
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
    _guardar(figura, "interpolacion.pdf")


def rigidez() -> None:
    """Evaluaciones por escenario e integrador."""
    costos = modelo.tabla_de_rigidez()
    escenarios = list(costos)
    metodos = ["RK45", "BDF", "Radau", "LSODA"]
    ancho = 0.2
    figura, eje = plt.subplots(figsize=(6.3, 3.2))
    posiciones = np.arange(len(escenarios))
    for k, metodo in enumerate(metodos):
        valores = [costos[e][metodo] for e in escenarios]
        eje.bar(posiciones + k * ancho, valores, ancho, label=metodo,
                color=[ROJO, AZUL, VERDE, MORADO][k])
    eje.set_yscale("log")
    eje.set_xticks(posiciones + 1.5 * ancho)
    eje.set_xticklabels([ETIQUETAS_RIGIDEZ[e.split(" · ")[0]] for e in escenarios],
                        fontsize=8)
    eje.set_ylabel("evaluaciones de la pendiente (nfev)")
    # Aire arriba para que la barra más alta no toque el borde del eje.
    eje.set_ylim(top=eje.get_ylim()[1] * 4)
    eje.legend(frameon=False, ncol=4, loc="lower left",
               bbox_to_anchor=(0.0, 1.0), fontsize=8, handlelength=1.4,
               columnspacing=1.4)
    eje.grid(alpha=0.25, axis="y")
    _guardar(figura, "rigidez.pdf")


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
    _guardar(figura, "ajuste.pdf")


def trayectoria() -> None:
    """La pista, la trayectoria y el robot dibujado a escala."""
    sim = modelo.simular_seguidor(30.0)
    figura, eje = plt.subplots(figsize=(6.3, 3.4))
    pista_x, pista_y = modelo.pista()
    eje.plot(pista_x, pista_y, color="#bbbbbb", lw=2.2, label="pista")

    en_linea = sim["linea"]
    t = sim["t"]
    eje.plot(sim["x"][~en_linea], sim["y"][~en_linea], color="#7f7f7f",
             lw=1.4, ls=(0, (4, 2)), label="búsqueda (sin línea)")
    eje.plot(sim["x"][en_linea], sim["y"][en_linea], color=ROJO, lw=1.8,
             label="trayectoria")
    eje.plot(sim["x"][0], sim["y"][0], "o", color=AZUL, ms=7,
             label="inicio, 20 cm afuera")

    for rueda in modelo.ruedas_del_robot(sim["x"][-1], sim["y"][-1],
                                         sim["theta"][-1]):
        eje.add_patch(plt.Polygon(rueda, closed=True, facecolor=ROJO,
                                  edgecolor="#7b241c", lw=0.7, zorder=4))
    eje.add_patch(plt.Polygon(modelo.chasis_del_robot(sim["x"][-1], sim["y"][-1],
                                                      sim["theta"][-1]),
                              closed=True, facecolor="#e8eef7",
                              edgecolor="#1f4e79", lw=0.9, zorder=3))
    eje.add_patch(plt.Polygon(modelo.tira_del_robot(sim["x"][-1], sim["y"][-1],
                                                    sim["theta"][-1]),
                              closed=True, facecolor="#2b2b2b", edgecolor="black",
                              lw=0.6, zorder=5))

    eje.set_aspect("equal")
    eje.set_xlim(-0.85, 0.85)
    eje.set_ylim(-0.62, 0.62)
    eje.set_xlabel("x (m)")
    eje.set_ylabel("y (m)")
    eje.legend(frameon=False, fontsize=7.5, ncol=2, loc="upper center",
               bbox_to_anchor=(0.5, -0.16))
    eje.grid(alpha=0.2)
    _guardar(figura, "trayectoria.pdf")


def cajas() -> None:
    """Cajas del Monte Carlo con y sin filtro."""
    resultado = montecarlo.comparar_filtros(n=20, p_flip=0.05)
    figura, eje = plt.subplots(figsize=(6.5, 4))
    eje.boxplot([resultado["sin_filtro"], resultado["filtrado"]],
                tick_labels=["sin filtro", "con filtro"])
    eje.set_ylabel("ISE")
    eje.grid(alpha=0.25, axis="y")
    _guardar(figura, "montecarlo.pdf")


def animacion_gif() -> None:
    """Copia el GIF de la trayectoria para el anexo."""
    origen = RAIZ / "datos" / "seguidor_linea" / "trayectoria.gif"
    sim = modelo.simular_seguidor(30.0)
    animacion.guardar_gif(sim, origen, cada=40)
    shutil.copy(origen, DESTINO / "trayectoria.gif")
    print("  ✔ trayectoria.gif")


def main() -> int:
    """Genera las gráficas de datos del reporte.

    Los dos esquemas de componentes (robot y sensor) se dibujan en TikZ, en
    `reporte/figuras/`, porque así salen con la tipografía del documento.
    """
    DESTINO.mkdir(parents=True, exist_ok=True)
    print("Generando figuras del reporte:")
    sensores()
    derivadas()
    interpolacion_figura()
    rigidez()
    actuador()
    identificacion()
    trayectoria()
    cajas()
    animacion_gif()
    print(f"Listo en {DESTINO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
