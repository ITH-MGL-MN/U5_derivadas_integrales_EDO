"""Genera las figuras vectoriales (PDF) del reporte V2 de la línea de alta tensión.

Cada figura sale de las mismas funciones que usa el cuaderno, así que los
números del PDF y los del cuaderno no pueden separarse. El GIF de las líneas de
campo no puede ser vector: se guarda aparte.

Uso:

    python tools/figuras_torre.py
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt         # noqa: E402
import numpy as np                      # noqa: E402

matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "reporte_v2" / "img"
sys.path.insert(0, str(RAIZ / "lib"))

from torre import (campo, diseno, geometria, lineas, magnetometro,  # noqa: E402
                   splines)

AZUL, ROJO, VERDE, MORADO = "#1f4e79", "#c0392b", "#2e7d32", "#6a3d9a"
GRIS = "#555555"


def _guardar(figura, nombre: str) -> None:
    """Guarda la figura como PDF vectorial."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        figura.tight_layout()
    figura.savefig(DESTINO / nombre, bbox_inches="tight")
    plt.close(figura)
    print(f"  ✔ {nombre}")


def escena_en_tres_dimensiones() -> None:
    """La escena completa: torre, seis cables y el cruce del dron en 3D."""
    figura = plt.figure(figsize=(6.2, 5.2))
    eje = figura.add_subplot(projection="3d")

    # Torre simplificada a sus cuatro columnas y los anillos de la celosía: la
    # malla completa tapa los conductores y el cruce.
    base = geometria.TORRE["base"]
    esquinas = [(-base, -base), (base, -base), (base, base), (-base, base)]
    for x_esq, y_esq in esquinas:
        eje.plot([x_esq, x_esq], [y_esq, y_esq], [0.0, geometria.TORRE["altura"]],
                 color="#5f5f5f", lw=1.8, zorder=2)
    for z_anillo in (40.0, 48.0, 56.0, 60.0):
        anillo = esquinas + [esquinas[0]]
        eje.plot([p[0] for p in anillo], [p[1] for p in anillo],
                 [z_anillo] * len(anillo), color="#8a8a8a", lw=1.0, zorder=2)

    for c in range(6):
        eje.plot([geometria.CABLES["x"][c], geometria.CABLES["x"][c]],
                 [geometria.CABLES["y_inicio"], geometria.CABLES["y_fin"]],
                 [geometria.CABLES["z"][c], geometria.CABLES["z"][c]],
                 color=ROJO, lw=2.2, zorder=6)
        nombre = geometria.CABLES["nombres"][c].replace("'", "\u2032")
        eje.text(geometria.CABLES["x"][c] * 1.45,
                 geometria.CABLES["y_fin"] + 2.5,
                 geometria.CABLES["z"][c],
                 nombre, fontsize=7.5, color=ROJO, zorder=9)

    t = np.linspace(0.0, geometria.DRON["duracion"], 200)
    cruce = geometria.trayectoria(t)
    eje.plot(cruce[0], cruce[1], cruce[2], color=AZUL, lw=2.4, zorder=8,
             label="cruce del dron")
    eje.plot([cruce[0][-1]], [cruce[1][-1]], [cruce[2][-1]], "<", color=AZUL,
             ms=7, zorder=9)
    eje.plot([], [], color=ROJO, lw=2.2, label="seis conductores")
    eje.plot([], [], color="#5f5f5f", lw=1.8, label="torre")

    fino = magnetometro.serie_fina(puntos=2001)
    indice = int(np.argmax(fino["magnitud"]))
    punto = geometria.trayectoria(np.array([fino["t"][indice]]))
    estrella = (float(punto[0][0]), float(punto[1][0]), float(punto[2][0]))
    eje.plot([estrella[0]], [estrella[1]], [estrella[2]], "*", color=VERDE,
             ms=15, mec="black", mew=0.6, zorder=12, label="pico del campo")
    # En un eje 3D no se puede anotar con flecha en coordenadas de pantalla:
    # se dibuja el segmento y el texto en el espacio, lejos de los conductores.
    origen = (estrella[0] + 7.0, estrella[1] - 18.0, estrella[2] - 6.0)
    eje.plot([origen[0], estrella[0]], [origen[1], estrella[1]],
             [origen[2], estrella[2]], color=VERDE, lw=0.9, zorder=11)
    eje.text(*origen, f"pico: {fino['magnitud'].max():.1f} µT", fontsize=7.5,
             color=VERDE, zorder=12)
    eje.legend(fontsize=7, frameon=True, framealpha=0.85, loc="upper left")

    eje.set_xlabel("x (m)", fontsize=8)
    eje.set_ylabel("y (m)", fontsize=8)
    eje.set_zlabel("z (m)", fontsize=8)
    eje.tick_params(labelsize=7)
    eje.set_xlim(-16, 16)
    eje.set_ylim(-21, 25)
    eje.set_zlim(34, 62)
    eje.set_box_aspect((1.6, 1.9, 1.5))
    eje.view_init(elev=16, azim=-64)
    eje.set_title("Torre, seis conductores y cruce del dron", fontsize=10,
                  pad=-8)
    _guardar(figura, "escena3d.pdf")


