"""Caso del cuaderno 05 · proyecto integrador con un motor de CD.

El proyecto encadena las tres herramientas de la unidad sobre un mismo sistema:

- parte A: el lazo causal con un paso de Euler de 1 ms (cuaderno 03);
- parte B: la aceleración por diferencia centrada (cuaderno 01) y la carga por
  la regla de la derecha (cuaderno 02);
- parte C: el mismo sistema con `solve_ivp` y el método que declare el alumno
  (cuaderno 04).

El enunciado está en `caso01_proyecto.md`; aquí vive la referencia de cada
camino y la rúbrica. El motor se elige **no rígido** a propósito: así el lazo de
1 ms es estable y el proyecto se trata de exactitud y costo, no de estabilidad.
"""

from __future__ import annotations

import random

import numpy as np

TITULO = "Proyecto integrador: un motor de CD de principio a fin"
CLAVES = ["omega_causal", "aceleracion_max", "carga_mah", "omega_solver"]
UNIDADES = {"omega_causal": "rad/s", "aceleracion_max": "rad/s²",
            "carga_mah": "mAh", "omega_solver": "rad/s"}

# Tolerancias por clave: no se compara una velocidad con una aceleración usando
# el mismo margen. Los valores salen de la calibración: el camino correcto queda
# al menos tres veces más cerca que el equivocado.
_TOLERANCIAS = {"omega_causal": 0.002, "aceleracion_max": 0.05,
                "carga_mah": 0.005, "omega_solver": 0.002}


def datos(rng: random.Random) -> dict:
    """Parámetros del motor del alumno.

    Args:
        rng: generador sembrado con el número de control.

    Returns:
        dict: `R` (Ω), `L` (H), `Ke` y `Kt`, `J` (kg·m²), `b` (N·m·s), `V` (V),
        `TL` (N·m), `t_final` (s), `dt` (s, paso del lazo), `L_mH` (mH),
        `tau_electrica_ms` (ms) y `tau_mecanica` (s).
    """
    resistencia = round(rng.uniform(1.5, 2.5), 2)
    inductancia = round(rng.uniform(4.0e-3, 6.0e-3), 5)
    constante = round(rng.uniform(0.04, 0.06), 3)
    inercia = round(rng.uniform(0.8e-3, 1.2e-3), 5)
    friccion = round(rng.uniform(0.8e-3, 1.2e-3), 5)
    tension = round(rng.uniform(10.0, 14.0), 2)
    carga = round(rng.uniform(0.005, 0.02), 3)
    return {"R": resistencia, "L": inductancia, "Ke": constante, "Kt": constante,
            "J": inercia, "b": friccion, "V": tension, "TL": carga,
            "t_final": 0.5, "dt": 0.001,
            "L_mH": round(inductancia * 1000.0, 2),
            "tau_electrica_ms": round(inductancia / resistencia * 1000.0, 3),
            "tau_mecanica": round(inercia / friccion, 3)}


def motor(t, estado, datos: dict) -> list:
    """Derivadas del motor en espacio de estados.

    Args:
        t: instante (el sistema es autónomo, no se usa).
        estado: `[i, omega]`.
        datos: parámetros del motor.

    Returns:
        list: `[di/dt, domega/dt]`.
    """
    corriente, velocidad = estado
    di_dt = (datos["V"] - datos["R"] * corriente - datos["Ke"] * velocidad) / datos["L"]
    domega_dt = (datos["Kt"] * corriente - datos["b"] * velocidad - datos["TL"]) / datos["J"]
    return [di_dt, domega_dt]


