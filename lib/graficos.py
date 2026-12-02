"""Laboratorios gráficos interactivos de la Unidad 5.

Un laboratorio dibuja un método, lo compara con el resultado exacto y con la
función equivalente de NumPy, y muestra **cómo cambia el error al refinar**.
Esa última gráfica es la que responde "¿qué método uso?" mejor que cualquier
párrafo.

Las figuras son de Plotly: se pueden ampliar, desplazar y muestran el valor de
cada punto al pasar el dedo o el cursor. En un teléfono eso es la diferencia
entre poder leer la gráfica y no poder. Cada laboratorio va en tres paneles
apilados, para la pantalla estrecha.

Este archivo no califica ni conoce al alumno: es material de consulta. Cada
laboratorio está escrito completo, aunque repita el armado de la figura, para
que se pueda leer de arriba abajo sin saltar a otra función.

Uso desde el cuaderno:

    from graficos import laboratorio
    laboratorio("derivada_centrada")
"""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

try:
    from pantalla import hay_cuaderno, mostrar
except ImportError:                     # fuera del repositorio, sin lib/ en la ruta
    def hay_cuaderno() -> bool:
        """Respaldo: nunca hay cuaderno interactivo."""
        return False

    def mostrar(texto: str) -> None:
        """Respaldo: imprime el texto tal cual."""
        print(texto)

__all__ = ["laboratorio"]

# Ejemplo del libro (23.1). Se usa cuando el cuaderno no pasa otro.
_EJEMPLO_LIBRO = {
    "nombre": "f(x) = -0.1x⁴ - 0.15x³ - 0.5x² - 0.25x + 1.2",
    "f": lambda x: -0.1 * x**4 - 0.15 * x**3 - 0.5 * x**2 - 0.25 * x + 1.2,
    "df": lambda x: -0.4 * x**3 - 0.45 * x**2 - 1.0 * x - 0.25,
    "a": 0.2,
    "b": 1.2,
    "n": 11,
    "x0": 0.5,
}

_MALLAS = (4, 8, 16, 32, 64, 128)

# Datos por omisión de cada laboratorio. Antes se mezclaba siempre el ejemplo del
# libro, y eso le pasaba a los de integración un intervalo (0.2, 1.2) que no era
# el suyo; además, la EDO del laboratorio de solvers arranca en t = 0 y con el
# intervalo del libro la solución exacta ya no coincidía.
_DEFECTOS = {
    "derivada_atras": _EJEMPLO_LIBRO,
    "derivada_centrada": _EJEMPLO_LIBRO,
    "filtrado": {"ventana": 7, "ruido": 0.02},
    "rectangulos": {"a": 0.0, "b": 2.0, "n": 8},
    "trapecio_simpson": {"a": 0.0, "b": 2.0, "n": 8},
    "ruido": {"a": 0.0, "b": 2.0, "ruido": 0.05},
    "euler_paso": {"t0": 0.0, "h": 1.0},
    "solvers": {"a": 0.0, "b": 4.0, "paso": 0.05},
    "multipaso": {"a": 0.0, "b": 4.0, "h": 0.5},
    "rigidez": {"t_final": 0.5},
}

_AZUL = "rgba(31,119,180,0.28)"
_VERDE = "rgba(44,160,44,0.28)"


# ---------------------------------------------------------------------------
# Utilidades de dibujo
# ---------------------------------------------------------------------------


def laboratorio(clave: str, ejemplo: dict | None = None) -> dict:
    """Dibuja el laboratorio de un método de la unidad.

    Args:
        clave: nombre del método; debe existir la función `_lab_<clave>`.
        ejemplo: diccionario con los datos del caso. Para los métodos de
            diferencias se usan `f`, `df`, `a`, `b`, `n`, `x0` y `nombre`; para
            `"filtrado"`, `ventana` y `ruido`; para los de integración, `a`,
            `b`, `n` y `ruido` según el laboratorio.

    Returns:
        dict: según el laboratorio; los de diferencias devuelven
        `{"error_refinado": ..., "pendiente": ...}` con el error máximo en la
        malla más fina y la pendiente ajustada de la gráfica log-log (1.0 para
        un método de primer orden, 2.0 para uno de segundo).

    Raises:
        KeyError: si `clave` no tiene laboratorio.
    """
    disponible = {nombre: valor for nombre, valor in globals().items() if nombre.startswith("_lab_")}
    funcion = disponible.get("_lab_" + clave)
    if funcion is None:
        raise KeyError(
            f"No hay laboratorio para {clave!r}. Los disponibles son: "
            + ", ".join(sorted(nombre[5:] for nombre in disponible))
        )
    datos = dict(_DEFECTOS.get(clave, _EJEMPLO_LIBRO))
    datos.update(ejemplo or {})
    return funcion(datos)