def geometria_del_caso() -> None:
    """Vista de frente de la torre, los seis conductores y el vuelo del dron."""
    figura, eje = plt.subplots(figsize=(5.0, 5.6))
    inicios, fines = geometria.miembros_de_la_torre()
    for k in range(inicios.shape[1]):
        eje.plot([inicios[0, k], fines[0, k]], [inicios[2, k], fines[2, k]],
                 color="#bbbbbb", lw=0.6, zorder=1)
    for c in range(6):
        eje.plot(geometria.CABLES["x"][c], geometria.CABLES["z"][c], "o",
                 ms=6, color=ROJO, mec="black", mew=0.5, zorder=4)
        eje.annotate(geometria.CABLES["nombres"][c],
                     (geometria.CABLES["x"][c], geometria.CABLES["z"][c]),
                     textcoords="offset points", xytext=(6, -9), fontsize=7)

    alto_vuelo = geometria.DRON["z"]
    eje.plot([0.0, 0.0], [0.0, alto_vuelo], color=AZUL, lw=1.2, ls="--",
             zorder=3)
    eje.annotate("cruce del dron\n(40 m en 12 s, a 44 m)",
                 (0.0, 16.0), textcoords="offset points", xytext=(10, 0),
                 fontsize=7.5, color=AZUL)

    patrulla = diseno.distancia_segura()["biseccion"]["raiz"]
    eje.axvline(patrulla, color=VERDE, lw=1.2, ls="-.", zorder=2)
    eje.annotate(f"patrulla segura: {patrulla:.1f} m", (patrulla, 6.0),
                 textcoords="offset points", xytext=(4, 0), fontsize=7.5,
                 color=VERDE)

    eje.set_xlim(-22, 22)
    eje.set_ylim(0, 64)
    eje.set_aspect("equal")
    eje.set_xlabel("x (m)", fontsize=9)
    eje.set_ylabel("z (m)", fontsize=9)
    eje.tick_params(labelsize=8)
    eje.grid(alpha=0.25, lw=0.5)
    eje.set_title("Torre de 60 m y doble circuito trifásico", fontsize=10)
    _guardar(figura, "geometria.pdf")


def convergencia_de_la_cuadratura() -> None:
    """Error de las tres reglas contra el número de subintervalos."""
    P = np.array([-1.0, 0.0, 56.0])
    P1, P2 = geometria.cables_segmentos()
    P1, P2 = P1[:, 0], P2[:, 0]
    exacto = campo.campo_de_un_cable(P, P1, P2, 500.0, n=20000,
                                     regla="simpson")
    tamano = np.array([10, 20, 40, 80, 160, 320, 640])
    series = {}
    for regla in ("punto_medio", "trapecio", "simpson"):
        errores = []
        for n in tamano:
            B = campo.campo_de_un_cable(P, P1, P2, 500.0, n=int(n), regla=regla)
            errores.append(np.linalg.norm(B - exacto) / np.linalg.norm(exacto))
        series[regla] = np.array(errores)

    figura, eje = plt.subplots(figsize=(4.8, 3.6))
    estilos = {"punto_medio": (AZUL, "o", "-"), "trapecio": (VERDE, "s", "--"),
               "simpson": (ROJO, "^", "-")}
    for regla, valores in series.items():
        color, marca, linea = estilos[regla]
        eje.loglog(tamano, valores, marca + linea, color=color, ms=4, lw=1.3,
                   label=regla.replace("_", " "))
    # Pendientes de referencia: h y h^2.
    h = 1.0 / tamano
    eje.loglog(tamano, 3e-2 * h, ":", color=GRIS, lw=1.0, label=r"$\propto h$")
    eje.loglog(tamano, 3e-2 * h ** 2, ":", color=GRIS, lw=1.0,
               label=r"$\propto h^2$")
    eje.set_xlabel("número de subintervalos $n$", fontsize=9)
    eje.set_ylabel("error relativo", fontsize=9)
    eje.tick_params(labelsize=8)
    eje.grid(alpha=0.25, which="both", lw=0.5)
    eje.legend(fontsize=7, frameon=False)
    eje.set_title("Cuadratura de Biot–Savart", fontsize=10)
    _guardar(figura, "convergencia.pdf")


