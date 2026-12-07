"""Líneas de campo en el plano transversal a los cables.

Una línea de campo es la curva que en cada punto es tangente al campo. Se
obtiene resolviendo la ecuación diferencial

$$\\frac{\\mathrm{d}\\mathbf{r}}{\\mathrm{d}s} = \\frac{\\mathbf{B}(\\mathbf{r})}
{\\lVert\\mathbf{B}(\\mathbf{r})\\rVert},$$

donde $s$ es la longitud de arco. Aquí se integra con Euler y con Runge–Kutta
de cuarto orden, que es lo que permite comparar los dos métodos y animar el
campo de una línea trifásica.

El plano de trabajo es el transversal a los conductores ($xz$): como los cables
corren en la dirección $y$, su campo en ese plano no tiene componente $y$ y las
líneas quedan contenidas en él.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import campo as campo_mod
from . import geometria

VENTANA = {"x": (-12.0, 12.0), "z": (32.0, 64.0)}


def _direccion(P, t: float, corriente_pico: float = None,
               cables: np.ndarray = None):
    """Dirección unitaria del campo en cada punto de `P`.

    Args:
        P: posiciones en el plano, de forma (M, 2), con columnas (x, z).
        t: instante en segundos.
        corriente_pico: amperes de pico de las fases.
        cables: índices de los cables que contribuyen; por omisión, los seis.

    Returns:
        tuple: `(ux, uz)`, cada uno de forma (M,), con NaN donde el campo es
        nulo (no hay dirección que seguir).
    """
    x = P[:, 0]
    z = P[:, 1]
    indice = np.arange(6) if cables is None else np.atleast_1d(cables)
    corrientes = np.atleast_1d(
        geometria.corriente(t, corriente_pico))[indice]

    bx = np.zeros_like(x)
    bz = np.zeros_like(z)
    for c, i_c in zip(indice, corrientes):
        bx_c, bz_c = campo_mod.campo_de_un_cable_infinito(
            x, z, geometria.CABLES["x"][c], geometria.CABLES["z"][c], i_c)
        bx = bx + bx_c
        bz = bz + bz_c

    norma = np.hypot(bx, bz)
    norma = np.where(norma < 1e-12, np.nan, norma)
    return bx / norma, bz / norma


def trazar_lineas(inicios, t: float = 0.0, largo: float = 40.0,
                  paso: float = 0.25, metodo: str = "rk4",
                  corriente_pico: float = None, cables: np.ndarray = None,
                  ventana: dict = None):
    """Traza varias líneas de campo al mismo tiempo.

    Todas las líneas avanzan con el mismo número de pasos, así que el trazado
    se puede vectorizar: en cada paso se calcula la dirección del campo para
    todas las líneas a la vez.

    Args:
        inicios: puntos de siembra, de forma (M, 2) con columnas (x, z).
        t: instante en segundos que fija las corrientes de las fases.
        largo: longitud máxima recorrida por cada línea, en metros.
        paso: longitud de arco de cada paso, en metros.
        metodo: `"euler"` o `"rk4"`.
        corriente_pico: amperes de pico de las fases.
        cables: índices de los cables que contribuyen.
        ventana: límites del dibujo; por omisión, `VENTANA`.

    Returns:
        list: una polilínea por siembra, cada una de forma (N, 2); las líneas
        que salen de la ventana o se topan con un conductor se cortan con NaN.
    """
    ventana = VENTANA if ventana is None else ventana
    x_min, x_max = ventana["x"]
    z_min, z_max = ventana["z"]
    posiciones = np.atleast_2d(np.asarray(inicios, dtype=float))
    metodo = metodo.lower()
    if metodo not in ("euler", "rk4"):
        raise ValueError(f"Método desconocido: {metodo}")

    pasos = max(1, int(round(largo / paso)))
    historia = np.full((pasos + 1, posiciones.shape[0], 2), np.nan)
    historia[0] = posiciones

    activos = np.ones(posiciones.shape[0], dtype=bool)
    for k in range(1, pasos + 1):
        if not activos.any():
            break
        ux, uz = _direccion(posiciones, t, corriente_pico, cables)
        if metodo == "euler":
            nueva = posiciones + paso * np.column_stack([ux, uz])
        else:
            k1x, k1z = ux, uz
            k2x, k2z = _direccion(posiciones + 0.5 * paso
                                  * np.column_stack([k1x, k1z]),
                                  t, corriente_pico, cables)
            k3x, k3z = _direccion(posiciones + 0.5 * paso
                                  * np.column_stack([k2x, k2z]),
                                  t, corriente_pico, cables)
            k4x, k4z = _direccion(posiciones + paso
                                  * np.column_stack([k3x, k3z]),
                                  t, corriente_pico, cables)
            nueva = posiciones + paso / 6.0 * np.column_stack(
                [k1x + 2 * k2x + 2 * k3x + k4x,
                 k1z + 2 * k2z + 2 * k3z + k4z])

        fuera = ((nueva[:, 0] < x_min) | (nueva[:, 0] > x_max)
                 | (nueva[:, 1] < z_min) | (nueva[:, 1] > z_max)
                 | ~np.isfinite(nueva).all(axis=1))
        if cables is None:
            indice = range(6)
        else:
            indice = np.atleast_1d(cables)
        for c in indice:
            dx = nueva[:, 0] - geometria.CABLES["x"][c]
            dz = nueva[:, 1] - geometria.CABLES["z"][c]
            fuera |= np.hypot(dx, dz) < 0.15

        posiciones = np.where(fuera[:, None], posiciones, nueva)
        historia[k] = np.where(fuera[:, None], np.nan, posiciones)
        activos &= ~fuera
    return [historia[:, m, :] for m in range(historia.shape[1])]


def siembras(alrededor: float = 1.5, por_cable: int = 6) -> np.ndarray:
    """Puntos de siembra: un anillo de puntos alrededor de cada conductor.

    Args:
        alrededor: radio del anillo alrededor de cada cable, en metros.
        por_cable: cuántos puntos se siembran por conductor.

    Returns:
        np.ndarray: puntos de forma (6 × por_cable, 2) con columnas (x, z).
    """
    angulos = np.linspace(0.0, 2.0 * np.pi, por_cable, endpoint=False)
    puntos = []
    for x_c, z_c in zip(geometria.CABLES["x"], geometria.CABLES["z"]):
        puntos.append(np.column_stack([x_c + alrededor * np.cos(angulos),
                                       z_c + alrededor * np.sin(angulos)]))
    return np.vstack(puntos)


def error_de_una_vuelta(radio: float = 4.0, paso: float = 0.25,
                        metodo: str = "rk4") -> float:
    """Error radial al dar una vuelta completa alrededor de un solo conductor.

    Alrededor de un conductor aislado la línea de campo es una circunferencia
    exacta de radio `radio`, así que el error se puede medir: se traza una
    vuelta completa y se compara la distancia final al centro con el radio.

    Args:
        radio: distancia al conductor, en metros.
        paso: longitud de arco de cada paso, en metros.
        metodo: `"euler"` o `"rk4"`.

    Returns:
        float: error radial en metros después de recorrer $2\\pi r$.
    """
    x_c = geometria.CABLES["x"][0]
    z_c = geometria.CABLES["z"][0]
    inicio = np.array([[x_c + radio, z_c]])
    vuelta = 2.0 * np.pi * radio
    lineas = trazar_lineas(inicio, largo=vuelta, paso=paso, metodo=metodo,
                           cables=[0])
    final = lineas[0][-1]
    if not np.isfinite(final).all():
        return float("nan")
    return float(abs(np.hypot(final[0] - x_c, final[1] - z_c) - radio))


def gif_lineas(ruta, cuadros: int = 40, cada_ms: int = 80, ancho: float = 6.4,
               alto: float = 4.2, dpi: int = 120, largo: float = 40.0,
               paso: float = 0.25) -> str:
    """Genera un GIF con las líneas de campo a lo largo de un ciclo de 60 Hz.

    El campo de una línea trifásica no es estático: cada fase cambia de signo
    120 veces por segundo, así que el dibujo de las líneas se reacomoda. El GIF
    muestra un ciclo completo, repartido en `cuadros` imágenes.

    Args:
        ruta: archivo de salida (`.gif`); la carpeta se crea si no existe.
        cuadros: número de imágenes del GIF.
        cada_ms: duración de cada imagen, en milisegundos.
        ancho, alto: tamaño de la figura, en pulgadas.
        dpi: resolución de cada imagen.
        largo, paso: longitud y paso con que se traza cada línea.

    Returns:
        str: la ruta del GIF generado.

    Raises:
        OSError: si la carpeta de destino no se puede crear.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    from io import BytesIO

    destino = Path(ruta)
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise OSError(
            f"No se pudo crear la carpeta {destino.parent} para el GIF "
            f"({error}). Usa una ruta dentro de una carpeta que ya exista, "
            f"por ejemplo RAIZ / 'datos' / 'torre' / 'lineas.gif'.") from error

    semillas = siembras()
    periodo = 1.0 / geometria.CABLES["frecuencia"]
    x_min, x_max = VENTANA["x"]
    z_min, z_max = VENTANA["z"]

    imagenes = []
    for k in range(cuadros):
        t = periodo * k / cuadros
        lineas = trazar_lineas(semillas, t=t, largo=largo, paso=paso)

        figura, eje = plt.subplots(figsize=(ancho, alto))
        for linea in lineas:
            eje.plot(linea[:, 0], linea[:, 1], color="#1f4e79", lw=0.9)
        for c in range(6):
            corrientes = np.atleast_1d(geometria.corriente(t))
            color = "#c0392b" if corrientes[c] >= 0 else "#2e7d32"
            eje.plot(geometria.CABLES["x"][c], geometria.CABLES["z"][c], "o",
                     ms=7, color=color, mec="black", mew=0.6, zorder=5)
            eje.annotate(f"{geometria.CABLES['nombres'][c]}\n"
                         f"{corrientes[c]:+.0f} A",
                         (geometria.CABLES["x"][c], geometria.CABLES["z"][c]),
                         textcoords="offset points", xytext=(7, -10),
                         fontsize=6.5, color="#333333")
        eje.set_xlim(x_min, x_max)
        eje.set_ylim(z_min, z_max)
        eje.set_aspect("equal")
        eje.set_xlabel("x (m)", fontsize=8)
        eje.set_ylabel("z (m)", fontsize=8)
        eje.tick_params(labelsize=7)
        eje.set_title(f"Líneas de campo, t = {t * 1000:.1f} ms del ciclo",
                      fontsize=9)
        eje.grid(alpha=0.25, lw=0.5)
        buffer = BytesIO()
        figura.savefig(buffer, format="png", dpi=dpi, bbox_inches="tight")
        plt.close(figura)
        buffer.seek(0)
        imagenes.append(Image.open(buffer).convert("P"))

    imagenes[0].save(destino, save_all=True, append_images=imagenes[1:],
                     duration=cada_ms, loop=0)
    return str(destino)
