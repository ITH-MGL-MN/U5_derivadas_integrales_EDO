"""Esquemas del robot y de su sensor: qué es cada pieza y qué cota le toca.

Las figuras del reporte son dibujos propios: no se copia ninguna fotografía de
fabricante, así que se pueden publicar sin pedir permiso. Lo que sí se cita son
las hojas de datos de los componentes comerciales equivalentes (ver
`referencias.bib`).

Uso:
    from reporte import componentes

    componentes.mapa_del_robot().savefig("mapa.png", dpi=170)
    componentes.detalle_del_sensor().savefig("sensor.png", dpi=170)
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

from . import modelo, sensores

AZUL = "#1f4e79"
GRIS = "#4d4d4d"
ROJO = "#c0392b"
AMARILLO = "#ffcc33"
IR = "#e67e22"

_LEYENDA = (
    (1, "Chasis: la placa base; su ancho fija la separación entre las ruedas."),
    (2, "Motorreductor de CD de 6 V: gira la rueda; el reductor aporta el par."),
    (3, "Encoder en cuadratura: cuenta las vueltas del eje. Eso es la medición."),
    (4, "Rueda motriz (radio $r$): convierte el giro en avance, $v = \\omega r$."),
    (5, "Tira de 8 fototransistores: mira la línea. De ahí sale el error."),
    (6, "Placa controladora: microcontrolador y puente H; corre el lazo."),
    (7, "Batería: alimenta los motores y la electrónica ($V = 6\\,$V)."),
    (8, "Rueda loca: tercer punto de apoyo; no tracciona ni mide."),
    (9, "Línea negra: el trazado de 1 m de radio que hay que seguir."),
)


def _numero(eje, x: float, y: float, etiqueta: int) -> None:
    """Marca un componente con un número dentro de un círculo rojo."""
    eje.scatter([x], [y], s=115, color=ROJO, zorder=8, edgecolor="white",
                linewidth=1.0)
    eje.text(x, y, str(etiqueta), ha="center", va="center", fontsize=8,
             color="white", zorder=9, fontweight="bold")


def _cota(eje, inicio, fin, texto: str, color: str = GRIS, tam: float = 7.5,
          desfase=(0.0, 0.0), fondo: str = "white") -> None:
    """Cota de doble flecha con su texto en el punto medio."""
    eje.annotate("", xy=fin, xytext=inicio,
                 arrowprops=dict(arrowstyle="<->", color=color, lw=1.1,
                                 shrinkA=0, shrinkB=0), zorder=7)
    xm = (inicio[0] + fin[0]) / 2.0 + desfase[0]
    ym = (inicio[1] + fin[1]) / 2.0 + desfase[1]
    eje.text(xm, ym, texto, ha="center", va="center", fontsize=tam, color=color,
             zorder=8, bbox=dict(boxstyle="round,pad=0.2", fc=fondo, ec="none"))


def _planta(eje) -> None:
    """Vista superior: componentes y la media distancia entre ruedas."""
    p = modelo.ROBOT
    d = p["d"] * 1e3
    sep = p["sep_sensor"] * 1e3
    frente = p["sensor_front"] * 1e3
    ancho = p["ancho_linea"] * 1e3
    n = p["n_sensores"]
    error = -sep  # el robot va un paso de sensor por dentro de la línea

    eje.set_facecolor("#fbfbfb")
    eje.add_patch(Rectangle((error - ancho / 2, -40), ancho, 86,
                            facecolor="#1a1a1a", zorder=1))

    eje.add_patch(FancyBboxPatch((-60, -40), 120, 60,
                                 boxstyle="round,pad=0,rounding_size=6",
                                 facecolor="#e8eef7", edgecolor=AZUL, lw=1.6,
                                 zorder=2))
    for signo in (-1, 1):
        eje.add_patch(Rectangle((min(signo * 60, signo * 71), -4), 11, 8,
                                facecolor="#9aa7b8", edgecolor=GRIS, lw=0.8,
                                zorder=3))
        eje.add_patch(FancyBboxPatch((min(signo * 71, signo * 79), -26), 8, 52,
                                    boxstyle="round,pad=0,rounding_size=2",
                                    facecolor="#333333", edgecolor="black",
                                    lw=1.0, zorder=4))
        eje.add_patch(Rectangle((min(signo * 30, signo * 60), -13), 30, 26,
                                facecolor="#c7d5e8", edgecolor=AZUL, lw=1.1,
                                zorder=3))
        eje.add_patch(Rectangle((min(signo * 18, signo * 30), -7), 12, 14,
                                facecolor="#8fa8c4", edgecolor=AZUL, lw=1.1,
                                zorder=3))

    eje.add_patch(Rectangle((-16, -16), 32, 14, facecolor="#2e7d32",
                            edgecolor="#1b4d1f", lw=1.0, zorder=3))
    eje.add_patch(Rectangle((-56, -36), 22, 18, facecolor="#555555",
                            edgecolor="black", lw=1.0, zorder=3))
    eje.add_patch(Circle((2, -34), 6, facecolor="#bdbdbd", edgecolor=GRIS,
                         lw=1.0, zorder=4))

    eje.add_patch(Rectangle((-18, frente - 3), 36, 6, facecolor="#2b2b2b",
                            edgecolor="black", lw=1.0, zorder=5))
    posiciones = (np.arange(n) - (n - 1) / 2.0) * sep
    for u in posiciones:
        encendido = abs(u - error) <= ancho / 2.0
        eje.add_patch(Circle((u, frente), 2.2,
                             facecolor=AMARILLO if encendido else "#8a8a8a",
                             edgecolor="black", lw=0.7, zorder=6))

    _numero(eje, -46, 10, 1)
    _numero(eje, 45, 0, 2)
    _numero(eje, 24, 0, 3)
    _numero(eje, 75, 20, 4)
    _numero(eje, -30, 32, 5)
    eje.annotate("", xy=(-17, 23), xytext=(-28, 30),
                 arrowprops=dict(arrowstyle="->", color=ROJO, lw=1.0), zorder=9)
    _numero(eje, 0, -9, 6)
    _numero(eje, -45, -27, 7)
    _numero(eje, 2, -34, 8)
    _numero(eje, error, 36, 9)

    _cota(eje, (0, 30), (d, 30), f"$d$ = {d:.0f} mm",
          desfase=(0, 0), tam=8)
    eje.text(0, -52, "separación entre ruedas: $2d$ = "
             f"{2 * d:.0f} mm", ha="center", fontsize=7.2, color=GRIS)

    eje.set_xlim(-95, 95)
    eje.set_ylim(-60, 46)
    eje.set_aspect("equal")
    eje.axis("off")
    eje.set_title("Vista superior (planta)", fontsize=9.5)


def _perfil(eje) -> None:
    """Vista lateral: el radio de la rueda y lo lejos que va la tira."""
    p = modelo.ROBOT
    r = p["r"] * 1e3
    frente = p["sensor_front"] * 1e3

    eje.add_patch(Rectangle((-70, -4), 150, 4, facecolor="#dcdcdc",
                            edgecolor="none", zorder=1))
    eje.add_patch(Rectangle((-20, 0), 62, 2.5, facecolor="#1a1a1a",
                            edgecolor="none", zorder=2))
    eje.add_patch(Circle((0, r), r, facecolor="#333333", edgecolor="black",
                         lw=1.0, zorder=3))
    eje.add_patch(Circle((0, r), 4, facecolor="#bbbbbb", edgecolor="none",
                         zorder=4))
    eje.add_patch(FancyBboxPatch((-50, 2 * r + 4), 70, 14,
                                 boxstyle="round,pad=0,rounding_size=4",
                                 facecolor="#e8eef7", edgecolor=AZUL, lw=1.6,
                                 zorder=4))
    eje.add_patch(Rectangle((frente - 6, 2 * r - 12), 12, 8,
                            facecolor="#2b2b2b", edgecolor="black", lw=1.0,
                            zorder=5))
    for dx in (-4, 0, 4):
        eje.plot([frente + dx, frente + dx * 1.6], [2 * r - 12, 2],
                 color=IR, lw=1.0, alpha=0.75, zorder=2)

    _numero(eje, -20, 44, 4)
    _numero(eje, frente - 2, 2 * r - 8, 5)
    _cota(eje, (0, 0), (0, r), f"$r$ = {r:.0f} mm", color="white", tam=8,
          fondo="#333333")
    _cota(eje, (0, 2 * r + 26), (frente, 2 * r + 26),
          f"$s_f$ = {frente:.0f} mm", desfase=(0, 7), tam=8)
    eje.annotate("tira de sensores\n(mira al piso)", xy=(frente + 3, 2 * r - 12),
                 xytext=(frente + 17, 2 * r - 26),
                 arrowprops=dict(arrowstyle="->", color=GRIS, lw=1.0),
                 fontsize=7.4, color=GRIS, va="center")
    eje.annotate("avance", xy=(58, 2 * r + 11), xytext=(34, 2 * r + 11),
                 arrowprops=dict(arrowstyle="->", color=GRIS, lw=1.3),
                 fontsize=7.5, color=GRIS, va="center")
    eje.text(-68, 2, "piso", fontsize=7, color=GRIS)
    eje.set_xlim(-70, 78)
    eje.set_ylim(-8, 2 * r + 34)
    eje.set_aspect("equal")
    eje.axis("off")
    eje.set_title("Vista lateral (perfil)", fontsize=9.5)


def _leyenda(eje) -> None:
    """Lista numerada que acompaña al esquema."""
    eje.axis("off")
    for renglon, (numero, texto) in enumerate(_LEYENDA):
        y = 1.0 - renglon * 0.115
        eje.scatter([0.045], [y], s=95, color=ROJO, transform=eje.transAxes,
                    edgecolor="white", linewidth=1.0, clip_on=False)
        eje.text(0.045, y, str(numero), transform=eje.transAxes, ha="center",
                 va="center", fontsize=7, color="white", fontweight="bold")
        eje.text(0.10, y, texto, transform=eje.transAxes, ha="left", va="center",
                 fontsize=7.4)


def mapa_del_robot() -> plt.Figure:
    """Esquema del robot completo: planta, perfil y leyenda numerada.

    Returns:
        matplotlib.figure.Figure: figura con las tres piezas. Se guarda con
        `.savefig(...)` o se muestra con `plt.show()`.
    """
    figura = plt.figure(figsize=(13.0, 5.4))
    rejilla = figura.add_gridspec(2, 2, width_ratios=(1.55, 1.0),
                                  height_ratios=(1.0, 0.92), hspace=0.22,
                                  wspace=0.02)
    _planta(figura.add_subplot(rejilla[:, 0]))
    _perfil(figura.add_subplot(rejilla[0, 1]))
    _leyenda(figura.add_subplot(rejilla[1, 1]))
    return figura


def _par(eje, sobre_linea: bool) -> None:
    """Un par LED infrarrojo / fototransistor visto de lado."""
    eje.add_patch(Rectangle((-26, 34), 52, 6, facecolor="#2b2b2b",
                            edgecolor="black", lw=1.0, zorder=3))
    eje.add_patch(Polygon([[-10, 34], [-4, 34], [-7, 27]], closed=True,
                          facecolor=IR, edgecolor="black", lw=0.8, zorder=4))
    eje.add_patch(Circle((7, 31), 3.4, facecolor="#4a4a4a", edgecolor="black",
                         lw=0.8, zorder=4))

    eje.add_patch(Rectangle((-30, -3), 60, 3, facecolor="#f5efe0",
                            edgecolor="#cccccc", lw=0.8, zorder=1))
    if sobre_linea:
        eje.add_patch(Rectangle((-14, -3), 28, 3.2, facecolor="#1a1a1a",
                                edgecolor="none", zorder=2))

    for dx in (-2.5, 0.0, 2.5):
        eje.annotate("", xy=(-7 + dx, 0.4), xytext=(-7 + dx * 0.6, 26),
                     arrowprops=dict(arrowstyle="->", color=IR, lw=1.2,
                                     alpha=0.9))
    tope = 27.5 if not sobre_linea else 13.0
    for dx in (-2.0, 0.0, 2.0):
        eje.annotate("", xy=(7 + dx, tope), xytext=(7 + dx * 0.7, 1.0),
                     arrowprops=dict(arrowstyle="->", color=IR, lw=1.2,
                                     alpha=0.9 if not sobre_linea else 0.3))

    if sobre_linea:
        eje.text(-7, 21, "casi no refleja", ha="center", fontsize=7.6,
                 color=GRIS)
        eje.text(0, -9.5, "bit = 0", ha="center", fontsize=11,
                 fontweight="bold", color=ROJO)
        eje.text(0, -14, "la línea es negra: absorbe la luz del LED",
                 ha="center", fontsize=7.0, color=GRIS)
    else:
        eje.text(-7, 21, "refleja", ha="center", fontsize=7.6, color=GRIS)
        eje.text(0, -9.5, "bit = 1", ha="center", fontsize=11,
                 fontweight="bold", color="#1b7f3b")
        eje.text(0, -14, "el fondo es claro: devuelve luz al fototransistor",
                 ha="center", fontsize=7.0, color=GRIS)

    eje.text(-9, 45, "LED infrarrojo", ha="right", fontsize=7.2, color=IR)
    eje.text(5, 45, "fototransistor", ha="left", fontsize=7.2, color=GRIS)
    eje.annotate("", xy=(-7, 40.5), xytext=(-7, 43.5),
                 arrowprops=dict(arrowstyle="-", color=IR, lw=0.8))
    eje.annotate("", xy=(7, 35.5), xytext=(7, 43.5),
                 arrowprops=dict(arrowstyle="-", color=GRIS, lw=0.8))
    eje.set_xlim(-30, 30)
    eje.set_ylim(-16, 48)
    eje.set_aspect("equal")
    eje.axis("off")
    titulo = "Sobre la línea negra" if sobre_linea else "Sobre el fondo claro"
    eje.set_title(titulo, fontsize=9)


def _tira(eje) -> None:
    """Los 8 sensores juntos: bits, byte y centroide."""
    p = modelo.ROBOT
    n, sep = p["n_sensores"], p["sep_sensor"] * 1e3
    ancho = p["ancho_linea"] * 1e3
    error = -sep
    posiciones = (np.arange(n) - (n - 1) / 2.0) * sep
    bits = (np.abs(posiciones - error) <= ancho / 2.0).astype(int)

    eje.add_patch(Rectangle((error - ancho / 2, -9), ancho, 22,
                            facecolor="#1a1a1a", zorder=1))
    eje.add_patch(Rectangle((-16.5, -4.5), 33, 9, facecolor="none",
                            edgecolor="#7f7f7f", lw=1.0, ls=(0, (4, 2)),
                            zorder=2))
    for u, b in zip(posiciones, bits):
        eje.add_patch(Rectangle((u - 2.6, -2.6), 5.2, 5.2,
                                facecolor=AMARILLO if b else "#e8e8e8",
                                edgecolor="black", lw=0.9, zorder=4))
        eje.text(u, -11.5, str(b), ha="center", va="center", fontsize=9,
                 fontweight="bold", color=ROJO if b else GRIS, zorder=5)

    centroide = posiciones[bits.astype(bool)].mean()
    eje.plot([centroide, centroide], [-9, 13], color="#7ec8ff", lw=1.2,
             ls=(0, (3, 2)), zorder=6)
    eje.plot([centroide], [13.5], marker="v", color="#7ec8ff", ms=7, zorder=6)
    eje.text(centroide + 1.5, 15.5, "centroide de los encendidos",
             fontsize=7.2, color="#2f7fbf", va="center")

    _cota(eje, (posiciones[0], 20), (posiciones[-1], 20),
          f"7 $s_p$ = {7 * sep:.0f} mm", desfase=(0, 1.7), tam=7.2)
    _cota(eje, (error - ancho / 2, -16), (error + ancho / 2, -16),
          f"{ancho:.0f} mm", desfase=(12, 0), tam=7.0)
    for borde in (error - ancho / 2, error + ancho / 2):
        eje.plot([borde, borde], [-9, -13.5], color="#9a9a9a", lw=0.6,
                 ls=(0, (2, 2)), zorder=2)

    valor_byte = sensores.byte(bits)
    error_leido = sensores.error_desde_bits(bits) * 1e3
    eje.text(0.5, -0.13, "bits = " + " ".join(str(b) for b in bits) +
             f"   →   byte = {valor_byte}",
             transform=eje.transAxes, ha="center", fontsize=8.6,
             fontweight="bold")
    eje.text(0.5, -0.24, f"centroide en $\\bar k$ = "
             f"{posiciones[bits == 1].mean() / sep + (n - 1) / 2:.1f}"
             f"   →   $\\hat e$ = {error_leido:+.0f} mm",
             transform=eje.transAxes, ha="center", fontsize=8.6)
    eje.text(0.5, -0.34, "el robot no ve el error real: solo este byte",
             transform=eje.transAxes, ha="center", fontsize=7.4, color=GRIS)
    eje.text(0.5, -0.42, "contorno punteado: la placa de la tira",
             transform=eje.transAxes, ha="center", fontsize=7.0, color=GRIS)

    eje.set_xlim(-24, 24)
    eje.set_ylim(-19, 24)
    eje.set_aspect("equal")
    eje.axis("off")
    eje.set_title("La tira completa: 8 bits y el error que se deduce",
                  fontsize=9.5)


def detalle_del_sensor() -> plt.Figure:
    """Esquema del sensor: el principio físico y la tira de 8 con su byte.

    El ejemplo está dibujado con los mismos parámetros y las mismas funciones
    del modelo (`modelo.ROBOT`, `sensores.byte`, `sensores.error_desde_bits`),
    así que los números de la figura coinciden con los del cuaderno.

    Returns:
        matplotlib.figure.Figure: figura de tres paneles.
    """
    figura = plt.figure(figsize=(13.0, 3.9))
    rejilla = figura.add_gridspec(1, 3, width_ratios=(1.0, 1.0, 1.9),
                                  wspace=0.06)
    _par(figura.add_subplot(rejilla[0, 0]), sobre_linea=False)
    _par(figura.add_subplot(rejilla[0, 1]), sobre_linea=True)
    _tira(figura.add_subplot(rejilla[0, 2]))
    return figura