def lineas_de_campo() -> None:
    """Instantánea de las líneas de campo en el plano transversal."""
    figura, eje = plt.subplots(figsize=(5.0, 4.6))
    trazadas = lineas.trazar_lineas(lineas.siembras(), t=0.0)
    for linea in trazadas:
        eje.plot(linea[:, 0], linea[:, 1], color=AZUL, lw=0.9)
    corrientes = np.atleast_1d(geometria.corriente(0.0))
    for c in range(6):
        color = ROJO if corrientes[c] >= 0 else VERDE
        eje.plot(geometria.CABLES["x"][c], geometria.CABLES["z"][c], "o",
                 ms=6, color=color, mec="black", mew=0.5, zorder=5)
        eje.annotate(f"{geometria.CABLES['nombres'][c]}: {corrientes[c]:+.0f} A",
                     (geometria.CABLES["x"][c], geometria.CABLES["z"][c]),
                     textcoords="offset points", xytext=(7, -3), fontsize=6.5)
    eje.plot([], [], "o", color=ROJO, mec="black", mew=0.5,
             label="corriente positiva")
    eje.plot([], [], "o", color=VERDE, mec="black", mew=0.5,
             label="corriente negativa")
    eje.legend(fontsize=7, frameon=False, loc="lower right")
    x_min, x_max = lineas.VENTANA["x"]
    z_min, z_max = lineas.VENTANA["z"]
    eje.set_xlim(x_min, x_max)
    eje.set_ylim(z_min, z_max)
    eje.set_aspect("equal")
    eje.set_xlabel("x (m)", fontsize=9)
    eje.set_ylabel("z (m)", fontsize=9)
    eje.tick_params(labelsize=8)
    eje.grid(alpha=0.25, lw=0.5)
    eje.set_title("Líneas de campo, instante de cresta de la fase A",
                  fontsize=10)
    _guardar(figura, "lineas.pdf")


def muestreo_del_magnetometro() -> None:
    """Campo a lo largo del cruce: referencia fina contra las muestras."""
    fino = magnetometro.serie_fina()
    med = magnetometro.muestrear()
    t_pico, b_pico = magnetometro.pico_interpolado(med["t"], med["magnitud"],
                                                  "spline")

    figura, eje = plt.subplots(figsize=(5.6, 3.6))
    eje.plot(fino["t"], fino["magnitud"], "-", color=AZUL, lw=1.4,
             label="referencia (2001 estaciones)")
    eje.plot(med["t"], med["magnitud"], "o", color=ROJO, ms=3.2,
             label="muestras a 10 Hz")
    eje.plot([t_pico], [b_pico], "*", color=VERDE, ms=13, zorder=5,
             label="pico interpolado")
    eje.axhline(float(np.linalg.norm(geometria.TIERRA)), color=GRIS, ls=":",
                lw=1.0, label="campo terrestre solo")
    eje.annotate(f"pico: {b_pico:.2f} µT\nen t = {t_pico:.2f} s",
                 (t_pico, b_pico), textcoords="offset points", xytext=(-64, -22),
                 fontsize=7.5, color=VERDE,
                 arrowprops=dict(arrowstyle="->", color=VERDE, lw=0.8))
    eje.set_ylim(36.0, 57.5)
    eje.set_xlabel("t (s)", fontsize=9)
    eje.set_ylabel("$\\Vert \\mathbf{B} \\Vert$ (µT)", fontsize=9)
    eje.tick_params(labelsize=8)
    eje.grid(alpha=0.25, lw=0.5)
    eje.legend(fontsize=7, frameon=False, loc="lower center", ncol=2)
    eje.set_title("Lo que mide el magnetómetro durante el cruce", fontsize=10)
    _guardar(figura, "muestreo.pdf")


