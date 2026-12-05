"""Figuras de Plotly con el estilo del reporte.

Cada función devuelve una figura ya lista (títulos, ejes, leyenda arriba,
plantilla clara). El cuaderno solo llama `figura.show()`; para el PDF se usa
`guardar_figura` y el PNG resultante se incluye en el LaTeX.
"""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

_COLORES = {"real": "#000000", "a": "#1f77b4", "b": "#d62728",
            "c": "#2ca02c", "d": "#9467bd", "e": "#ff7f0e"}


def _lienzo(titulos: list[str], alto: int = 900) -> go.Figure:
    """Tres paneles apilados con la plantilla del reporte."""
    figura = make_subplots(rows=len(titulos), cols=1, subplot_titles=titulos,
                           vertical_spacing=0.10)
    figura.update_layout(
        height=alto, template="plotly_white",
        margin=dict(l=64, r=24, t=64, b=48),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        hoverlabel=dict(font_size=12),
    )
    figura.update_annotations(font_size=13)
    return figura


def guardar_figura(figura, ruta, ancho: int = 1100, alto: int = 620) -> str:
    """Guarda la figura como PNG (para incluirla en el PDF).

    Args:
        figura: la figura de Plotly.
        ruta: archivo de salida, absoluto o relativo.
        ancho, alto: tamaño en píxeles.

    Returns:
        str: la ruta del archivo guardado.
    """
    from pathlib import Path

    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    figura.write_image(str(destino), width=ancho, height=alto)
    return str(destino)


def figura_derivadas(comparacion: dict) -> go.Figure:
    """Derivada del encoder: cruda contra filtrada, y su error."""
    t = comparacion["t"]
    figura = _lienzo(["1) Velocidad estimada desde los conteos",
                      "2) Error contra la referencia",
                      "3) Error RMS por camino"], alto=900)
    for nombre, color in (("sin_filtro", _COLORES["b"]), ("media_movil", _COLORES["a"]),
                          ("savitzky_golay", _COLORES["c"])):
        figura.add_trace(go.Scatter(x=t, y=comparacion[nombre], mode="lines",
                                    name=nombre, line=dict(color=color, width=2)), row=1, col=1)
    referencia = comparacion["sin_filtro"] if False else np.interp(t, t, comparacion["sin_filtro"])
    for nombre, color in (("sin_filtro", _COLORES["b"]), ("media_movil", _COLORES["a"]),
                          ("savitzky_golay", _COLORES["c"])):
        figura.add_trace(go.Scatter(x=t, y=np.abs(comparacion[nombre] - referencia),
                                    mode="lines", name=f"error {nombre}",
                                    line=dict(color=color), showlegend=False), row=2, col=1)
    nombres = list(comparacion["errores"])
    figura.add_trace(go.Bar(x=nombres, y=[comparacion["errores"][n] for n in nombres],
                            marker_color=[_COLORES["b"], _COLORES["a"], _COLORES["c"]],
                            showlegend=False), row=3, col=1)
    return figura


def figura_interpolacion(t_muestras, y_muestras, t_consulta, valores: dict) -> go.Figure:
    """Las tres interpolaciones sobre las muestras irregulares."""
    figura = _lienzo(["1) Muestras y las tres interpolaciones",
                      "2) Zoom del tramo con menos muestras"], alto=760)
    figura.add_trace(go.Scatter(x=t_muestras, y=y_muestras, mode="markers",
                                name="muestras", marker=dict(color=_COLORES["real"], size=7)),
                     row=1, col=1)
    for nombre, color in (("lineal", _COLORES["a"]), ("spline", _COLORES["c"]),
                          ("lagrange", _COLORES["e"])):
        figura.add_trace(go.Scatter(x=t_consulta, y=valores[nombre], mode="lines",
                                    name=nombre, line=dict(color=color, width=2)), row=1, col=1)
    return figura