def lazo_causal(datos: dict) -> dict:
    """Corre el motor con un bucle de Euler de paso fijo y saca los indicadores.

    Es la referencia de las partes A y B: un lazo de 1 ms, la aceleración por
    diferencia centrada sobre esa malla y la carga por la regla de la derecha.

    Args:
        datos: lo que devuelve `datos()`.

    Returns:
        dict: `{"omega_causal", "aceleracion_max", "carga_mah", "t",
        "corriente", "omega"}`.
    """
    dt = datos["dt"]
    pasos = int(round(datos["t_final"] / dt))
    t = np.arange(pasos + 1) * dt
    corriente = np.zeros(pasos + 1)
    omega = np.zeros(pasos + 1)
    for i in range(pasos):
        di_dt, domega_dt = motor(t[i], [corriente[i], omega[i]], datos)
        corriente[i + 1] = corriente[i] + di_dt * dt
        omega[i + 1] = omega[i] + domega_dt * dt
    aceleraciones = [(omega[k + 1] - omega[k - 1]) / (t[k + 1] - t[k - 1])
                     for k in range(1, pasos)]
    carga_mah = float(np.sum(corriente[1:] * np.diff(t))) / 3.6
    return {"omega_causal": float(omega[-1]),
            "aceleracion_max": float(max(abs(valor) for valor in aceleraciones)),
            "carga_mah": carga_mah, "t": t, "corriente": corriente, "omega": omega}


def referencia(datos: dict, metodo: str) -> dict:
    """Resultado correcto del proyecto con el método declarado en la parte C.

    Args:
        datos: lo que devuelve `datos()`.
        metodo: el método de `solve_ivp` que declaró el alumno.

    Returns:
        dict: las cuatro claves del proyecto.
    """
    from scipy.integrate import solve_ivp

    causal = lazo_causal(datos)
    solucion = solve_ivp(motor, [0.0, datos["t_final"]], [0.0, 0.0], args=(datos,),
                         method=metodo, rtol=1e-8, atol=1e-10, t_eval=causal["t"])
    return {"omega_causal": causal["omega_causal"],
            "aceleracion_max": causal["aceleracion_max"],
            "carga_mah": causal["carga_mah"],
            "omega_solver": float(solucion.y[1][-1])}


METODOS = {
    "RK45": {"puntos": 20.0, "tol": _TOLERANCIAS,
             "nota": "Correcto: es un sistema no rígido y el adaptativo por defecto "
                     "resuelve con pocas evaluaciones."},
    "DOP853": {"puntos": 18.0, "tol": _TOLERANCIAS,
               "nota": "Correcto: más orden del necesario; cuesta un poco más por paso."},
    "LSODA": {"puntos": 18.0, "tol": _TOLERANCIAS,
              "nota": "Correcto: elige solo entre explícito e implícito; aquí no había "
                      "rigidez que lo justificara."},
    "BDF": {"puntos": 14.0, "tol": _TOLERANCIAS,
            "nota": "Funciona, pero es implícito: sin rigidez, paga más por paso."},
    "Radau": {"puntos": 14.0, "tol": _TOLERANCIAS,
              "nota": "Funciona, pero es el más caro por paso y aquí no hacía falta."},
}

# ---------------------------------------------------------------------------
# Revisión paso a paso del proyecto
# ---------------------------------------------------------------------------

# Cada paso se comprueba por separado para que el alumno avance con confianza:
# primero copió bien sus datos, luego escribió bien la ecuación, luego el paso de
# Euler, luego el lazo, luego los indicadores y al final el integrador. Las
# comprobaciones son formativas: no dan puntos, y ninguna entrega el resultado
# final ni la ecuación resuelta.
PASOS = ("datos", "pendiente", "euler_paso", "lazo", "indicadores", "solver")

# Puntos donde se evalúa la ecuación del alumno: (corriente, velocidad).
_PRUEBAS_ECUACION = ((0.0, 0.0), (2.5, 40.0), (0.3, 120.0))


def _cerca(valor, esperado: float, tolerancia: float) -> bool:
    """Dice si un número cae dentro de la tolerancia relativa.

    Args:
        valor: el número del alumno (puede no ser numérico).
        esperado: el valor de referencia.
        tolerancia: error relativo aceptado.

    Returns:
        bool: `True` si coincide; `False` si falta o no es número.
    """
    try:
        return abs(float(valor) - esperado) <= tolerancia * max(abs(esperado), 1e-12)
    except (TypeError, ValueError):
        return False


