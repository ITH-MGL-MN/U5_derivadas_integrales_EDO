"""Animación de la trayectoria del seguidor.

Dos salidas: una figura de Plotly con botón de play (para verla en el cuaderno)
y un GIF (para el PDF y para subir a Classroom). El GIF se hace con matplotlib y
Pillow, sin depender de ffmpeg.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np


def animar_plotly(sim: dict, cada: int = 20):
    """Figura de Plotly animada: el robot siguiendo la línea.

    Args:
        sim: lo que devuelve `modelo.simular_seguidor`.
        cada: se toma un cuadro cada `cada` muestras.

    Returns:
        go.Figure: la figura con el botón de play.
    """
    import plotly.graph_objects as go

    indices = list(range(0, sim["t"].size, cada))
    x, y = sim["x"], sim["y"]
    figura = go.Figure(
        data=[go.Scatter(x=np.cos(np.linspace(0, 2 * np.pi, 400)),
                         y=np.sin(np.linspace(0, 2 * np.pi, 400)),
                         mode="lines", name="línea", line=dict(color="#bbbbbb")),
              go.Scatter(x=[x[0]], y=[y[0]], mode="markers", name="robot",
                         marker=dict(size=14, color="#d62728"))],
        layout=go.Layout(template="plotly_white",
                         xaxis=dict(range=[-1.2, 1.2], title="x (m)"),
                         yaxis=dict(range=[-1.2, 1.2], scaleanchor="x", title="y (m)"),
                         updatemenus=[dict(type="buttons", buttons=[
                             dict(label="▶", method="animate", args=[None])])]))
    figura.frames = [go.Frame(data=[go.Scatter(x=[x[k]], y=[y[k]])]) for k in indices]
    return figura


def guardar_gif(sim: dict, ruta, cada: int = 20, duracion_ms: int = 40) -> str:
    """Guarda la animación como GIF con matplotlib y Pillow.

    Args:
        sim: lo que devuelve `modelo.simular_seguidor`.
        ruta: archivo de salida `.gif`.
        cada: un cuadro cada `cada` muestras.
        duracion_ms: duración de cada cuadro.

    Returns:
        str: la ruta del GIF guardado.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    from io import BytesIO

    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    indices = list(range(0, sim["t"].size, cada))
    cuadros = []
    for k in indices:
        figura, eje = plt.subplots(figsize=(5, 5))
        angulo = np.linspace(0, 2 * np.pi, 400)
        eje.plot(np.cos(angulo), np.sin(angulo), color="#cccccc")
        eje.plot(sim["x"][:k + 1], sim["y"][:k + 1], color="#d62728", lw=2)
        eje.plot(sim["x"][k], sim["y"][k], "o", color="#d62728", ms=8)
        eje.set_xlim(-1.25, 1.25)
        eje.set_ylim(-1.25, 1.25)
        eje.set_aspect("equal")
        eje.set_title(f"t = {sim['t'][k]:.2f} s")
        buffer = BytesIO()
        figura.savefig(buffer, format="png")
        plt.close(figura)
        buffer.seek(0)
        cuadros.append(Image.open(buffer).convert("RGB"))
    cuadros[0].save(destino, save_all=True, append_images=cuadros[1:],
                    duration=duracion_ms, loop=0)
    return str(destino)