def derivada_del_campo() -> None:
    """Derivada de la magnitud: los tres esquemas y su error."""
    fino = magnetometro.serie_fina(puntos=4001)
    t_ref, d_ref = magnetometro.derivada(fino["t"], fino["magnitud"], "central")
    med = magnetometro.muestrear()
    t_num, d_num = magnetometro.derivada(med["t"], med["magnitud"], "central")

    figura, (izq, der) = plt.subplots(1, 2, figsize=(6.8, 3.0),
                                      gridspec_kw={"width_ratios": [1.6, 1]})
    izq.plot(t_ref, d_ref, "-", color=AZUL, lw=1.4, label="referencia")
    izq.plot(t_num, d_num, "o", color=ROJO, ms=3.0, label="central a 10 Hz")
    izq.axhline(0.0, color=GRIS, lw=0.6)
    izq.set_ylim(-21.0, 21.0)
    izq.set_xlabel("t (s)", fontsize=9)
    izq.set_ylabel("$\\mathrm{d}\\Vert\\mathbf{B}\\Vert/\\mathrm{d}t$"
                   " (µT/s)", fontsize=9)
    izq.tick_params(labelsize=8)
    izq.grid(alpha=0.25, lw=0.5)
    izq.legend(fontsize=7, frameon=False, loc="upper center", ncol=2)
    izq.set_title("magnitud y su derivada", fontsize=9.5)

    pasos = np.array([0.4, 0.2, 0.1, 0.05, 0.025])
    for metodo, color, marca in (("adelante", VERDE, "s"),
                                 ("central", AZUL, "o"),
                                 ("richardson", MORADO, "^")):
        errores = []
        for paso in pasos:
            t = np.arange(0.0, 9.0 + paso / 2, paso)
            y = np.sin(t)
            t_num2, d_num2 = magnetometro.derivada(t, y, metodo)
            errores.append(np.max(np.abs(d_num2 - np.cos(t_num2))))
        der.loglog(pasos, errores, marca + "-", color=color, ms=4, lw=1.2,
                   label=metodo)
    der.set_xscale("log")
    der.set_xticks(pasos[::-1])
    der.set_xticklabels([f"{p:.3g}" for p in pasos[::-1]], fontsize=7)
    der.minorticks_off()
    der.set_xlabel("paso $h$ (s)", fontsize=9)
    der.set_ylabel("error máximo", fontsize=9)
    der.tick_params(labelsize=7)
    der.grid(alpha=0.25, which="major", lw=0.5)
    der.legend(fontsize=7, frameon=False)
    der.set_title("orden de cada esquema", fontsize=9.5)
    _guardar(figura, "derivada.pdf")


def iteraciones_de_las_raices() -> None:
    """Convergencia de bisección, secante y Newton hacia la distancia segura."""
    resultado = diseno.distancia_segura()
    exacta = resultado["biseccion"]["raiz"]
    figura, eje = plt.subplots(figsize=(4.8, 3.4))
    for clave, color, marca in (("biseccion", AZUL, "o"),
                                ("secante", VERDE, "s"),
                                ("newton", ROJO, "^")):
        iteraciones = np.asarray(resultado[clave]["iteraciones"], dtype=float)
        if clave == "biseccion":
            # En bisección se grafica la cota del error (la mitad del ancho
            # del intervalo), que es la que baja de forma monótona; el error
            # del punto medio oscila.
            error = np.abs(resultado[clave]["historial"]) / 2.0 / exacta
        else:
            error = np.abs(iteraciones - exacta) / exacta
        error = np.maximum(error, 1e-14)
        eje.semilogy(np.arange(1, error.size + 1), error, marca + "-",
                     color=color, ms=4, lw=1.2,
                     label=f"{clave} ({len(iteraciones)} iteraciones)")
    eje.set_xlabel("iteración", fontsize=9)
    eje.set_ylabel("error relativo o cota", fontsize=9)
    eje.tick_params(labelsize=8)
    eje.grid(alpha=0.25, which="major", lw=0.5)
    eje.legend(fontsize=7, frameon=False, loc="lower left")
    eje.set_title(f"Distancia segura: {exacta:.2f} m", fontsize=10)
    _guardar(figura, "iteraciones.pdf")


def convergencia_del_spline() -> None:
    """Gauss–Seidel resolviendo el sistema tridiagonal del spline."""
    med = magnetometro.muestrear()
    a, b, c, d = splines.sistema(med["t"], med["magnitud"])
    _, historial = splines.gauss_seidel(a, b, c, d)
    figura, eje = plt.subplots(figsize=(4.4, 3.2))
    eje.semilogy(np.arange(1, historial.size + 1), np.maximum(historial, 1e-16),
                 "o-", color=AZUL, ms=3.5, lw=1.2)
    eje.set_xlabel("iteración", fontsize=9)
    eje.set_ylabel("cambio relativo", fontsize=9)
    eje.tick_params(labelsize=8)
    eje.grid(alpha=0.25, which="both", lw=0.5)
    eje.set_title("Gauss–Seidel en el sistema del spline", fontsize=10)
    _guardar(figura, "gauss_seidel.pdf")


def main() -> None:
    """Genera todas las figuras del reporte V2."""
    DESTINO.mkdir(parents=True, exist_ok=True)
    print("Figuras del reporte V2:")
    escena_en_tres_dimensiones()
    geometria_del_caso()
    convergencia_de_la_cuadratura()
    lineas_de_campo()
    muestreo_del_magnetometro()
    derivada_del_campo()
    iteraciones_de_las_raices()
    convergencia_del_spline()
    ruta = lineas.gif_lineas(DESTINO / "lineas.gif", cuadros=40)
    print(f"  ✔ {Path(ruta).name}")


if __name__ == "__main__":
    main()
