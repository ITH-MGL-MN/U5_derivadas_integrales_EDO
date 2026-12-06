"""Animación de la trayectoria del seguidor.

Dos salidas: un GIF (la que se usa: para el PDF, para Classroom y para verla
fuera del cuaderno) y una figura de Plotly con botón de play, que en Colab no
alcanza su tasa de refresco. El GIF se hace con matplotlib y Pillow, sin
depender de ffmpeg.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np


def animar_plotly(sim: dict, cada: int = 20):
    """Figura de Plotly animada: el robot siguiendo la pista.

    Los cuadros se reproducen **a velocidad real**: cada uno dura lo que dura el
    tramo de simulación que representa. Si no se fija la duración, Plotly usa
    500 ms por cuadro y el robot parece avanzar a saltitos de cámara lenta.

    Args:
        sim: lo que devuelve `modelo.simular_seguidor`.
        cada: se toma un cuadro cada `cada` muestras.

    Returns:
        go.Figure: la figura con los botones de play y pausa.
    """
    import plotly.graph_objects as go

    from . import modelo

    pista_x, pista_y = modelo.pista()
    indices = list(range(0, sim["t"].size, cada))
    x, y, theta = sim["x"], sim["y"], sim["theta"]
    duracion = _duracion_de_cuadro_ms(sim, cada)

    def silueta(k):
        """Chasis, tira de sensores y los dos rectángulos de las ruedas."""
        trazos = []
        for forma, relleno, borde in (
                (modelo.chasis_del_robot(x[k], y[k], theta[k]), "#e8eef7", "#1f4e79"),
                (modelo.tira_del_robot(x[k], y[k], theta[k]), "#2b2b2b", "black")):
            trazos.append(go.Scatter(
                x=[p[0] for p in forma] + [forma[0][0]],
                y=[p[1] for p in forma] + [forma[0][1]],
                mode="lines", fill="toself", line=dict(color=borde, width=1),
                fillcolor=relleno, hoverinfo="skip", showlegend=False))
        for rueda in modelo.ruedas_del_robot(x[k], y[k], theta[k]):
            trazos.append(go.Scatter(
                x=[p[0] for p in rueda] + [rueda[0][0]],
                y=[p[1] for p in rueda] + [rueda[0][1]],
                mode="lines", fill="toself", line=dict(color="#c0392b", width=1),
                fillcolor="#c0392b", hoverinfo="skip", showlegend=False))
        return trazos

    figura = go.Figure(
        data=[go.Scatter(x=pista_x, y=pista_y, mode="lines", name="pista",
                         line=dict(color="#bbbbbb", width=2))]
             + silueta(0)
             + [go.Scatter(x=[x[0]], y=[y[0]], mode="markers", name="inicio",
                           marker=dict(size=9, color="#1f77b4"),
                           showlegend=True)],
        layout=go.Layout(template="plotly_white",
                         xaxis=dict(range=[-0.95, 0.95], title="x (m)"),
                         yaxis=dict(range=[-0.75, 0.75], scaleanchor="x",
                                    title="y (m)"),
                         updatemenus=[dict(
                             type="buttons", direction="left", x=0.0, y=1.15,
                             showactive=False,
                             buttons=[
                                 dict(label="▶", method="animate",
                                      args=[None, dict(frame=dict(duration=duracion,
                                                                  redraw=False),
                                                       fromcurrent=True,
                                                       transition=dict(duration=0))]),
                                 dict(label="❚❚", method="animate",
                                      args=[[None], dict(frame=dict(duration=0,
                                                                    redraw=False),
                                                         mode="immediate")]),
                             ])]))
    figura.frames = [go.Frame(data=silueta(k), name=str(k),
                              traces=[1, 2, 3, 4])
                     for k in indices]
    return figura


def _duracion_de_cuadro_ms(sim: dict, cada: int) -> int:
    """Cuántos milisegundos de simulación representa un cuadro.

    Args:
        sim: lo que devuelve `modelo.simular_seguidor`.
        cada: muestras guardadas por cuadro.

    Returns:
        int: duración del cuadro en ms, con un mínimo de 10 para que no se
        quede en cero si el muestreo es muy fino.
    """
    paso_ms = 1000.0 * float(np.median(np.diff(sim["t"])))
    return max(10, int(round(cada * paso_ms)))


def guardar_gif(sim: dict, ruta, cada: int = 20, duracion_ms: int = None) -> str:
    """Guarda la animación como GIF con matplotlib y Pillow.

    El robot se dibuja a escala: un círculo del tamaño del chasis y dos
    rectángulos rojos donde van las llantas.

    Args:
        sim: lo que devuelve `modelo.simular_seguidor`.
        ruta: archivo de salida `.gif`.
        cada: un cuadro cada `cada` muestras.
        duracion_ms: duración de cada cuadro; si se omite, se calcula para que
            el GIF corra a velocidad real (lo que dura el tramo simulado).

    Returns:
        str: la ruta del GIF guardado.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon
    from PIL import Image
    from io import BytesIO

    from . import modelo

    duracion_ms = _duracion_de_cuadro_ms(sim, cada) if duracion_ms is None else duracion_ms
    destino = Path(ruta)
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        # Pasa en unidades de red o en Drive: la carpeta no se puede crear.
        raise OSError(
            f"No se pudo crear la carpeta {destino.parent} para el GIF ({error}). "
            f"Pasa una ruta dentro de una carpeta que ya exista, por ejemplo "
            f"RAIZ / 'datos' / 'seguidor_linea' / 'trayectoria.gif'.") from error
    pista_x, pista_y = modelo.pista()
    indices = list(range(0, sim["t"].size, cada))
    cuadros = []
    for k in indices:
        figura, eje = plt.subplots(figsize=(6.0, 4.2))
        eje.plot(pista_x, pista_y, color="#cccccc", lw=2)
        eje.plot(sim["x"][:k + 1], sim["y"][:k + 1], color="#d62728", lw=1.6)
        eje.add_patch(Polygon(modelo.chasis_del_robot(sim["x"][k], sim["y"][k],
                                                      sim["theta"][k]),
                              closed=True, facecolor="#e8eef7",
                              edgecolor="#1f4e79", lw=0.9, zorder=3))
        for rueda in modelo.ruedas_del_robot(sim["x"][k], sim["y"][k],
                                             sim["theta"][k]):
            eje.add_patch(Polygon(rueda, closed=True, facecolor="#c0392b",
                                  edgecolor="#7b241c", lw=0.8, zorder=4))
        eje.add_patch(Polygon(modelo.tira_del_robot(sim["x"][k], sim["y"][k],
                                                    sim["theta"][k]),
                              closed=True, facecolor="#2b2b2b",
                              edgecolor="black", lw=0.6, zorder=5))
        eje.plot([sim["x"][0]], [sim["y"][0]], "o", color="#1f77b4", ms=6,
                 zorder=6)
        eje.set_xlim(-0.85, 0.85)
        eje.set_ylim(-0.62, 0.44)
        eje.set_aspect("equal")
        eje.set_xlabel("x (m)", fontsize=8)
        eje.set_ylabel("y (m)", fontsize=8)
        eje.tick_params(labelsize=7)
        eje.set_title(f"t = {sim['t'][k]:.2f} s", fontsize=9)
        buffer = BytesIO()
        figura.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
        plt.close(figura)
        buffer.seek(0)
        cuadros.append(Image.open(buffer).convert("RGB"))
    cuadros[0].save(destino, save_all=True, append_images=cuadros[1:],
                    duration=duracion_ms, loop=0)
    return str(destino)


def mostrar_gif(ruta, abrir: bool = True) -> str:
    """Da acceso al GIF guardado sin animarlo dentro del cuaderno.

    Se usa en lugar de la animación de JavaScript porque Plotly no alcanza su
    tasa de refresco en Colab y la trayectoria se ve a saltos. En Colab ofrece
    la descarga; en un cuaderno local abre el archivo con el visor del sistema,
    en su propia ventana. Fuera de un cuaderno no abre nada: solo informa.

    Args:
        ruta: el archivo que devolvió `guardar_gif`.
        abrir: si es `False`, solo se devuelve la ruta y no se abre nada.

    Returns:
        str: markdown con la ruta del GIF, listo para `informe.datos`.
    """
    destino = Path(ruta).expanduser().resolve()
    if not destino.exists():
        raise FileNotFoundError(f"No existe el GIF: {destino}")
    import pantalla

    if abrir and pantalla.hay_cuaderno():
        try:
            from google.colab import files
        except ImportError:
            try:
                os.startfile(destino)  # type: ignore[attr-defined]
            except (AttributeError, OSError):
                pass
        else:
            files.download(str(destino))
    return f"`{destino}`"