def _malla(datos: dict, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Construye la malla de muestras y los valores exactos.

    Args:
        datos: el ejemplo en uso.
        n: número de intervalos.

    Returns:
        tuple: `(x, y, df_exacta)`, todos del mismo tamaño (`n + 1`).
    """
    x = np.linspace(datos["a"], datos["b"], n + 1)
    return x, datos["f"](x), datos["df"](x)


def _pendiente(nj: np.ndarray, errores: np.ndarray) -> float:
    """Pendiente de la recta que mejor ajusta `log(error)` contra `log(h)`.

    Args:
        nj: número de intervalos de cada corrida.
        errores: error máximo de cada corrida.

    Returns:
        float: la pendiente; 1.0 significa error O(h), 2.0 significa O(h²).
    """
    return float(np.polyfit(np.log(1.0 / nj), np.log(errores), 1)[0])


def _figura(titulos: list[str], alto: int = 1180):
    """Lienzo de tres paneles apilados, con leyenda arriba.

    Args:
        titulos: título de cada panel, de arriba abajo.
        alto: altura total en píxeles.

    Returns:
        go.Figure: la figura con los tres ejes listos.
    """
    figura = make_subplots(rows=3, cols=1, subplot_titles=titulos, vertical_spacing=0.085)
    figura.update_layout(
        height=alto,
        margin=dict(l=64, r=24, t=104, b=48),
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.05, x=0, font=dict(size=10)),
        hoverlabel=dict(font_size=12),
    )
    figura.update_annotations(font_size=12)
    return figura


def _estilo(figura, fila: int, xlabel: str, ylabel: str) -> None:
    """Pone títulos de eje y rejilla suave a un panel.

    Args:
        figura: la figura en construcción.
        fila: número de panel (1, 2 o 3).
        xlabel: título del eje horizontal.
        ylabel: título del eje vertical.
    """
    figura.update_xaxes(title_text=xlabel, row=fila, col=1,
                        gridcolor="rgba(0,0,0,0.10)", zeroline=False)
    figura.update_yaxes(title_text=ylabel, row=fila, col=1,
                        gridcolor="rgba(0,0,0,0.10)", zeroline=False)


def _mostrar(figura) -> None:
    """Muestra la figura, solo dentro de un cuaderno.

    Fuera de un cuaderno (una prueba, un script) no se abre ninguna ventana: el
    resultado útil es el diccionario que devuelve cada laboratorio.

    Args:
        figura: la figura de Plotly ya construida.
    """
    if not hay_cuaderno():
        return
    figura.show(config={
        "displaylogo": False,
        "scrollZoom": True,
        "responsive": True,
        "modeBarButtonsToRemove": ["lasso2d", "select2d"],
    })


# ---------------------------------------------------------------------------
# Cuaderno 01 · Derivación numérica
# ---------------------------------------------------------------------------


def _lab_derivada_atras(datos: dict) -> dict:
    """Laboratorio de la diferencia hacia atrás (figura 23.2).

    Tres paneles: la secante hacia atrás sobre la señal, la derivada estimada
    contra la exacta y la de `np.gradient`, y el error contra el tamaño de paso
    en escala logarítmica.

    Args:
        datos: el ejemplo en uso.

    Returns:
        dict: `{"error_refinado", "pendiente"}` del método.
    """
    x, y, df_exacta = _malla(datos, datos["n"])
    h = x[1] - x[0]
    i0 = int(np.argmin(np.abs(x - datos["x0"])))

    atras = (y[i0] - y[i0 - 1]) / (x[i0] - x[i0 - 1])
    centrada = (y[i0 + 1] - y[i0 - 1]) / (x[i0 + 1] - x[i0 - 1])

    figura = _figura([
        f"1) Secante hacia atrás en x = {x[i0]:.2f}",
        "2) Estimación contra la derivada exacta",
        "3) Error máximo al refinar",
    ])

    figura.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name="muestras",
                                line=dict(color="#1f77b4", width=1), marker=dict(size=4),
                                hovertemplate="x=%{x:.3f}<br>f(x)=%{y:.6g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=[x[i0 - 1], x[i0]], y=[y[i0 - 1], y[i0]],
                                mode="lines", name="secante hacia atrás",
                                line=dict(color="#d62728", width=3),
                                hovertemplate="x=%{x:.3f}<br>y=%{y:.6g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=[x[i0]], y=[y[i0]], mode="markers", name="punto de estudio",
                                marker=dict(color="black", size=10, symbol="square"),
                                hovertemplate="x=%{x:.3f}<br>y=%{y:.6g}<extra></extra>"),
                     row=1, col=1)
    _estilo(figura, 1, "x", "f(x)")

    estimada = np.full_like(x, np.nan)
    estimada[1:] = np.diff(y) / np.diff(x)
    figura.add_trace(go.Scatter(x=x, y=df_exacta, mode="lines", name="exacta",
                                line=dict(color="black", width=2),
                                hovertemplate="x=%{x:.3f}<br>f'(x)=%{y:.6g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=x, y=estimada, mode="lines", name="atrás",
                                line=dict(color="#d62728", width=1.5, dash="dash"),
                                hovertemplate="x=%{x:.3f}<br>atrás=%{y:.6g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=x, y=np.gradient(y, x), mode="lines", name="np.gradient",
                                line=dict(color="#2ca02c", width=1.5, dash="dot"),
                                hovertemplate="x=%{x:.3f}<br>gradient=%{y:.6g}<extra></extra>"),
                     row=2, col=1)
    _estilo(figura, 2, "x", "f'(x)")

    errores = []
    for pasos in _MALLAS:
        xs, ys, exacta = _malla(datos, pasos)
        aproximada = np.full_like(ys, np.nan)
        aproximada[1:] = np.diff(ys) / np.diff(xs)
        errores.append(float(np.nanmax(np.abs(aproximada - exacta))))
    pendiente = _pendiente(np.array(_MALLAS, dtype=float), np.array(errores))

    figura.add_trace(go.Scatter(x=list(_MALLAS), y=errores, mode="lines+markers",
                                name=f"atrás (pendiente ≈ {pendiente:.2f})",
                                line=dict(color="#d62728"), marker=dict(size=6),
                                hovertemplate="intervalos=%{x}<br>error=%{y:.3e}<extra></extra>"),
                     row=3, col=1)
    referencia = errores[0] * (np.array(_MALLAS, dtype=float) ** -1)
    figura.add_trace(go.Scatter(x=list(_MALLAS), y=referencia, mode="lines",
                                name="referencia O(h)",
                                line=dict(color="black", width=1, dash="dot"),
                                hovertemplate="intervalos=%{x}<br>O(h)=%{y:.3e}<extra></extra>"),
                     row=3, col=1)
    figura.update_xaxes(type="log", row=3, col=1)
    figura.update_yaxes(type="log", row=3, col=1)
    _estilo(figura, 3, "número de intervalos", "error máximo")

    _mostrar(figura)

    mostrar(
        f"**{datos['nombre']}**\n\n"
        f"| Paso $h$ | Hacia atrás | Centrada | Exacta |\n|---|---|---|---|\n"
        f"| {h:.4f} | {atras:.6f} | {centrada:.6f} | {df_exacta[i0]:.6f} |\n\n"
        f"- Error máximo con {_MALLAS[-1]} intervalos: `{errores[-1]:.3e}`\n"
        f"- Pendiente del error: **{pendiente:.2f}** "
        f"(1.0 significa error $O(h)$, 2.0 significa $O(h^2)$)"
    )
    return {"error_refinado": errores[-1], "pendiente": pendiente}


def _lab_derivada_centrada(datos: dict) -> dict:
    """Laboratorio de la diferencia centrada (figura 23.3).

    Tres paneles: la secante centrada sobre la señal, la derivada estimada
    contra la exacta, y el error contra el tamaño de paso en escala
    logarítmica, comparado con el de la diferencia hacia atrás.

    Args:
        datos: el ejemplo en uso.

    Returns:
        dict: `{"error_refinado", "pendiente"}` del método.
    """
    x, y, df_exacta = _malla(datos, datos["n"])
    h = x[1] - x[0]
    i0 = int(np.argmin(np.abs(x - datos["x0"])))

    atras = (y[i0] - y[i0 - 1]) / (x[i0] - x[i0 - 1])
    centrada = (y[i0 + 1] - y[i0 - 1]) / (x[i0 + 1] - x[i0 - 1])

    figura = _figura([
        f"1) Secante centrada en x = {x[i0]:.2f}",
        "2) Estimación contra la derivada exacta",
        "3) Error máximo al refinar",
    ])

    figura.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name="muestras",
                                line=dict(color="#1f77b4", width=1), marker=dict(size=4),
                                hovertemplate="x=%{x:.3f}<br>f(x)=%{y:.6g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=[x[i0 - 1], x[i0 + 1]], y=[y[i0 - 1], y[i0 + 1]],
                                mode="lines", name="secante centrada",
                                line=dict(color="#2ca02c", width=3),
                                hovertemplate="x=%{x:.3f}<br>y=%{y:.6g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=[x[i0]], y=[y[i0]], mode="markers", name="punto de estudio",
                                marker=dict(color="black", size=10, symbol="square"),
                                hovertemplate="x=%{x:.3f}<br>y=%{y:.6g}<extra></extra>"),
                     row=1, col=1)
    _estilo(figura, 1, "x", "f(x)")

    estimada = np.full_like(x, np.nan)
    estimada[1:-1] = (y[2:] - y[:-2]) / (x[2:] - x[:-2])
    figura.add_trace(go.Scatter(x=x, y=df_exacta, mode="lines", name="exacta",
                                line=dict(color="black", width=2),
                                hovertemplate="x=%{x:.3f}<br>f'(x)=%{y:.6g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=x, y=estimada, mode="lines", name="centrada",
                                line=dict(color="#2ca02c", width=1.5, dash="dash"),
                                hovertemplate="x=%{x:.3f}<br>centrada=%{y:.6g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=x, y=np.gradient(y, x), mode="lines", name="np.gradient",
                                line=dict(color="#1f77b4", width=1.5, dash="dot"),
                                hovertemplate="x=%{x:.3f}<br>gradient=%{y:.6g}<extra></extra>"),
                     row=2, col=1)
    _estilo(figura, 2, "x", "f'(x)")

    errores_centrada, errores_atras = [], []
    for pasos in _MALLAS:
        xs, ys, exacta = _malla(datos, pasos)
        centrada_n = np.full_like(ys, np.nan)
        centrada_n[1:-1] = (ys[2:] - ys[:-2]) / (xs[2:] - xs[:-2])
        atras_n = np.full_like(ys, np.nan)
        atras_n[1:] = np.diff(ys) / np.diff(xs)
        errores_centrada.append(float(np.nanmax(np.abs(centrada_n - exacta))))
        errores_atras.append(float(np.nanmax(np.abs(atras_n - exacta))))
    pendiente = _pendiente(np.array(_MALLAS, dtype=float), np.array(errores_centrada))

    figura.add_trace(go.Scatter(x=list(_MALLAS), y=errores_centrada, mode="lines+markers",
                                name=f"centrada (pendiente ≈ {pendiente:.2f})",
                                line=dict(color="#2ca02c"), marker=dict(size=6),
                                hovertemplate="intervalos=%{x}<br>error=%{y:.3e}<extra></extra>"),
                     row=3, col=1)
    figura.add_trace(go.Scatter(x=list(_MALLAS), y=errores_atras, mode="lines",
                                name="atrás, para comparar",
                                line=dict(color="#d62728", width=1.5, dash="dash"),
                                hovertemplate="intervalos=%{x}<br>error=%{y:.3e}<extra></extra>"),
                     row=3, col=1)
    figura.update_xaxes(type="log", row=3, col=1)
    figura.update_yaxes(type="log", row=3, col=1)
    _estilo(figura, 3, "número de intervalos", "error máximo")

    _mostrar(figura)

    mostrar(
        f"**{datos['nombre']}**\n\n"
        f"| Paso $h$ | Hacia atrás | Centrada | Exacta |\n|---|---|---|---|\n"
        f"| {h:.4f} | {atras:.6f} | {centrada:.6f} | {df_exacta[i0]:.6f} |\n\n"
        f"- Error máximo de la centrada con {_MALLAS[-1]} intervalos: "
        f"`{errores_centrada[-1]:.3e}`\n"
        f"- Error máximo de la de atrás, en la misma malla: `{errores_atras[-1]:.3e}`\n"
        f"- Pendiente del error: **{pendiente:.2f}** "
        f"(1.0 significa error $O(h)$, 2.0 significa $O(h^2)$)"
    )
    return {"error_refinado": errores_centrada[-1], "pendiente": pendiente}


def _lab_filtrado(datos: dict) -> dict:
    """Laboratorio del filtrado antes de derivar.

    Tres paneles apilados: la señal medida y suavizada, la derivada cruda contra
    la filtrada y la exacta, y el error de la derivada según el ancho de la
    ventana, donde se ve que filtrar de más también arruina la estimación.

    Args:
        datos: además de las claves comunes, `ventana` (muestras de la media
            móvil; 7 por omisión) y `ruido` (desviación estándar; 0.02 por
            omisión). La señal es un seno de 1 Hz con su tercer armónico, medida
            a 200 muestras por segundo, como un lazo de control.

    Returns:
        dict: `{"ventana", "error", "ventana_optima"}` con el error medio de la
        derivada en la ventana elegida y la ventana que lo minimiza.
    """
    ventana = int(datos.get("ventana", 7))
    ruido = float(datos.get("ruido", 0.02))
    frecuencia = 1.0
    muestreo = 200.0
    armonico = 0.3

    t = np.arange(0.0, 2.0, 1.0 / muestreo)
    limpia = (np.sin(2.0 * np.pi * frecuencia * t)
              + armonico * np.sin(2.0 * np.pi * 3.0 * frecuencia * t))
    generador = np.random.default_rng(7)
    medida = limpia + generador.normal(0.0, ruido, t.size)

    exacta = (2.0 * np.pi * frecuencia * np.cos(2.0 * np.pi * frecuencia * t)
              + armonico * 6.0 * np.pi * frecuencia * np.cos(2.0 * np.pi * 3.0 * frecuencia * t))
    suave = np.convolve(medida, np.ones(ventana) / ventana, mode="same")
    derivada_cruda = np.gradient(medida, t)
    derivada_suave = np.gradient(suave, t)

    figura = _figura([
        f"1) La señal y su suavizado (ruido σ = {ruido})",
        "2) La derivada: el ruido se multiplica",
        "3) Error según el ancho de la ventana",
    ])

    figura.add_trace(go.Scatter(x=t, y=medida, mode="lines", name="señal medida",
                                line=dict(color="rgba(130,130,130,0.55)", width=1),
                                hovertemplate="t=%{x:.3f} s<br>medida=%{y:.4g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=t, y=suave, mode="lines",
                                name=f"media móvil de {ventana} muestras",
                                line=dict(color="#1f77b4", width=2.5),
                                hovertemplate="t=%{x:.3f} s<br>suave=%{y:.4g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=t, y=limpia, mode="lines", name="señal real",
                                line=dict(color="black", width=1.5, dash="dash"),
                                hovertemplate="t=%{x:.3f} s<br>real=%{y:.4g}<extra></extra>"),
                     row=1, col=1)
    _estilo(figura, 1, "tiempo (s)", "posición")

    figura.add_trace(go.Scatter(x=t, y=derivada_cruda, mode="lines", name="derivada sin filtrar",
                                line=dict(color="rgba(150,150,150,0.6)", width=1),
                                hovertemplate="t=%{x:.3f} s<br>cruda=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=t, y=derivada_suave, mode="lines",
                                name="derivada de la señal filtrada",
                                line=dict(color="#1f77b4", width=2.5),
                                hovertemplate="t=%{x:.3f} s<br>filtrada=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=t, y=exacta, mode="lines", name="derivada exacta",
                                line=dict(color="black", width=1.5, dash="dash"),
                                hovertemplate="t=%{x:.3f} s<br>exacta=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    tope = 2.5 * float(np.max(np.abs(exacta)))
    figura.update_yaxes(range=[-tope, tope], row=2, col=1)
    _estilo(figura, 2, "tiempo (s)", "velocidad")

    ventanas = np.arange(1, 62, 2)
    errores = []
    for ancho in ventanas:
        filtrada = np.convolve(medida, np.ones(ancho) / ancho, mode="same")
        aproximada = np.gradient(filtrada, t)
        interior = slice(ancho, -ancho)
        errores.append(float(np.mean(np.abs(aproximada[interior] - exacta[interior]))))
    errores = np.array(errores)
    optima = int(ventanas[int(np.argmin(errores))])

    figura.add_trace(go.Scatter(x=list(ventanas), y=list(errores), mode="lines+markers",
                                name="error de la derivada",
                                line=dict(color="#2ca02c"), marker=dict(size=5),
                                hovertemplate="ventana=%{x}<br>error=%{y:.4f}<extra></extra>"),
                     row=3, col=1)
    figura.add_vline(x=int(ventana), line=dict(color="#1f77b4", width=2, dash="dash"),
                     row=3, col=1)
    figura.add_vline(x=int(optima), line=dict(color="#d62728", width=2, dash="dot"),
                     row=3, col=1)
    figura.add_annotation(x=int(ventana), y=1.0, yref="y3 domain", showarrow=False,
                          text=f"tu ventana: {ventana}", font=dict(color="#1f77b4", size=11),
                          xanchor="left", yanchor="top")
    figura.add_annotation(x=int(optima), y=0.0, yref="y3 domain", showarrow=False,
                          text=f"la mejor: {optima}", font=dict(color="#d62728", size=11),
                          xanchor="right", yanchor="bottom")
    figura.update_yaxes(type="log", row=3, col=1)
    _estilo(figura, 3, "muestras de la media móvil", "error medio")

    _mostrar(figura)

    error_elegida = errores[int(np.argmin(np.abs(ventanas - ventana)))]
    mostrar(
        f"**Ventana elegida:** {ventana} muestras · "
        f"error medio de la derivada `{error_elegida:.4f}`\n\n"
        f"**Sin filtrar** (ventana de 1 muestra) el error medio es "
        f"`{errores[0]:.4f}`: la derivada sigue al ruido, no a la señal. "
        f"**La mejor ventana de este caso es {optima}**, con `{errores.min():.4f}`.\n\n"
        "| Ventana | Error medio |\n|---|---|\n"
        + "\n".join(f"| {ancho} | {valor:.4f} |"
                    for ancho, valor in zip(ventanas[::5], errores[::5]))
        + "\n\n*Mira el panel 3: a la izquierda manda el ruido, a la derecha el "
        "filtro se come la señal. El mínimo es lo que hay que buscar, y no está "
        "en los extremos.*"
    )
    return {"ventana": ventana, "error": error_elegida, "ventana_optima": optima}


# ---------------------------------------------------------------------------
# Cuaderno 02 · Integración numérica
# ---------------------------------------------------------------------------


def _integral_exacta(a: float, b: float) -> float:
    """Integral de la función de prueba entre a y b.

    La función es f(t) = 2 + 1.5t - 0.4t² + e^(-t) y su primitiva
    S(t) = 2t + 0.75t² - 0.4t³/3 - e^(-t). Se eligió con un término
    exponencial a propósito: así Simpson **no** es exacto y su orden se puede
    medir en la gráfica (con un polinomio de grado dos daría error de máquina).

    Args:
        a: extremo inferior.
        b: extremo superior.

    Returns:
        float: el valor exacto de la integral.
    """
    def primitiva(x):
        return 2.0 * x + 0.75 * x**2 - 0.4 * x**3 / 3.0 - np.exp(-x)

    return float(primitiva(b) - primitiva(a))


def _senal_de_prueba(t: np.ndarray) -> np.ndarray:
    """Valores de la función de prueba en los instantes dados."""
    return 2.0 + 1.5 * t - 0.4 * t**2 + np.exp(-t)


def _lab_rectangulos(datos: dict) -> dict:
    """Laboratorio de las tres reglas del rectángulo sobre datos muestreados.

    Tres paneles apilados: los rectángulos de cada regla, la integral acumulada
    contra la exacta, y el error total al refinar con la pendiente de cada una.

    Args:
        datos: `a`, `b` y `n` (intervalos de la malla gruesa; 8 por omisión).

    Returns:
        dict: `{"error_izquierda", "error_derecha", "error_punto_medio"}` en la
        malla fina.
    """
    a = float(datos.get("a", 0.0))
    b = float(datos.get("b", 2.0))
    n = int(datos.get("n", 8))

    t = np.linspace(a, b, n + 1)
    y = _senal_de_prueba(t)
    h = t[1] - t[0]

    figura = _figura([
        f"1) Altura de cada rectángulo: izquierda (azul) y derecha (rojo), n = {n}",
        "2) Integral acumulada: cada regla se despega a su manera",
        "3) Error total al refinar",
    ])

    for indice in range(n):
        figura.add_shape(type="rect", x0=t[indice], x1=t[indice + 1], y0=0, y1=y[indice],
                         fillcolor=_AZUL, line=dict(width=0), layer="below",
                         row=1, col=1)
        figura.add_shape(type="line", x0=t[indice + 1], x1=t[indice + 1], y0=0, y1=y[indice],
                         line=dict(color="rgba(214,39,40,0.6)", width=1), row=1, col=1)
    figura.add_trace(go.Scatter(x=t, y=y, mode="lines+markers", name="muestras",
                                line=dict(color="black", width=1.5), marker=dict(size=6),
                                hovertemplate="t=%{x:.3f}<br>f(t)=%{y:.4g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name="área de la izquierda",
                                marker=dict(symbol="square", size=11, color=_AZUL)),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="altura de la derecha",
                                line=dict(color="rgba(214,39,40,0.7)", width=2)),
                     row=1, col=1)
    _estilo(figura, 1, "t", "f(t)")

    izquierda_acumulada = np.concatenate(([0.0], np.cumsum(y[:-1] * h)))
    derecha_acumulada = np.concatenate(([0.0], np.cumsum(y[1:] * h)))
    medio_acumulada = np.concatenate(([0.0], np.cumsum(0.5 * (y[:-1] + y[1:]) * h)))
    exacta_acumulada = np.array([_integral_exacta(a, x) for x in t])

    figura.add_trace(go.Scatter(x=t, y=exacta_acumulada, mode="lines", name="exacta",
                                line=dict(color="black", width=2.5),
                                hovertemplate="t=%{x:.3f}<br>exacta=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=t, y=izquierda_acumulada, mode="lines+markers", name="izquierda",
                                line=dict(color="#1f77b4", dash="dash"), marker=dict(size=4),
                                hovertemplate="t=%{x:.3f}<br>izquierda=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=t, y=derecha_acumulada, mode="lines+markers", name="derecha",
                                line=dict(color="#d62728", dash="dash"), marker=dict(size=4),
                                hovertemplate="t=%{x:.3f}<br>derecha=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=t, y=medio_acumulada, mode="lines+markers", name="punto medio",
                                line=dict(color="#2ca02c", dash="dashdot"), marker=dict(size=4),
                                hovertemplate="t=%{x:.3f}<br>medio=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    _estilo(figura, 2, "t", "integral de a hasta t")

    mallas = (4, 8, 16, 32, 64, 128, 256)
    errores = {"izquierda": [], "derecha": [], "punto medio": []}
    exacto = _integral_exacta(a, b)
    for pasos in mallas:
        ts = np.linspace(a, b, pasos + 1)
        ys = _senal_de_prueba(ts)
        ancho = ts[1] - ts[0]
        errores["izquierda"].append(abs(float(np.sum(ys[:-1] * ancho)) - exacto))
        errores["derecha"].append(abs(float(np.sum(ys[1:] * ancho)) - exacto))
        errores["punto medio"].append(abs(float(np.sum(0.5 * (ys[:-1] + ys[1:]) * ancho)) - exacto))

    for nombre, color, marca in (("izquierda", "#1f77b4", "circle"),
                                 ("derecha", "#d62728", "square"),
                                 ("punto medio", "#2ca02c", "triangle-up")):
        pendiente = _pendiente(np.array(mallas, dtype=float), np.array(errores[nombre]))
        figura.add_trace(go.Scatter(x=list(mallas), y=errores[nombre], mode="lines+markers",
                                    name=f"{nombre} (pendiente ≈ {pendiente:.2f})",
                                    line=dict(color=color), marker=dict(size=5, symbol=marca),
                                    hovertemplate="intervalos=%{x}<br>error=%{y:.3e}<extra></extra>"),
                         row=3, col=1)
    referencia = np.array(errores["izquierda"])[0] * (np.array(mallas, dtype=float) ** -1)
    figura.add_trace(go.Scatter(x=list(mallas), y=referencia, mode="lines", name="referencia O(h)",
                                line=dict(color="black", width=1, dash="dot"),
                                hovertemplate="intervalos=%{x}<br>O(h)=%{y:.3e}<extra></extra>"),
                     row=3, col=1)
    figura.update_xaxes(type="log", row=3, col=1)
    figura.update_yaxes(type="log", row=3, col=1)
    _estilo(figura, 3, "número de intervalos", "error absoluto")

    _mostrar(figura)

    mostrar(
        f"**Integral exacta** entre {a:g} y {b:g}: `{_integral_exacta(a, b):.6f}`\n\n"
        "| Regla | Integral | Error |\n|---|---|---|\n"
        f"| izquierda | {float(np.sum(y[:-1] * h)):.6f} | {errores['izquierda'][-1]:.3e} |\n"
        f"| derecha | {float(np.sum(y[1:] * h)):.6f} | {errores['derecha'][-1]:.3e} |\n"
        f"| punto medio | {float(np.sum(0.5 * (y[:-1] + y[1:]) * h)):.6f} | "
        f"{errores['punto medio'][-1]:.3e} |\n\n"
        "*Con datos muestreados, el punto medio necesita el valor en el centro del "
        "intervalo, que no existe: por eso se promedia los extremos y el resultado "
        "coincide con el trapecio. Con la función a mano sí se evalúa el centro.*"
    )
    return {"error_izquierda": errores["izquierda"][-1],
            "error_derecha": errores["derecha"][-1],
            "error_punto_medio": errores["punto medio"][-1]}


def _lab_trapecio_simpson(datos: dict) -> dict:
    """Laboratorio del trapecio y de Simpson sobre una función conocida.

    Tres paneles apilados: el área que sombrea el trapecio, el área que sombrea
    Simpson 1/3 con los mismos nodos, y el error de los dos al refinar.

    Args:
        datos: `a`, `b` y `n` (intervalos; debe ser par para Simpson, 8 por
            omisión).

    Returns:
        dict: `{"error_trapecio", "error_simpson"}` en la malla más fina.
    """
    from scipy.integrate import simpson

    a = float(datos.get("a", 0.0))
    b = float(datos.get("b", 2.0))
    n = int(datos.get("n", 8))
    if n % 2:
        n += 1

    t = np.linspace(a, b, n + 1)
    y = _senal_de_prueba(t)
    fina = np.linspace(a, b, 400)

    figura = _figura([
        f"1) Trapecio con n = {n}: une los nodos con rectas",
        "2) Simpson 1/3 con los mismos nodos: une de tres en tres con parábolas",
        "3) Error al refinar: la diferencia entre los dos órdenes",
    ])

    figura.add_trace(go.Scatter(x=fina, y=_senal_de_prueba(fina), mode="lines", name="f(t)",
                                line=dict(color="black", width=2.5),
                                hovertemplate="t=%{x:.3f}<br>f(t)=%{y:.4g}<extra></extra>"),
                     row=1, col=1)
    for indice in range(n):
        figura.add_trace(go.Scatter(x=[t[indice], t[indice + 1]],
                                    y=[y[indice], y[indice + 1]],
                                    mode="lines", fill="tozeroy",
                                    line=dict(color="rgba(31,119,180,0.8)", width=1.5),
                                    fillcolor=_AZUL, showlegend=False, hoverinfo="skip"),
                         row=1, col=1)
    figura.add_trace(go.Scatter(x=t, y=y, mode="markers", name="nodos",
                                marker=dict(color="#1f77b4", size=8),
                                hovertemplate="t=%{x:.3f}<br>f(t)=%{y:.4g}<extra></extra>"),
                     row=1, col=1)
    _estilo(figura, 1, "t", "f(t)")

    figura.add_trace(go.Scatter(x=fina, y=_senal_de_prueba(fina), mode="lines", name="f(t)",
                                line=dict(color="black", width=2.5), showlegend=False,
                                hovertemplate="t=%{x:.3f}<br>f(t)=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    for inicio in range(0, n, 2):
        xs = t[inicio:inicio + 3]
        if xs.size < 3:
            break
        coeficientes = np.polyfit(xs, _senal_de_prueba(xs), 2)
        tramo = np.linspace(xs[0], xs[-1], 40)
        figura.add_trace(go.Scatter(x=tramo, y=np.polyval(coeficientes, tramo),
                                    mode="lines", fill="tozeroy",
                                    line=dict(color="rgba(44,160,44,0.9)", width=2),
                                    fillcolor=_VERDE, showlegend=False, hoverinfo="skip"),
                         row=2, col=1)
    figura.add_trace(go.Scatter(x=t, y=y, mode="markers", name="nodos",
                                marker=dict(color="#2ca02c", size=8), showlegend=False,
                                hovertemplate="t=%{x:.3f}<br>f(t)=%{y:.4g}<extra></extra>"),
                     row=2, col=1)
    _estilo(figura, 2, "t", "f(t)")

    mallas = (2, 4, 8, 16, 32, 64, 128)
    errores_trapecio, errores_simpson = [], []
    exacto = _integral_exacta(a, b)
    for pasos in mallas:
        ts = np.linspace(a, b, pasos + 1)
        ys = _senal_de_prueba(ts)
        errores_trapecio.append(abs(float(np.trapezoid(ys, ts)) - exacto))
        errores_simpson.append(abs(float(simpson(ys, x=ts)) - exacto))

    pendiente_t = _pendiente(np.array(mallas, dtype=float), np.array(errores_trapecio))
    pendiente_s = _pendiente(np.array(mallas, dtype=float), np.array(errores_simpson))
    figura.add_trace(go.Scatter(x=list(mallas), y=errores_trapecio, mode="lines+markers",
                                name=f"trapecio (pendiente ≈ {pendiente_t:.2f})",
                                line=dict(color="#1f77b4"), marker=dict(size=6),
                                hovertemplate="intervalos=%{x}<br>error=%{y:.3e}<extra></extra>"),
                     row=3, col=1)
    figura.add_trace(go.Scatter(x=list(mallas), y=errores_simpson, mode="lines+markers",
                                name=f"Simpson (pendiente ≈ {pendiente_s:.2f})",
                                line=dict(color="#2ca02c"),
                                marker=dict(size=6, symbol="triangle-up"),
                                hovertemplate="intervalos=%{x}<br>error=%{y:.3e}<extra></extra>"),
                     row=3, col=1)
    figura.update_xaxes(type="log", row=3, col=1)
    figura.update_yaxes(type="log", row=3, col=1)
    _estilo(figura, 3, "número de intervalos", "error absoluto")

    _mostrar(figura)

    integral_trapecio = float(np.trapezoid(y, t))
    integral_simpson = float(simpson(y, x=t))
    mostrar(
        f"**Integral exacta** entre {a:g} y {b:g}: `{exacto:.6f}`\n\n"
        "| Método | Integral | Error |\n|---|---|---|\n"
        f"| trapecio | {integral_trapecio:.6f} | {errores_trapecio[-1]:.3e} |\n"
        f"| Simpson 1/3 | {integral_simpson:.6f} | {errores_simpson[-1]:.3e} |\n\n"
        "Al duplicar los intervalos, el trapecio divide su error entre 4 y Simpson "
        "entre 16: ese es el efecto de ganar dos órdenes."
    )
    return {"error_trapecio": errores_trapecio[-1], "error_simpson": errores_simpson[-1]}


def _lab_ruido(datos: dict) -> dict:
    """Laboratorio de por qué derivar amplifica el ruido e integrar lo atenúa.

    Con la **misma** señal medida, tres paneles apilados: la señal y su ruido,
    la derivada numérica contra la exacta, y la integral acumulada contra la
    exacta.

    Args:
        datos: `a`, `b` y `ruido` (desviación estándar del sensor). La señal es
            f(t) = 2 + 1.5t - 0.4t² + e^(-t), muestreada a 200 Hz.

    Returns:
        dict: `{"ruido", "error_derivada", "error_integral"}` con las raíces
        del error cuadrático medio de cada operación.
    """
    a = float(datos.get("a", 0.0))
    b = float(datos.get("b", 2.0))
    ruido = float(datos.get("ruido", 0.05))
    muestreo = 200.0

    t = np.arange(a, b, 1.0 / muestreo)
    real = _senal_de_prueba(t)
    generador = np.random.default_rng(5)
    medida = real + generador.normal(0.0, ruido, t.size)

    exacta_derivada = 1.5 - 0.8 * t - np.exp(-t)
    derivada = np.gradient(medida, t)

    anchos = np.diff(t)
    integral = np.concatenate(([0.0], np.cumsum(0.5 * (medida[:-1] + medida[1:]) * anchos)))
    exacta_integral = np.array([_integral_exacta(a, x) for x in t])

    error_derivada = float(np.sqrt(np.mean((derivada - exacta_derivada) ** 2)))
    error_integral = float(np.sqrt(np.mean((integral - exacta_integral) ** 2)))
    ruido_medido = float(np.std(medida - real))

    figura = _figura([
        f"1) La señal y su ruido (σ = {ruido})",
        "2) Derivar: el ruido se multiplica y tapa la curva",
        "3) Integrar: las dos curvas se pegan",
    ])

    figura.add_trace(go.Scatter(x=t, y=medida, mode="lines", name="señal medida",
                                line=dict(color="rgba(140,140,140,0.6)", width=1),
                                hovertemplate="t=%{x:.3f} s<br>medida=%{y:.5g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=t, y=real, mode="lines", name="señal real",
                                line=dict(color="black", width=2, dash="dash"),
                                hovertemplate="t=%{x:.3f} s<br>real=%{y:.5g}<extra></extra>"),
                     row=1, col=1)
    _estilo(figura, 1, "tiempo (s)", "f(t)")

    figura.add_trace(go.Scatter(x=t, y=derivada, mode="lines", name="derivada de la señal medida",
                                line=dict(color="#d62728", width=1),
                                hovertemplate="t=%{x:.3f} s<br>derivada=%{y:.5g}<extra></extra>"),
                     row=2, col=1)
    figura.add_trace(go.Scatter(x=t, y=exacta_derivada, mode="lines", name="derivada exacta",
                                line=dict(color="black", width=2, dash="dash"),
                                hovertemplate="t=%{x:.3f} s<br>exacta=%{y:.5g}<extra></extra>"),
                     row=2, col=1)
    _estilo(figura, 2, "tiempo (s)", "f'(t)")

    figura.add_trace(go.Scatter(x=t, y=integral, mode="lines", name="integral de la señal medida",
                                line=dict(color="#1f77b4", width=2.5),
                                hovertemplate="t=%{x:.3f} s<br>integral=%{y:.5g}<extra></extra>"),
                     row=3, col=1)
    figura.add_trace(go.Scatter(x=t, y=exacta_integral, mode="lines", name="integral exacta",
                                line=dict(color="black", width=2, dash="dash"),
                                hovertemplate="t=%{x:.3f} s<br>exacta=%{y:.5g}<extra></extra>"),
                     row=3, col=1)
    _estilo(figura, 3, "tiempo (s)", "integral acumulada")

    _mostrar(figura)

    mostrar(
        f"**Ruido en la señal:** `{ruido_medido:.4f}` (desviación estándar de lo "
        "que el sensor agrega a la curva real).\n\n"
        "| Operación | Error medio (RMS) | Respecto al ruido |\n|---|---|---|\n"
        f"| derivar | {error_derivada:.4f} | × {error_derivada / ruido_medido:.0f} |\n"
        f"| integrar | {error_integral:.4f} | × {error_integral / ruido_medido:.2f} |\n\n"
        f"Al final del intervalo, la integral medida se aparta de la exacta apenas "
        f"`{abs(integral[-1] - exacta_integral[-1]):.4f}` sobre un total de "
        f"`{exacta_integral[-1]:.4f}`.\n\n"
        "*Derivar resta dos muestras vecinas y divide entre un paso pequeño: el "
        "ruido entra completo y multiplicado. Integrar suma muchos valores y las "
        "fluctuaciones de signo opuesto se compensan: el ruido crece como la raíz "
        "del número de muestras, mientras la señal crece con el número de muestras, "
        "así que el error relativo baja.*"
    )
    return {"ruido": ruido_medido, "error_derivada": error_derivada,
            "error_integral": error_integral}


# ---------------------------------------------------------------------------
# Cuaderno 03 · EDO de un paso
# ---------------------------------------------------------------------------

# Problema de valor inicial del libro (ejemplo 25.5):
#   y' = 4 e^(0.8 t) - 0.5 y,  y(0) = 2
# con solución exacta conocida, para poder medir el error de verdad.
_Y0 = 2.0


def _edo(t, y):
    """Pendiente del PVI del libro en el instante t."""
    return 4.0 * np.exp(0.8 * t) - 0.5 * y


def _edo_exacta(t):
    """Solución exacta del PVI del libro."""
    return (4.0 / 1.3) * (np.exp(0.8 * t) - np.exp(-0.5 * t)) + _Y0 * np.exp(-0.5 * t)


def _un_paso(metodo: str, t0: float, y0: float, h: float) -> float:
    """Da un solo paso con el método pedido.

    Args:
        metodo: `"euler"`, `"heun"` o `"rk4"`.
        t0: instante inicial.
        y0: valor inicial.
        h: tamaño del paso.

    Returns:
        float: el valor estimado en `t0 + h`.
    """
    if metodo == "euler":
        return y0 + _edo(t0, y0) * h
    if metodo == "heun":
        predictor = y0 + _edo(t0, y0) * h
        return y0 + 0.5 * (_edo(t0, y0) + _edo(t0 + h, predictor)) * h
    k1 = _edo(t0, y0)
    k2 = _edo(t0 + h / 2, y0 + k1 * h / 2)
    k3 = _edo(t0 + h / 2, y0 + k2 * h / 2)
    k4 = _edo(t0 + h, y0 + k3 * h)
    return y0 + (k1 + 2 * k2 + 2 * k3 + k4) * h / 6


def _lab_euler_paso(datos: dict) -> dict:
    """Laboratorio de un paso: Euler, Heun y RK4 sobre el mismo intervalo.

    Tres paneles apilados: la recta de Euler contra la curva exacta, el valor
    que da cada método con el mismo paso, y el error de un paso contra el
    tamaño del paso (donde se ven las pendientes 1, 2 y 4).

    Args:
        datos: `t0` (0 por omisión) y `h` (1 por omisión), el paso del primer
            panel.

    Returns:
        dict: `{"euler", "heun", "rk4", "exacta"}` en `t0 + h`.
    """
    t0 = float(datos.get("t0", 0.0))
    h = float(datos.get("h", 1.0))
    t1 = t0 + h

    exacta_final = float(_edo_exacta(t1))
    euler = _un_paso("euler", t0, _Y0, h)
    heun = _un_paso("heun", t0, _Y0, h)
    rk4 = _un_paso("rk4", t0, _Y0, h)

    figura = _figura([
        f"1) Un paso de h = {h:g}: la recta de Euler contra la curva exacta",
        "2) El mismo paso con tres métodos",
        "3) Error de un paso contra el tamaño del paso",
    ])

    curva_t = np.linspace(t0, t1, 200)
    figura.add_trace(go.Scatter(x=curva_t, y=_edo_exacta(curva_t), mode="lines",
                                name="solución exacta",
                                line=dict(color="black", width=2.5),
                                hovertemplate="t=%{x:.3f}<br>exacta=%{y:.5g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=[t0, t1], y=[_Y0, euler], mode="lines+markers",
                                name="un paso de Euler",
                                line=dict(color="#d62728", width=3), marker=dict(size=9),
                                hovertemplate="t=%{x:.3f}<br>euler=%{y:.5g}<extra></extra>"),
                     row=1, col=1)
    figura.add_trace(go.Scatter(x=[t1], y=[exacta_final], mode="markers",
                                name="valor exacto en t + h",
                                marker=dict(color="black", size=12, symbol="x"),
                                hovertemplate="t=%{x:.3f}<br>exacta=%{y:.5g}<extra></extra>"),
                     row=1, col=1)
    _estilo(figura, 1, "t", "y")

    figura.add_trace(go.Scatter(x=["Euler", "Heun", "RK4", "exacta"],
                                y=[euler, heun, rk4, exacta_final], mode="markers+text",
                                text=[f"{v:.4f}" for v in (euler, heun, rk4, exacta_final)],
                                textposition="top center", textfont=dict(size=11),
                                marker=dict(size=12, color=["#d62728", "#1f77b4", "#2ca02c", "black"]),
                                showlegend=False,
                                hovertemplate="%{x}: %{y:.6g}<extra></extra>"),
                     row=2, col=1)
    _estilo(figura, 2, "método", f"valor en t = {t1:g}")

    pasos = np.array([1.0, 0.5, 0.25, 0.125, 0.0625, 0.03125])
    errores = {"euler": [], "heun": [], "rk4": []}
    for tamano in pasos:
        referencia = float(_edo_exacta(t0 + tamano))
        for metodo in errores:
            errores[metodo].append(abs(_un_paso(metodo, t0, _Y0, tamano) - referencia))

    for metodo, color, marca in (("euler", "#d62728", "circle"),
                                 ("heun", "#1f77b4", "square"),
                                 ("rk4", "#2ca02c", "triangle-up")):
        pendiente = _pendiente(1.0 / pasos, np.array(errores[metodo]))
        figura.add_trace(go.Scatter(x=list(pasos), y=errores[metodo], mode="lines+markers",
                                    name=f"{metodo} (pendiente ≈ {pendiente:.2f})",
                                    line=dict(color=color), marker=dict(size=6, symbol=marca),
                                    hovertemplate="h=%{x:.4f}<br>error=%{y:.3e}<extra></extra>"),
                         row=3, col=1)
    figura.update_xaxes(type="log", autorange="reversed", row=3, col=1)
    figura.update_yaxes(type="log", row=3, col=1)
    _estilo(figura, 3, "tamaño del paso h (se achica a la derecha)", "error de un paso")

    _mostrar(figura)

    mostrar(
        f"**En t = {t1:g}**, con un solo paso de $h = {h:g}$:\n\n"
        "| Método | Valor | Error |\n|---|---|---|\n"
        f"| Euler | {euler:.4f} | {abs(euler - exacta_final):.4f} |\n"
        f"| Heun | {heun:.4f} | {abs(heun - exacta_final):.4f} |\n"
        f"| RK4 | {rk4:.4f} | {abs(rk4 - exacta_final):.4f} |\n"
        f"| exacta | {exacta_final:.4f} | — |\n\n"
        "*Mira el panel 3: al reducir el paso a la mitad, Euler divide su error entre "
        "2, Heun entre 4 y RK4 entre 16. Eso es lo que significan los órdenes 1, 2 y 4.*"
    )
    return {"euler": euler, "heun": heun, "rk4": rk4, "exacta": exacta_final}


def _lab_solvers(datos: dict) -> dict:
    """Laboratorio de `solve_ivp`: trayectoria, error y número de evaluaciones.

    Tres paneles apilados: la trayectoria de cada integrador contra la exacta,
    el error a lo largo del tiempo, y cuántas veces se evaluó la pendiente en
    cada uno. Es el panel que justifica elegir un método y no otro.

    Args:
        datos: `a` y `b` (extremos del intervalo; 0 y 4 por omisión) y `paso`
            (paso fijo de Euler; 0.25 por omisión).

    Returns:
        dict: `{"evaluaciones_euler", "evaluaciones_rk45", "error_euler",
        "error_rk45"}`.
    """
    from scipy.integrate import solve_ivp

    a = float(datos.get("a", 0.0))
    b = float(datos.get("b", 4.0))
    paso = float(datos.get("paso", 0.05))

    malla = np.arange(a, b + 1e-12, paso)
    euler = np.zeros(malla.size)
    euler[0] = _Y0
    for indice in range(malla.size - 1):
        euler[indice + 1] = euler[indice] + _edo(malla[indice], euler[indice]) * paso

    salida = {}
    trayectorias = {"Euler": (malla, euler)}
    for metodo in ("RK23", "RK45"):
        solucion = solve_ivp(_edo, [a, b], [_Y0], method=metodo, t_eval=malla,
                             rtol=1e-6, atol=1e-9)
        trayectorias[metodo] = (solucion.t, solucion.y[0])
        salida[f"evaluaciones_{metodo.lower()}"] = int(solucion.nfev)
    salida["evaluaciones_euler"] = int(malla.size - 1)

    exacta = _edo_exacta(malla)
    figura = _figura([
        "1) La trayectoria: quién sigue a la solución exacta",
        "2) Error a lo largo del tiempo",
        "3) Evaluaciones de la pendiente: el costo de cada método",
    ])

    figura.add_trace(go.Scatter(x=malla, y=exacta, mode="lines", name="exacta",
                                line=dict(color="black", width=3),
                                hovertemplate="t=%{x:.3f}<br>exacta=%{y:.5g}<extra></extra>"),
                     row=1, col=1)
    for nombre, color, marca in (("Euler", "#d62728", "circle"),
                                 ("RK23", "#1f77b4", "square"),
                                 ("RK45", "#2ca02c", "triangle-up")):
        figura.add_trace(go.Scatter(x=trayectorias[nombre][0], y=trayectorias[nombre][1],
                                    mode="lines+markers", name=nombre,
                                    line=dict(color=color), marker=dict(size=5, symbol=marca),
                                    hovertemplate="t=%{x:.3f}<br>y=%{y:.5g}<extra></extra>"),
                         row=1, col=1)
    _estilo(figura, 1, "t", "y")

    figura.add_trace(go.Scatter(x=malla, y=np.abs(euler - exacta), mode="lines+markers",
                                name="error de Euler",
                                line=dict(color="#d62728"), marker=dict(size=5),
                                hovertemplate="t=%{x:.3f}<br>error=%{y:.3e}<extra></extra>"),
                     row=2, col=1)
    for nombre, color, marca in (("RK23", "#1f77b4", "square"), ("RK45", "#2ca02c", "triangle-up")):
        figura.add_trace(go.Scatter(x=malla, y=np.abs(trayectorias[nombre][1] - exacta),
                                    mode="lines+markers", name=f"error de {nombre}",
                                    line=dict(color=color), marker=dict(size=5, symbol=marca),
                                    hovertemplate="t=%{x:.3f}<br>error=%{y:.3e}<extra></extra>"),
                         row=2, col=1)
    figura.update_yaxes(type="log", row=2, col=1)
    _estilo(figura, 2, "t", "error absoluto")

    nombres = ["Euler", "RK23", "RK45"]
    valores = [salida["evaluaciones_euler"], salida["evaluaciones_rk23"],
               salida["evaluaciones_rk45"]]
    figura.add_trace(go.Bar(x=nombres, y=valores, marker_color=["#d62728", "#1f77b4", "#2ca02c"],
                            text=[str(v) for v in valores], textposition="outside",
                            showlegend=False,
                            hovertemplate="%{x}: %{y} evaluaciones<extra></extra>"),
                     row=3, col=1)
    _estilo(figura, 3, "método", "evaluaciones de la pendiente")

    _mostrar(figura)

    salida["error_euler"] = float(np.max(np.abs(euler - exacta)))
    salida["error_rk45"] = float(np.max(np.abs(trayectorias["RK45"][1] - exacta)))
    mostrar(
        f"Entre {a:g} y {b:g} con paso de Euler $h = {paso:g}$:\n\n"
        "| Método | Evaluaciones | Error máximo |\n|---|---|---|\n"
        f"| Euler | {salida['evaluaciones_euler']} | {salida['error_euler']:.3e} |\n"
        f"| RK23 | {salida['evaluaciones_rk23']} | "
        f"{float(np.max(np.abs(trayectorias['RK23'][1] - exacta))):.3e} |\n"
        f"| RK45 | {salida['evaluaciones_rk45']} | {salida['error_rk45']:.3e} |\n\n"
        "*El panel 3 es el que decide: RK45 paga más evaluaciones por paso, pero "
        "elige el paso solo y llega con un error mínimo. Euler con paso fijo es "
        "baratísimo por paso y carísimo en pasos. Ningún método es gratis.*"
    )
    return salida


# ---------------------------------------------------------------------------
# Cuaderno 04 · EDO multipaso y rigidez
# ---------------------------------------------------------------------------

# Coeficientes de Adams-Bashforth: el valor nuevo es el actual más h por una
# combinación de las pendientes ya calculadas. De ahí que no haya que evaluar f
# en los pasos intermedios.
_COEFICIENTES_AB = {
    2: (3.0 / 2.0, -1.0 / 2.0),
    4: (55.0 / 24.0, -59.0 / 24.0, 37.0 / 24.0, -9.0 / 24.0),
}


def _rk4_paso(f, t: float, y: float, h: float, cuenta: list) -> tuple[float, float]:
    """Un paso de RK4 que además devuelve la pendiente del punto de partida.

    Args:
        f: la pendiente `f(t, y)`.
        t: instante actual.
        y: valor actual.
        h: tamaño del paso.
        cuenta: lista de un elemento donde se acumulan las evaluaciones de `f`.

    Returns:
        tuple: `(valor en t + h, f(t, y))`; la pendiente se regala porque es
        `k1` y es justo el dato que un multipaso necesita guardar.
    """
    k1 = f(t, y)
    k2 = f(t + h / 2, y + k1 * h / 2)
    k3 = f(t + h / 2, y + k2 * h / 2)
    k4 = f(t + h, y + k3 * h)
    cuenta[0] += 4
    return y + (k1 + 2 * k2 + 2 * k3 + k4) * h / 6, k1


def _pasos_fijos(metodo: str, f, a: float, b: float, y0: float, h: float) -> tuple:
    """Integra con Euler o Heun de paso fijo y cuenta las evaluaciones.

    Args:
        metodo: `"euler"` o `"heun"`.
        f: la pendiente `f(t, y)`.
        a: extremo izquierdo.
        b: extremo derecho.
        y0: condición inicial.
        h: tamaño del paso.

    Returns:
        tuple: `(t, y, evaluaciones)`.
    """
    n = int(round((b - a) / h))
    t = np.linspace(a, b, n + 1)
    y = np.zeros(n + 1)
    y[0] = y0
    cuenta = 0
    for i in range(n):
        pendiente = f(t[i], y[i])
        if metodo == "euler":
            y[i + 1] = y[i] + pendiente * h
            cuenta += 1
        else:
            predictor = y[i] + pendiente * h
            y[i + 1] = y[i] + 0.5 * (pendiente + f(t[i + 1], predictor)) * h
            cuenta += 2
    return t, y, cuenta


def _rk4_serie(f, a: float, b: float, y0: float, h: float) -> tuple:
    """Integra con RK4 de paso fijo y cuenta las evaluaciones.

    Args:
        f: la pendiente `f(t, y)`.
        a: extremo izquierdo.
        b: extremo derecho.
        y0: condición inicial.
        h: tamaño del paso.

    Returns:
        tuple: `(t, y, evaluaciones)`.
    """
    n = int(round((b - a) / h))
    t = np.linspace(a, b, n + 1)
    y = np.zeros(n + 1)
    y[0] = y0
    cuenta = [0]
    for i in range(n):
        y[i + 1], _ = _rk4_paso(f, t[i], y[i], h, cuenta)
    return t, y, cuenta[0]


def _adams(f, a: float, b: float, y0: float, h: float, nodos: int, corregido: bool) -> tuple:
    """Integra con Adams-Bashforth de `nodos` pasos y cuenta las evaluaciones.

    El arranque se hace con RK4 del mismo paso, que es lo que se hace en la
    práctica: los multipaso no son autoarrancables porque necesitan varios
    valores previos. Con `corregido=True` se aplica además un corrector de
    Adams-Moulton (predictor-corrector con una sola corrección, sin iterar).

    Args:
        f: la pendiente `f(t, y)`.
        a: extremo izquierdo.
        b: extremo derecho.
        y0: condición inicial.
        h: tamaño del paso.
        nodos: 2 o 4.
        corregido: si aplica el corrector de Adams-Moulton.

    Returns:
        tuple: `(t, y, evaluaciones)`.
    """
    n = int(round((b - a) / h))
    t = np.linspace(a, b, n + 1)
    y = np.zeros(n + 1)
    y[0] = y0
    pendientes = np.zeros(n + 1)
    cuenta = [0]

    arranque = nodos - 1
    for i in range(arranque):
        y[i + 1], pendientes[i] = _rk4_paso(f, t[i], y[i], h, cuenta)
    pendientes[arranque] = f(t[arranque], y[arranque])
    cuenta[0] += 1

    coeficientes = _COEFICIENTES_AB[nodos]
    for i in range(arranque, n):
        predicho = y[i] + h * sum(c * pendientes[i - j] for j, c in enumerate(coeficientes))
        if not corregido:
            y[i + 1] = predicho
            pendientes[i + 1] = f(t[i + 1], y[i + 1])
            cuenta[0] += 1
        else:
            pendiente_predicha = f(t[i + 1], predicho)
            y[i + 1] = y[i] + h * (9 * pendiente_predicha + 19 * pendientes[i]
                                   - 5 * pendientes[i - 1] + pendientes[i - 2]) / 24.0
            pendientes[i + 1] = f(t[i + 1], y[i + 1])
            cuenta[0] += 2
    return t, y, cuenta[0]


def _lab_multipaso(datos: dict) -> dict:
    """Laboratorio de multipaso: mismo paso, menos evaluaciones.

    Tres paneles apilados: las trayectorias contra la exacta, el error a lo
    largo del tiempo, y un barrido de paso que grafica el error final contra las
    evaluaciones que costó cada corrida. Ese último panel es el que permite
    comparar métodos con el mismo presupuesto de trabajo.

    Args:
        datos: `a` y `b` (extremos; 0 y 4 por omisión) y `h` (paso fijo; 0.5).

    Returns:
        dict: `{"exacta", "metodos": {nombre: {"valor", "error",
        "evaluaciones"}}}`.
    """
    a = float(datos.get("a", 0.0))
    b = float(datos.get("b", 4.0))
    h = float(datos.get("h", 0.5))

    exacta_final = float(_edo_exacta(b))
    trayectorias = {}
    t_euler, y_euler, n_euler = _pasos_fijos("euler", _edo, a, b, _Y0, h)
    t_heun, y_heun, n_heun = _pasos_fijos("heun", _edo, a, b, _Y0, h)
    t_ab2, y_ab2, n_ab2 = _adams(_edo, a, b, _Y0, h, 2, corregido=False)
    t_ab4, y_ab4, n_ab4 = _adams(_edo, a, b, _Y0, h, 4, corregido=False)
    t_am4, y_am4, n_am4 = _adams(_edo, a, b, _Y0, h, 4, corregido=True)
    t_rk4, y_rk4, n_rk4 = _rk4_serie(_edo, a, b, _Y0, h)

    malla = np.linspace(a, b, 400)
    trayectorias["exacta"] = (malla, _edo_exacta(malla), 0)
    trayectorias["Euler"] = (t_euler, y_euler, n_euler)
    trayectorias["AB2"] = (t_ab2, y_ab2, n_ab2)
    trayectorias["AB4"] = (t_ab4, y_ab4, n_ab4)
    trayectorias["AB4 + AM4"] = (t_am4, y_am4, n_am4)
    trayectorias["RK4"] = (t_rk4, y_rk4, n_rk4)

    figura = _figura([
        f"1) La solución de {a:g} a {b:g}, con paso h = {h:g}",
        "2) Error contra la solución exacta, a lo largo del tiempo",
        "3) Error final contra evaluaciones: cada punto es una corrida con otro paso",
    ])

    figura.add_trace(go.Scatter(x=malla, y=_edo_exacta(malla), mode="lines", name="exacta",
                                line=dict(color="black", width=3),
                                hovertemplate="t=%{x:.3f}<br>exacta=%{y:.5g}<extra></extra>"),
                     row=1, col=1)
    for nombre, color, marca in (("Euler", "#d62728", "circle"),
                                 ("AB2", "#9467bd", "square"),
                                 ("AB4", "#1f77b4", "triangle-up"),
                                 ("AB4 + AM4", "#2ca02c", "diamond"),
                                 ("RK4", "#8c564b", "star")):
        serie_t, serie_y, _ = trayectorias[nombre]
        figura.add_trace(go.Scatter(x=serie_t, y=serie_y, mode="lines+markers", name=nombre,
                                    line=dict(color=color), marker=dict(size=6, symbol=marca),
                                    hovertemplate="t=%{x:.3f}<br>y=%{y:.5g}<extra></extra>"),
                         row=1, col=1)
    _estilo(figura, 1, "t", "y")

    for nombre, color, marca in (("Euler", "#d62728", "circle"),
                                 ("AB2", "#9467bd", "square"),
                                 ("AB4", "#1f77b4", "triangle-up"),
                                 ("AB4 + AM4", "#2ca02c", "diamond"),
                                 ("RK4", "#8c564b", "star")):
        serie_t, serie_y, _ = trayectorias[nombre]
        figura.add_trace(go.Scatter(x=serie_t, y=np.abs(serie_y - _edo_exacta(serie_t)),
                                    mode="lines+markers", name=f"error de {nombre}",
                                    line=dict(color=color), marker=dict(size=5, symbol=marca),
                                    showlegend=False,
                                    hovertemplate="t=%{x:.3f}<br>error=%{y:.3e}<extra></extra>"),
                         row=2, col=1)
    figura.update_yaxes(type="log", row=2, col=1)
    _estilo(figura, 2, "t", "error absoluto")

    # En el orden en que se leen: de un paso barato a orden alto, con los
    # multipaso en medio.
    series = {"Euler": (y_euler, n_euler), "Heun": (y_heun, n_heun),
              "AB2": (y_ab2, n_ab2), "AB4": (y_ab4, n_ab4),
              "AB4 + AM4": (y_am4, n_am4), "RK4": (y_rk4, n_rk4)}
    metodos = {}
    for nombre, (serie_y, evaluaciones) in series.items():
        metodos[nombre] = {"valor": float(serie_y[-1]),
                           "error": abs(float(serie_y[-1]) - exacta_final),
                           "evaluaciones": int(evaluaciones)}

    # Panel 3: barrido de paso. Cada método se corre con varios pasos y se
    # grafica el error final contra el total de evaluaciones que costó. Así se
    # comparan de verdad: con el mismo presupuesto de trabajo.
    barrido = {}
    for nombre in ("Euler", "Heun", "AB2", "AB4", "AB4 + AM4", "RK4"):
        puntos = []
        for paso in (1.0, 0.5, 0.25, 0.125, 0.0625):
            if nombre == "Euler":
                _, serie, evaluaciones = _pasos_fijos("euler", _edo, a, b, _Y0, paso)
            elif nombre == "Heun":
                _, serie, evaluaciones = _pasos_fijos("heun", _edo, a, b, _Y0, paso)
            elif nombre == "RK4":
                _, serie, evaluaciones = _rk4_serie(_edo, a, b, _Y0, paso)
            elif nombre == "AB2":
                _, serie, evaluaciones = _adams(_edo, a, b, _Y0, paso, 2, corregido=False)
            elif nombre == "AB4":
                _, serie, evaluaciones = _adams(_edo, a, b, _Y0, paso, 4, corregido=False)
            else:
                _, serie, evaluaciones = _adams(_edo, a, b, _Y0, paso, 4, corregido=True)
            puntos.append((int(evaluaciones), abs(float(serie[-1]) - exacta_final)))
        barrido[nombre] = puntos

    for nombre, color, marca in (("Euler", "#d62728", "circle"),
                                 ("Heun", "#ff7f0e", "cross"),
                                 ("AB2", "#9467bd", "square"),
                                 ("AB4", "#1f77b4", "triangle-up"),
                                 ("AB4 + AM4", "#2ca02c", "diamond"),
                                 ("RK4", "#8c564b", "star")):
        figura.add_trace(go.Scatter(x=[punto[0] for punto in barrido[nombre]],
                                    y=[punto[1] for punto in barrido[nombre]],
                                    mode="lines+markers", name=nombre,
                                    line=dict(color=color), marker=dict(size=8, symbol=marca),
                                    hovertemplate="%{x} evaluaciones<br>"
                                                  "error=%{y:.3e}<extra>" + nombre + "</extra>"),
                         row=3, col=1)
    figura.update_xaxes(type="log", row=3, col=1)
    figura.update_yaxes(type="log", row=3, col=1)
    _estilo(figura, 3, "evaluaciones de la pendiente (escala log)",
            "error final (escala log)")

    _mostrar(figura)

    filas = "\n".join(
        f"| {nombre} | {fila['valor']:.5f} | {fila['error']:.3e} | {fila['evaluaciones']} |"
        for nombre, fila in metodos.items()
    )
    mostrar(
        f"En t = {b:g}, con paso $h = {h:g}$ para todos:\n\n"
        "| Método | Valor | Error | Evaluaciones de f |\n|---|---|---|---|\n"
        f"{filas}\n"
        f"| exacta | {exacta_final:.5f} | — | — |\n\n"
        "*Mira el panel 3: cada punto es una corrida con otro paso y el eje "
        "horizontal es lo que costó. Euler se queda fuera de la nube: paga poco "
        "por paso y no compra nada. Heun y AB2 quedan cerca uno del otro, y "
        "AB4, AB4 + AM4 y RK4 forman la frontera de los métodos de orden 4. "
        "Entre esos tres la diferencia es de un factor pequeño, así que la "
        "elección no la decide el error: la decide si el paso puede cambiar "
        "(RK4) o está fijo (multipaso).*"
    )
    return {"exacta": exacta_final, "metodos": metodos}


# Parámetros del motor de corriente directa del caso: la parte eléctrica tiene
# una constante de tiempo de 0.1 ms y la mecánica de 1 s. Esa diferencia de
# 10000 veces es la definición práctica de un sistema rígido.
_MOTOR = {"R": 2.0, "L": 2.0e-4, "Ke": 0.05, "Kt": 0.05,
          "J": 1.0e-3, "b": 1.0e-3, "V": 12.0, "TL": 0.01}


def _motor(t, estado, p: dict) -> list:
    """Derivadas del motor: corriente y velocidad angular.

    Args:
        t: instante (el sistema es autónomo).
        estado: `[i, omega]`, corriente en A y velocidad en rad/s.
        p: parámetros del motor.

    Returns:
        list: `[di/dt, domega/dt]`.
    """
    corriente, velocidad = estado
    di_dt = (p["V"] - p["R"] * corriente - p["Ke"] * velocidad) / p["L"]
    domega_dt = (p["Kt"] * corriente - p["b"] * velocidad - p["TL"]) / p["J"]
    return [di_dt, domega_dt]


def _euler_motor(p: dict, h: float, t_final: float) -> dict:
    """Corre el motor con Euler de paso fijo y dice hasta dónde aguanta.

    Args:
        p: parámetros del motor.
        h: tamaño del paso.
        t_final: instante final.

    Returns:
        dict: `{"estable", "t_explota", "omega_final"}`; `t_explota` es el
        primer instante en que el estado deja de ser finito o se sale de rango.
    """
    pasos = int(round(t_final / h))
    estado = np.array([0.0, 0.0])
    for i in range(pasos):
        with np.errstate(over="ignore", invalid="ignore"):
            estado = estado + np.array(_motor(i * h, estado, p)) * h
        if not np.all(np.isfinite(estado)) or np.max(np.abs(estado)) > 1e6:
            return {"estable": False, "t_explota": (i + 1) * h, "omega_final": None}
    return {"estable": True, "t_explota": None, "omega_final": float(estado[1])}


def _lab_rigidez(datos: dict) -> dict:
    """Laboratorio de rigidez: dos escalas de tiempo en el mismo motor.

    Tres paneles apilados: la corriente en los primeros milisegundos (la escala
    rápida), la velocidad en todo el intervalo (la escala lenta), y las
    evaluaciones que costó cada integrador. El contraste entre los dos primeros
    paneles es la definición de rigidez; el tercero es la factura.

    Args:
        datos: `t_final` (0.5 s por omisión) y, si se quiere, los parámetros del
            motor en las claves `R`, `L`, `Ke`, `Kt`, `J`, `b`, `V` y `TL`.

    Returns:
        dict: `{"tau_electrica", "tau_mecanica", "omega_final", "i_max",
        "motores": {metodo: {"evaluaciones", "pasos", "omega_final"}},
        "euler": {...}}`.
    """
    from scipy.integrate import solve_ivp

    p = dict(_MOTOR)
    for clave in p:
        if clave in datos:
            p[clave] = float(datos[clave])
    t_final = float(datos.get("t_final", 0.5))

    fina = np.linspace(0.0, t_final, 1200)
    motores, salida = {}, {}
    for metodo in ("RK45", "BDF", "Radau", "LSODA"):
        solucion = solve_ivp(_motor, [0.0, t_final], [0.0, 0.0], args=(p,),
                             method=metodo, rtol=1e-3, atol=1e-6,
                             dense_output=True)
        motores[metodo] = (fina, solucion.sol(fina)[0], solucion.sol(fina)[1])
        salida[metodo] = {"evaluaciones": int(solucion.nfev),
                          "pasos": int(solucion.t.size),
                          "omega_final": float(solucion.sol(t_final)[1])}

    referencia = motores["LSODA"]
    i_max = float(np.max(referencia[1]))
    omega_final = float(referencia[2][-1])

    figura = _figura([
        "1) La corriente en los primeros 5 ms: la escala rápida",
        f"2) La velocidad hasta {t_final:g} s: la escala lenta",
        "3) Evaluaciones de la pendiente: lo que cuesta no ver el problema",
    ])

    transitorio = fina <= 0.005
    figura.add_trace(go.Scatter(x=fina[transitorio] * 1000, y=motores["LSODA"][1][transitorio],
                                mode="lines", name="corriente i(t)",
                                line=dict(color="#1f77b4", width=3),
                                hovertemplate="t=%{x:.3f} ms<br>i=%{y:.4g} A<extra></extra>"),
                     row=1, col=1)
    figura.add_vline(x=float(p["L"] / p["R"]) * 1000, line=dict(color="#d62728", dash="dash"),
                     row=1, col=1)
    _estilo(figura, 1, "t (ms)", "corriente (A)")

    for metodo, color, marca in (("RK45", "#d62728", "circle"), ("BDF", "#1f77b4", "square"),
                                 ("Radau", "#2ca02c", "triangle-up"),
                                 ("LSODA", "#9467bd", "diamond")):
        figura.add_trace(go.Scatter(x=fina[::40], y=motores[metodo][2][::40],
                                    mode="lines+markers", name=metodo,
                                    line=dict(color=color), marker=dict(size=5, symbol=marca),
                                    hovertemplate="t=%{x:.3f} s<br>w=%{y:.5g} rad/s<extra></extra>"),
                         row=2, col=1)
    _estilo(figura, 2, "t (s)", "velocidad angular (rad/s)")

    nombres = ["RK45", "BDF", "Radau", "LSODA"]
    valores = [salida[nombre]["evaluaciones"] for nombre in nombres]
    figura.add_trace(go.Bar(x=nombres, y=valores,
                            marker_color=["#d62728", "#1f77b4", "#2ca02c", "#9467bd"],
                            text=[str(valor) for valor in valores], textposition="outside",
                            showlegend=False,
                            hovertemplate="%{x}: %{y} evaluaciones<extra></extra>"),
                     row=3, col=1)
    _estilo(figura, 3, "método", "evaluaciones de la pendiente")

    _mostrar(figura)

    euler_fino = _euler_motor(p, 1e-3, t_final)
    euler_grueso = _euler_motor(p, 1e-2, t_final)
    tau_electrica = float(p["L"] / p["R"])
    tau_mecanica = float(p["J"] / p["b"])

    filas = "\n".join(
        f"| {nombre} | {salida[nombre]['omega_final']:.4f} | "
        f"{salida[nombre]['evaluaciones']} | {salida[nombre]['pasos']} |"
        for nombre in nombres
    )
    aviso_euler = ("explota en t ≈ {:.4g} s".format(euler_fino["t_explota"])
                   if not euler_fino["estable"] else
                   f"llega a {euler_fino['omega_final']:.2f} rad/s")
    mostrar(
        f"Constante eléctrica $L/R = {tau_electrica:.1e}$ s y mecánica "
        f"$J/b = {tau_mecanica:g}$ s: {tau_mecanica / tau_electrica:.0f} veces distintas.\n\n"
        f"Corriente máxima: **{i_max:.4f} A**; velocidad final: **{omega_final:.4f} rad/s**.\n\n"
        "| Método | Velocidad final | Evaluaciones | Pasos |\n|---|---|---|---|\n"
        f"{filas}\n\n"
        f"*Euler con paso de 1 ms {aviso_euler}, y con 10 ms el resultado es basura: "
        "el paso no lo impone la precisión que pides, lo impone la estabilidad. "
        f"Mirar el panel 3: RK45 hace {salida['RK45']['evaluaciones']} evaluaciones "
        f"para el mismo número que LSODA consigue con {salida['LSODA']['evaluaciones']}.*"
    )
    return {"tau_electrica": tau_electrica, "tau_mecanica": tau_mecanica,
            "omega_final": omega_final, "i_max": i_max, "motores": salida,
            "euler": {"h_1e-3": euler_fino, "h_1e-2": euler_grueso}}