def figura_trayectoria(sim: dict) -> go.Figure:
    """La pista, la trayectoria del robot y el error lateral."""
    from . import modelo

    figura = _lienzo(["1) Trayectoria del robot sobre la pista",
                      "2) Error lateral contra el tiempo",
                      "3) Velocidad de las dos ruedas"], alto=900)
    pista_x, pista_y = modelo.pista()
    figura.add_trace(go.Scatter(x=pista_x, y=pista_y, mode="lines",
                                name="pista a seguir",
                                line=dict(color="#bbbbbb", width=2)),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=sim["x"], y=sim["y"], mode="lines",
                                name="trayectoria",
                                line=dict(color=_COLORES["b"], width=2)),
                     row=1, col=1)
    fin = sim["x"].size - 1
    figura.add_trace(go.Scatter(x=[sim["x"][0]], y=[sim["y"][0]], mode="markers",
                                name="inicio",
                                marker=dict(size=9, color="#1f77b4")),
                     row=1, col=1)
    for forma, relleno, borde, nombre in (
            (modelo.chasis_del_robot(sim["x"][fin], sim["y"][fin], sim["theta"][fin]),
             "#e8eef7", "#1f4e79", "chasis"),
            (modelo.tira_del_robot(sim["x"][fin], sim["y"][fin], sim["theta"][fin]),
             "#2b2b2b", "black", None)):
        figura.add_trace(go.Scatter(
            x=[p[0] for p in forma] + [forma[0][0]],
            y=[p[1] for p in forma] + [forma[0][1]],
            mode="lines", fill="toself", name=nombre,
            line=dict(color=borde, width=1), fillcolor=relleno,
            showlegend=nombre is not None), row=1, col=1)
    for rueda in modelo.ruedas_del_robot(sim["x"][fin], sim["y"][fin],
                                         sim["theta"][fin]):
        figura.add_trace(go.Scatter(
            x=[p[0] for p in rueda] + [rueda[0][0]],
            y=[p[1] for p in rueda] + [rueda[0][1]],
            mode="lines", fill="toself", name="robot al final",
            line=dict(color="#c0392b", width=1), fillcolor="#c0392b",
            showlegend=False), row=1, col=1)
    figura.add_trace(go.Scatter(x=sim["t"], y=sim["e"], mode="lines", name="error lateral",
                                line=dict(color=_COLORES["a"])), row=2, col=1)
    figura.add_trace(go.Scatter(x=sim["t"], y=sim["wL"], mode="lines", name="rueda izquierda",
                                line=dict(color=_COLORES["c"])), row=3, col=1)
    figura.add_trace(go.Scatter(x=sim["t"], y=sim["wR"], mode="lines", name="rueda derecha",
                                line=dict(color=_COLORES["e"])), row=3, col=1)
    return figura


def boxplot_montecarlo(resultados: dict) -> go.Figure:
    """Cajas que comparan dos caminos con muchos ruidos distintos.

    Args:
        resultados: dict `{nombre: lista de valores}`.

    Returns:
        go.Figure: un boxplot por nombre.
    """
    figura = go.Figure()
    for nombre, valores in resultados.items():
        figura.add_trace(go.Box(y=valores, name=nombre, boxpoints="outliers"))
    figura.update_layout(template="plotly_white", height=480,
                         yaxis_title="métrica de desempeño",
                         title="Distribución con distintos niveles de ruido")
    return figura


def figura_ajuste(t, omega, identificacion: dict) -> go.Figure:
    """Respuesta medida contra el modelo de primer orden ajustado y su residuo.

    El segundo orden no se dibuja: su polo rápido es invisible en la respuesta,
    pero aparece en la tabla con las dos constantes de tiempo.
    """
    figura = _lienzo(["1) Respuesta al escalón y el modelo de primer orden",
                      "2) Residuo del modelo de primer orden"], alto=760)
    figura.add_trace(go.Scatter(x=t, y=omega, mode="lines", name="medida",
                                line=dict(color=_COLORES["real"], width=2)), row=1, col=1)
    modelo = identificacion["primer_orden"]
    figura.add_trace(go.Scatter(x=t, y=modelo["funcion"](t), mode="lines",
                                name="modelo de 1.er orden",
                                line=dict(color=_COLORES["a"], width=2)), row=1, col=1)
    figura.add_trace(go.Scatter(x=t, y=omega - modelo["funcion"](t), mode="lines",
                                name="residuo", line=dict(color=_COLORES["b"])), row=2, col=1)
    return figura