def revisar_paso(paso: str, valor, datos: dict) -> dict:
    """Comprueba un paso del proyecto sin regalar el resultado.

    Args:
        paso: uno de `PASOS`.
        valor: lo que entregó el alumno en ese paso (diccionario, función o
            número, según el paso).
        datos: los parámetros del alumno.

    Returns:
        dict: `{"paso", "titulo", "ok", "detalle", "ayuda"}`; `detalle` es una
        lista de `(etiqueta, acierto, nota)`.

    Raises:
        KeyError: si el paso no existe.
    """
    if paso not in PASOS:
        raise KeyError(
            f"El paso {paso!r} no existe. Los pasos del proyecto son: "
            + ", ".join(PASOS)
        )

    if paso == "datos":
        titulo = "los datos del motor"
        nombres = ("R", "L", "Ke", "Kt", "J", "b", "V", "TL", "t_final", "dt")
        detalle = []
        for nombre in nombres:
            acierto = _cerca((valor or {}).get(nombre), datos[nombre], 1e-9)
            detalle.append((nombre, acierto, "" if acierto else "no coincide con tu enunciado"))
        ayuda = ("Revisa las cifras del enunciado; no copies las de un compañero, "
                 "cada semilla trae las suyas.")
        faltan = [nombre for nombre, acierto, _ in detalle if not acierto]

    elif paso == "pendiente":
        titulo = "la ecuación del motor"
        if not callable(valor):
            return {"paso": paso, "titulo": titulo, "ok": False, "detalle": [],
                    "ayuda": "Todavía no hay una función que probar: completa la celda y vuelve a ejecutarla."}
        detalle = []
        for corriente, velocidad in _PRUEBAS_ECUACION:
            esperado = motor(0.0, [corriente, velocidad], datos)
            try:
                obtenido = list(valor(corriente, velocidad))
            except Exception as error:                     # noqa: BLE001
                detalle.append((f"en i = {corriente}, w = {velocidad}", False,
                                f"la función falló: {error}"))
                continue
            acierto = (len(obtenido) == 2
                       and _cerca(obtenido[0], esperado[0], 1e-6)
                       and _cerca(obtenido[1], esperado[1], 1e-6))
            detalle.append((f"en i = {corriente}, w = {velocidad}", acierto,
                            "" if acierto else "no da lo que pide la ecuación"))
        ayuda = ("Revisa tres cosas: el orden de los términos al restar, que la "
                 "corriente se divida entre L y la velocidad entre J, y que cada "
                 "derivada devuelva lo que le toca.")
        faltan = [etiqueta for etiqueta, acierto, _ in detalle if not acierto]

    elif paso == "euler_paso":
        titulo = "el paso de Euler"
        if not callable(valor):
            return {"paso": paso, "titulo": titulo, "ok": False, "detalle": [],
                    "ayuda": "Todavía no hay una función que probar: completa la celda y vuelve a ejecutarla."}
        pendiente = lambda t, y: 4.0 * np.exp(0.8 * t) - 0.5 * y     # noqa: E731
        pruebas = ((pendiente, 0.0, 2.0, 0.5), (pendiente, 1.0, 5.0, 0.25),
                   (lambda t, y: 3.0, 0.0, 7.0, 0.1))
        detalle = []
        for funcion, t0, y0, h in pruebas:
            esperado = y0 + funcion(t0, y0) * h
            try:
                obtenido = valor(funcion, t0, y0, h)
            except Exception as error:                     # noqa: BLE001
                detalle.append((f"y({t0} + {h})", False, f"la función falló: {error}"))
                continue
            acierto = _cerca(obtenido, esperado, 1e-9)
            detalle.append((f"con y = {y0} y h = {h}", acierto,
                            "" if acierto else "no aplica la fórmula del paso"))
        try:
            valor(lambda t, y: 1.0, 0.0, 1.0, 0.0)
            avisa = False
        except ValueError:
            avisa = True
        except Exception:                                  # noqa: BLE001
            avisa = False
        detalle.append(("avisa si el paso no es positivo", avisa,
                        "" if avisa else "debe levantar ValueError"))
        ayuda = "Un paso es el valor actual más la pendiente por el tamaño del paso."
        faltan = [etiqueta for etiqueta, acierto, _ in detalle if not acierto]

    elif paso == "lazo":
        titulo = "el lazo de 1 ms"
        mi_lazo = lazo_causal(datos)
        detalle = []
        for clave, etiqueta in (("omega", "velocidad final"),
                                ("corriente", "corriente inicial")):
            serie = (valor or {}).get(clave)
            try:
                if clave == "omega":
                    obtenido = float(np.asarray(serie)[-1])
                    esperado = mi_lazo["omega_causal"]
                    acierto = _cerca(obtenido, esperado, 1e-4)
                else:
                    obtenido = float(np.asarray(serie)[0])
                    acierto = _cerca(obtenido, 0.0, 1.0) and abs(obtenido) < 1e-12
            except (TypeError, ValueError, IndexError):
                detalle.append((etiqueta, False, "no llegó una serie de valores"))
                continue
            detalle.append((etiqueta, acierto, "" if acierto else "el lazo no coincide"))
        renglones = {"estado": None, "largo": None}
        try:
            renglones["largo"] = int(np.asarray((valor or {}).get("omega")).size)
            esperado_largo = int(round(datos["t_final"] / datos["dt"])) + 1
            detalle.append(("número de pasos", renglones["largo"] == esperado_largo,
                            "" if renglones["largo"] == esperado_largo
                            else "el lazo debe cubrir todo el intervalo con el paso dado"))
        except (TypeError, ValueError):
            detalle.append(("número de pasos", False, "no llegó una serie de valores"))
        ayuda = ("Si la velocidad final no cuadra, revisa el orden de las derivadas "
                 "y el signo del par de carga; si el número de pasos no cuadra, el "
                 "paso o el instante final no son los del enunciado.")
        faltan = [etiqueta for etiqueta, acierto, _ in detalle if not acierto]

    elif paso == "indicadores":
        titulo = "los dos indicadores"
        mi_lazo = lazo_causal(datos)
        detalle = []
        for clave, esperado, tolerancia in (
                ("aceleracion_max", mi_lazo["aceleracion_max"], 0.05),
                ("carga_mah", mi_lazo["carga_mah"], 0.01)):
            acierto = _cerca((valor or {}).get(clave), esperado, tolerancia)
            detalle.append((clave, acierto, "" if acierto else "no coincide con tu lazo"))
        ayuda = ("La aceleración se busca en los puntos interiores de la malla, no en "
                 "los extremos; la carga va en miliamperes-hora, no en amperes-hora.")
        faltan = [etiqueta for etiqueta, acierto, _ in detalle if not acierto]

    else:                                   # paso == "solver"
        titulo = "el integrador"
        esperado = referencia(datos, "RK45")["omega_solver"]
        detalle = []
        acierto = _cerca((valor or {}).get("omega_solver"), esperado, 0.002)
        detalle.append(("velocidad final", acierto, "" if acierto else "no coincide"))
        estado = (valor or {}).get("status")
        detalle.append(("el solver terminó bien", estado == 0,
                        "" if estado == 0 else "status distinto de cero: la integración no terminó"))
        evaluaciones = (valor or {}).get("nfev")
        try:
            sensato = int(evaluaciones) > 0
        except (TypeError, ValueError):
            sensato = False
        detalle.append(("reporta el número de evaluaciones", sensato,
                        "" if sensato else "falta nfev"))
        ayuda = ("Revisa el estado inicial, el intervalo y que le hayas pasado una "
                 "función con la firma f(t, estado).")
        faltan = [etiqueta for etiqueta, acierto, _ in detalle if not acierto]

    return {"paso": paso, "titulo": titulo, "ok": not faltan, "detalle": detalle,
            "ayuda": "" if not faltan else f"Todavía falta: {', '.join(faltan)}. {ayuda}"}

